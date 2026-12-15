"""Schéma créé par Alembic : identité avec ``schema_reference.sql`` et refus par la base."""

import re
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from tests.conftest import SERVER_URL, migrate

REFERENCE = Path(__file__).parents[2] / "docs" / "cdc" / "schema_reference.sql"


def _checks(sql: str) -> set[str]:
    """Expressions CHECK, sans espaces, quel que soit l'endroit où elles sont déclarées."""
    sql = re.sub(r"--[^\n]*", "", sql)
    found = set()
    for match in re.finditer(r"CHECK\s*\(", sql):
        depth, position = 1, match.end()
        while depth:
            depth += {"(": 1, ")": -1}.get(sql[position], 0)
            position += 1
        found.add(re.sub(r"\s+", "", sql[match.end() : position - 1]))
    return found


def _describe(db: sqlite3.Connection) -> dict[str, Any]:
    schema: dict[str, Any] = {}
    rows = db.execute("SELECT type, name, tbl_name, sql FROM sqlite_master").fetchall()
    for kind, name, table, sql in rows:
        if "alembic" in table:
            continue
        if kind == "trigger":
            schema[f"trigger {name}"] = re.sub(r"\s+", " ", sql)
        if kind != "table":
            continue
        indexes = {}
        for _, index, unique, origin, _ in db.execute(f"PRAGMA index_list({name})"):
            columns = tuple(r[2] for r in db.execute(f"PRAGMA index_info({index})"))
            indexes[columns] = (unique, index if origin == "c" else "contrainte")
        schema[f"table {name}"] = {
            # nom, type, NOT NULL, défaut, clé primaire
            "colonnes": [r[1:] for r in db.execute(f"PRAGMA table_info({name})")],
            "cles_etrangeres": {r[2:5] for r in db.execute(f"PRAGMA foreign_key_list({name})")},
            "index": indexes,
            "checks": _checks(sql),
        }
    return schema


def test_migrations_match_reference_schema(tmp_path: Path) -> None:
    path = tmp_path / "alembic.db"
    migrate(f"sqlite:///{path.as_posix()}")
    expected, actual = sqlite3.connect(":memory:"), sqlite3.connect(path)
    expected.executescript(REFERENCE.read_text(encoding="utf-8"))
    try:
        assert len(_describe(expected)) == 13  # 9 tables et 4 triggers
        assert _describe(actual) == _describe(expected)
    finally:
        expected.close()
        actual.close()


CLIENT = (
    "INSERT INTO client(agence_id, identifiant, nom, date_naissance, revenu_mensuel,"
    " charges_mensuelles, incidents_paiement) VALUES (1, {}, 'a', '1990-01-01', {}, {}, {})"
)
DEMANDE = (
    "INSERT INTO demande_credit(agence_id, client_id, reference, type_credit, montant,"
    " duree_mois, taux_annuel) VALUES (1, 1, {}, {}, {}, {}, {})"
)


@pytest.fixture
def filled(db: Session) -> Session:
    for statement in (
        "INSERT INTO agence(code, nom) VALUES ('AG001', 'Agence')",
        CLIENT.format("'C001'", 100, 10, 0),
        DEMANDE.format("'D001'", "'AUTO'", 10, 12, 1),
        "INSERT INTO evaluation(demande_id, parametre_id, ratio_endettement_pct, score,"
        " mensualite, taux_effort_pct, decision_auto, entrees)"
        " VALUES (1, 1, 1, 1, 1, 1, 'REFUSEE', '{}')",
        "INSERT INTO journal_audit(action, entite) VALUES ('TEST', 'x')",
    ):
        db.execute(text(statement))
    db.commit()
    return db


@pytest.mark.parametrize(
    "statement",
    [
        CLIENT.format("'X1'", -5, 0, 0),
        CLIENT.format("'X2'", 100, 100, 0),
        CLIENT.format("'C001'", 100, 10, 0),
        CLIENT.format("'X3'", 100, 10, -1),
        DEMANDE.format("'Z1'", "'AUTO'", 10, 999, 1),
        DEMANDE.format("'D001'", "'AUTO'", 10, 12, 1),
        DEMANDE.format("'Z2'", "'AUTO'", 0, 12, 1),
        DEMANDE.format("'Z3'", "'AUTO'", 10, 12, -1),
        DEMANDE.format("'Z4'", "'VOYAGE'", 10, 12, 1),
        "INSERT INTO client(agence_id, identifiant, nom, date_naissance, revenu_mensuel,"
        " charges_mensuelles) VALUES (99, 'X4', 'a', '1990-01-01', 10, 1)",
    ],
)
def test_database_rejects_invalid_rows(filled: Session, statement: str) -> None:
    with pytest.raises(IntegrityError):
        filled.execute(text(statement))


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE evaluation SET score = 2",
        "DELETE FROM evaluation",
        "UPDATE journal_audit SET action = 'y'",
        "DELETE FROM journal_audit",
    ],
)
def test_cr11_history_is_immutable(filled: Session, statement: str) -> None:
    with pytest.raises(DBAPIError, match="immuable"):
        filled.execute(text(statement))


@pytest.mark.skipif(SERVER_URL is None, reason="TRUNCATE n'existe pas sur SQLite")
@pytest.mark.parametrize("table", ["evaluation", "journal_audit"])
def test_truncate_is_rejected(filled: Session, table: str) -> None:
    with pytest.raises(DBAPIError, match="immuable"):
        filled.execute(text(f"TRUNCATE {table}"))


def test_first_version_of_parameters(db: Session) -> None:
    row = db.execute(
        text(
            "SELECT version, seuil_score_accept, seuil_score_etude, seuil_taux_effort,"
            " penalite_incident, actif FROM parametre_scoring"
        )
    ).one()
    assert tuple(row) == (1, 60, 40, 40, 10, 1)
