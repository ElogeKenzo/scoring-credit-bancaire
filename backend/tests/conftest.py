"""Base neuve par test, sur SQLite ou sur PostgreSQL (``TEST_DATABASE_URL``)."""

import os
import secrets
import shutil
from collections.abc import Callable, Iterator
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import Agence, Client, Role, Utilisateur
from app.db.session import get_sessionmaker
from app.main import create_app
from app.services.auth import issue_tokens
from tests.reference import CLIENTS

BACKEND = Path(__file__).parents[1]
SERVER_URL = os.environ.get("TEST_DATABASE_URL")
PASSWORD = secrets.token_urlsafe(16)

type Api = Callable[..., TestClient]


def migrate(url: str, revision: str = "head") -> None:
    config = Config(str(BACKEND / "alembic.ini"))
    config.attributes["url"] = url
    command.upgrade(config, revision)


def _admin(statement: str) -> None:
    assert SERVER_URL
    engine = create_engine(SERVER_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        connection.execute(text(statement))
    engine.dispose()


def _url(database: str) -> str:
    assert SERVER_URL
    return make_url(SERVER_URL).set(database=database).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def template(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """Base migrée une seule fois, puis copiée pour chaque test."""
    if SERVER_URL is None:
        path = tmp_path_factory.mktemp("modele") / "modele.db"
        migrate(f"sqlite:///{path.as_posix()}")
        yield str(path)
        return
    name = f"modele_{secrets.token_hex(4)}"
    _admin(f"CREATE DATABASE {name}")
    migrate(_url(name))
    yield name
    _admin(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def database_url(template: str, tmp_path: Path) -> Iterator[str]:
    if SERVER_URL is None:
        path = tmp_path / "test.db"
        shutil.copy(template, path)
        yield f"sqlite:///{path.as_posix()}"
        return
    name = f"test_{secrets.token_hex(6)}"
    _admin(f"CREATE DATABASE {name} TEMPLATE {template}")
    yield _url(name)
    _admin(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def configured(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for key in [k for k in os.environ if k.startswith("SCORING_")]:
        monkeypatch.delenv(key)
    monkeypatch.setenv("SCORING_ENVIRONMENT", "test")
    monkeypatch.setenv("SCORING_SECRET_KEY", secrets.token_hex(32))
    monkeypatch.setenv("SCORING_DATABASE_URL", database_url)
    get_settings.cache_clear()
    get_sessionmaker.cache_clear()
    yield
    get_sessionmaker().kw["bind"].dispose()
    get_settings.cache_clear()
    get_sessionmaker.cache_clear()


@pytest.fixture
def db(configured: None) -> Iterator[Session]:
    with get_sessionmaker()() as session:
        yield session


@pytest.fixture(scope="session")
def password_hash() -> str:
    return hash_password(PASSWORD)


@pytest.fixture
def users(db: Session, password_hash: str) -> dict[str, Utilisateur]:
    """Un compte par rôle dans AG001, un conseiller dans AG002."""
    first = Agence(code="AG001", nom="Agence Centrale de Douala", ville="Douala")
    second = Agence(code="AG002", nom="Agence de Yaoundé", ville="Yaoundé")
    db.add_all([first, second])
    db.flush()
    accounts = {
        role.value: Utilisateur(
            agence_id=None if role in (Role.ADMIN, Role.AUDITEUR) else first.id,
            email=f"{role.value.lower()}@example.com",
            nom=role.value.title(),
            role=role,
            mot_de_passe_hash=password_hash,
        )
        for role in Role
    }
    accounts["AUTRE"] = Utilisateur(
        agence_id=second.id,
        email="autre@example.com",
        nom="Autre",
        role=Role.CONSEILLER,
        mot_de_passe_hash=password_hash,
    )
    db.add_all(accounts.values())
    db.commit()
    return accounts


@pytest.fixture
def app(configured: None) -> FastAPI:
    return create_app()


@pytest.fixture
def anonymous(app: FastAPI) -> TestClient:
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def api(app: FastAPI, users: dict[str, Utilisateur]) -> Api:
    """``api("CONSEILLER")`` : client HTTP connecté, jeton CSRF compris."""

    def connect(name: str) -> TestClient:
        tokens = issue_tokens(users[name], get_settings())
        client = TestClient(app, base_url="https://testserver", raise_server_exceptions=False)
        client.cookies.set("access_token", tokens.access)
        client.headers["X-CSRF-Token"] = tokens.csrf
        return client

    return connect


@pytest.fixture
def clients(db: Session, users: dict[str, Utilisateur]) -> dict[str, int]:
    """Les six clients de l'Annexe E, par identifiant."""
    agence_id = users["CONSEILLER"].agence_id
    assert agence_id
    rows = {
        ref.identifiant: Client(
            agence_id=agence_id,
            identifiant=ref.identifiant,
            nom=ref.nom,
            date_naissance=date(date.today().year - ref.age, 1, 1),  # noqa: DTZ011
            revenu_mensuel=ref.revenu,
            charges_mensuelles=ref.charges,
            incidents_paiement=ref.incidents,
        )
        for ref in CLIENTS.values()
    }
    db.add_all(rows.values())
    db.commit()
    return {key: row.id for key, row in rows.items()}
