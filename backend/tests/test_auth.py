"""F-01, F-03, NF-05 : connexion, verrouillage, jetons, CSRF, comptes."""

from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import RateLimiter
from app.db.models import JournalAudit, Utilisateur, utcnow
from tests.conftest import PASSWORD, Api
from tests.helpers import V1

Users = dict[str, Utilisateur]


@pytest.fixture
def browser(app: FastAPI, anonymous: TestClient, users: Users) -> TestClient:
    app.state.login_limiter = RateLimiter(1000)
    return anonymous


def login(client: TestClient, email: str = "conseiller@example.com", password: str = PASSWORD):  # type: ignore[no-untyped-def]
    return client.post(f"{V1}/auth/login", json={"email": email, "mot_de_passe": password})


def actions(db: Session) -> list[str]:
    return list(db.scalars(select(JournalAudit.action).order_by(JournalAudit.id)))


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["csrf_token"]}


def test_cr01_login_then_lock_after_five_failures(browser: TestClient, db: Session) -> None:
    response = login(browser)
    assert response.status_code == 200
    assert response.json()["role"] == "CONSEILLER"
    for _ in range(5):
        assert login(browser, password="mauvais").status_code == 401
    locked = login(browser)
    assert locked.status_code == 423
    assert locked.json()["code"] == "COMPTE_VERROUILLE"
    user = db.scalars(
        select(Utilisateur).where(Utilisateur.email == "conseiller@example.com")
    ).one()
    assert user
    assert user.verrouille_jusqua
    remaining = user.verrouille_jusqua - utcnow()
    assert timedelta(minutes=14) < remaining <= timedelta(minutes=15)
    expected = ["LOGIN_OK", *["LOGIN_KO"] * 5, "COMPTE_VERROUILLE", "LOGIN_KO"]
    assert actions(db) == expected


def test_lock_expires(browser: TestClient, db: Session, users: Users) -> None:
    users["CONSEILLER"].tentatives_echec = 5
    users["CONSEILLER"].verrouille_jusqua = utcnow() - timedelta(seconds=1)
    db.commit()
    assert login(browser, password="mauvais").status_code == 401  # un seul échec compté
    assert login(browser).status_code == 200


def test_success_resets_failures(browser: TestClient, db: Session, users: Users) -> None:
    for _ in range(4):
        login(browser, password="mauvais")
    assert login(browser).status_code == 200
    db.refresh(users["CONSEILLER"])
    assert users["CONSEILLER"].tentatives_echec == 0


def test_unknown_email_looks_like_wrong_password(browser: TestClient) -> None:
    unknown = login(browser, email="personne@example.com")
    wrong = login(browser, password="mauvais")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_email_is_case_insensitive(browser: TestClient) -> None:
    assert login(browser, email="Conseiller@Example.com").status_code == 200


def test_cookies_are_hardened(browser: TestClient) -> None:
    cookies = {c.split("=")[0]: c.lower() for c in login(browser).headers.get_list("set-cookie")}
    assert set(cookies) == {"access_token", "refresh_token", "csrf_token"}
    for name, cookie in cookies.items():
        assert "secure" in cookie
        assert "samesite=strict" in cookie
        assert ("httponly" in cookie) == (name != "csrf_token")
    assert "max-age=900" in cookies["access_token"]
    assert "max-age=604800" in cookies["refresh_token"]


def test_password_is_hashed_with_argon2id(db: Session, users: Users) -> None:
    assert users["CONSEILLER"].mot_de_passe_hash.startswith("$argon2id$")


def test_rate_limit(anonymous: TestClient, users: Users) -> None:
    codes = [login(anonymous, email="personne@example.com").status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]


def test_refresh_rotates_and_old_token_is_refused(browser: TestClient) -> None:
    login(browser)
    old_refresh, old_csrf = browser.cookies["refresh_token"], csrf(browser)
    assert browser.post(f"{V1}/auth/refresh", headers=old_csrf).status_code == 200
    assert browser.cookies["refresh_token"] != old_refresh
    assert browser.post(f"{V1}/auth/refresh", headers=csrf(browser)).status_code == 200
    browser.cookies.clear()
    browser.cookies.set("refresh_token", old_refresh)
    assert browser.post(f"{V1}/auth/refresh", headers=old_csrf).status_code == 401


