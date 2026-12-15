"""F-02 : chaque endpoint est essayé avec chaque rôle."""

from itertools import product

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import JournalAudit, Role
from tests.conftest import Api
from tests.helpers import V1, create

C, A, R, D, U = "CONSEILLER", "ANALYSTE", "RESPONSABLE", "ADMIN", "AUDITEUR"

# Colonne « Accès » de la section 3.6 (D-02 et D-03 pour les routes ajoutées).
MATRICE: dict[tuple[str, str], set[str]] = {
    ("GET", "/clients"): {C, A, R},
    ("POST", "/clients"): {C},
    ("PATCH", "/clients/{id}"): {C},
    ("POST", "/clients/{id}/anonymiser"): {R, D},
    ("GET", "/demandes"): {C, A, R, U},
    ("POST", "/demandes"): {C},
    ("GET", "/demandes/{id}"): {C, A, R, U},
    ("PATCH", "/demandes/{id}"): {C},
    ("POST", "/demandes/{id}/soumettre"): {C},
    ("GET", "/demandes/{id}/evaluations"): {C, A, R, U},
    ("POST", "/demandes/{id}/decision"): {A, R},
    ("POST", "/demandes/{id}/contester"): {C},
    ("POST", "/simulations"): {C},
    ("GET", "/parametres-scoring"): {D},
    ("POST", "/parametres-scoring"): {D},
    ("POST", "/parametres-scoring/{id}/activer"): {D},
    ("GET", "/tableau-de-bord"): {R},
    ("GET", "/exports/demandes.csv"): {R},
    ("GET", "/audit"): {U, D},
    ("GET", "/utilisateurs"): {D},
    ("POST", "/utilisateurs"): {D},
    ("PATCH", "/utilisateurs/{id}"): {D},
}
PUBLIC = {"/auth/login", "/auth/refresh", "/auth/logout", "/sante"}


def test_matrix_covers_every_route(app: FastAPI) -> None:
    paths = app.openapi()["paths"]
    declared = {
        (method.upper(), path.removeprefix(V1))
        for path, operations in paths.items()
        for method in operations
        if path.removeprefix(V1) not in PUBLIC
    }
    assert declared == set(MATRICE)


@pytest.mark.parametrize(
    ("endpoint", "role"), list(product(MATRICE, Role)), ids=lambda v: str(v).replace("/", "|")
)
def test_cr02_each_role_on_each_endpoint(
    api: Api, db: Session, endpoint: tuple[str, str], role: Role
) -> None:
    method, path = endpoint
    url = V1 + path.replace("{id}", "999")
    json = {} if method in ("POST", "PATCH") else None
    response = api(role).request(method, url, json=json)
    refused = db.scalars(select(JournalAudit).where(JournalAudit.action == "ACCES_REFUSE")).all()
    if role in MATRICE[endpoint]:
        assert response.status_code != 403
        assert not refused
        return
    # Le rôle est contrôlé avant le corps de la requête : 403 même s'il est vide ou invalide.
    assert response.status_code == 403
    assert response.json()["code"] == "ACCES_REFUSE"
    assert len(refused) == 1
    assert refused[0].details == {"motif": "role", "endpoint": f"{method} {path}"}


@pytest.mark.parametrize("endpoint", list(MATRICE))
def test_anonymous_is_refused(anonymous: TestClient, endpoint: tuple[str, str]) -> None:
    method, path = endpoint
    response = anonymous.request(method, V1 + path.replace("{id}", "1"), json={})
    assert response.status_code == 401


def test_other_agency_is_refused(api: Api, clients: dict[str, int], db: Session) -> None:
    demande = create(api("CONSEILLER"), clients, "D001")
    other = api("AUTRE")
    assert other.get(f"{V1}/clients").json()["total"] == 0
    assert other.get(f"{V1}/demandes").json()["total"] == 0
    assert other.get(f"{V1}/demandes/{demande}").status_code == 403
    assert other.get(f"{V1}/demandes/{demande}/evaluations").status_code == 403
    assert other.post(f"{V1}/demandes/{demande}/soumettre").status_code == 403
    assert other.patch(f"{V1}/clients/{clients['C001']}", json={"nom": "X"}).status_code == 403
    refused = db.scalars(select(JournalAudit).where(JournalAudit.action == "ACCES_REFUSE"))
    assert all(row.details == {"motif": "agence"} for row in refused)
    # L'auditeur, sans agence, voit tout (D-13).
    assert api("AUDITEUR").get(f"{V1}/demandes/{demande}").status_code == 200