def test_refresh_without_token_or_csrf(browser: TestClient) -> None:
    assert browser.post(f"{V1}/auth/refresh").status_code == 401
    login(browser)
    assert browser.post(f"{V1}/auth/refresh").status_code == 403


def test_logout_revokes_the_session(browser: TestClient) -> None:
    login(browser)
    refresh, token = browser.cookies["refresh_token"], csrf(browser)
    assert browser.post(f"{V1}/auth/logout", headers=token).status_code == 204
    assert "access_token" not in browser.cookies
    browser.cookies.clear()
    browser.cookies.set("refresh_token", refresh)
    assert browser.post(f"{V1}/auth/refresh", headers=token).status_code == 401


def test_access_token_cannot_refresh(browser: TestClient) -> None:
    login(browser)
    access, token = browser.cookies["access_token"], csrf(browser)
    browser.cookies.clear()
    browser.cookies.set("refresh_token", access)
    assert browser.post(f"{V1}/auth/refresh", headers=token).status_code == 401


def test_writes_need_the_csrf_token(api: Api) -> None:
    client = api("CONSEILLER")
    body = {
        "revenu_mensuel": 10,
        "charges_mensuelles": 1,
        "incidents_paiement": 0,
        "montant": 10,
        "duree_mois": 1,
        "taux_annuel": 0,
    }
    del client.headers["X-CSRF-Token"]
    assert client.post(f"{V1}/simulations", json=body).status_code == 403
    client.headers["X-CSRF-Token"] = "faux"
    assert client.post(f"{V1}/simulations", json=body).status_code == 403


NOUVEAU = {
    "email": "Nouveau@example.com",
    "nom": "Nouveau",
    "role": "ANALYSTE",
    "agence_code": "AG001",
    "mot_de_passe": PASSWORD,
}


def test_admin_manages_accounts(browser: TestClient, api: Api, db: Session) -> None:
    admin = api("ADMIN")
    created = admin.post(f"{V1}/utilisateurs", json=NOUVEAU)
    assert created.status_code == 201
    assert created.json()["email"] == "nouveau@example.com"
    assert "mot_de_passe" not in created.text
    identifier = created.json()["id"]
    assert login(browser, "nouveau@example.com").status_code == 200

    # Désactivation : la session ouverte tombe, la connexion est refusée.
    url = f"{V1}/utilisateurs/{identifier}"
    assert admin.patch(url, json={"actif": False}).json()["actif"] is False
    assert browser.get(f"{V1}/clients").status_code == 401
    assert login(browser, "nouveau@example.com").status_code == 401

    assert admin.patch(url, json={"actif": True, "mot_de_passe": "x" * 12}).status_code == 200
    assert login(browser, "nouveau@example.com").status_code == 401
    assert login(browser, "nouveau@example.com", "x" * 12).status_code == 200
    assert actions(db).count("UTILISATEUR_MODIFIE") == 2
    assert admin.get(f"{V1}/utilisateurs").json()["total"] == 7


def test_password_reset_closes_open_sessions(browser: TestClient, api: Api, users: Users) -> None:
    login(browser)
    assert browser.get(f"{V1}/clients").status_code == 200
    api("ADMIN").patch(
        f"{V1}/utilisateurs/{users['CONSEILLER'].id}", json={"mot_de_passe": "y" * 12}
    )
    assert browser.get(f"{V1}/clients").status_code == 401


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"mot_de_passe": "x" * 11}, 422),
        ({"email": "conseiller@example.com"}, 409),
        ({"agence_code": None}, 422),
        ({"agence_code": "AG999"}, 422),
        ({"role": "PIRATE"}, 422),
        ({"inconnu": 1}, 422),
    ],
)
def test_invalid_accounts(api: Api, changes: dict[str, object], status: int) -> None:
    assert api("ADMIN").post(f"{V1}/utilisateurs", json=NOUVEAU | changes).status_code == status


def test_admin_cannot_disable_own_account(api: Api, users: Users) -> None:
    url = f"{V1}/utilisateurs/{users['ADMIN'].id}"
    assert api("ADMIN").patch(url, json={"actif": False}).status_code == 409
    assert api("ADMIN").patch(f"{V1}/utilisateurs/999", json={"actif": False}).status_code == 404
