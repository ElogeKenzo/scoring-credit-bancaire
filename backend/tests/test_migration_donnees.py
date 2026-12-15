"""CR-14 : migration SQLite vers PostgreSQL, comptages et sommes de contrôle identiques."""

from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app import cli
from app.services import migration_donnees
from app.services.migration_donnees import MigrationError, migrate_data
from tests.conftest import SERVER_URL, migrate


def test_direction_is_checked(tmp_path: Path) -> None:
    url = f"sqlite:///{(tmp_path / 'a.db').as_posix()}"
    with pytest.raises(MigrationError, match="SQLite vers PostgreSQL"):
        migrate_data(url, url)


@pytest.fixture
def source(tmp_path: Path) -> str:
    url = f"sqlite:///{(tmp_path / 'source.db').as_posix()}"
    migrate(url)
    engine = create_engine(url)
    with engine.begin() as connection:
        for statement in (
            "INSERT INTO agence(id, code, nom) VALUES (7, 'AG001', 'Agence Centrale de Douala')",
            "INSERT INTO utilisateur(id, agence_id, email, nom, role, mot_de_passe_hash)"
            " VALUES (3, 7, 'a@example.com', 'Élise', 'CONSEILLER', 'x')",
            "INSERT INTO client(id, agence_id, identifiant, nom, date_naissance, revenu_mensuel,"
            " charges_mensuelles) VALUES (41, 7, 'C001', 'Mballa Jean', '1991-01-01', 650000, 1)",
            "INSERT INTO demande_credit(id, agence_id, client_id, reference, type_credit, montant,"
            " duree_mois, taux_annuel, soumise_le)"
            " VALUES (9, 7, 41, 'D001', 'AUTO', 10, 12, 7.35, '2026-12-14 10:00:00.123456')",
            "INSERT INTO evaluation(demande_id, parametre_id, ratio_endettement_pct, score,"
            " mensualite, taux_effort_pct, decision_auto, entrees, motifs)"
            " VALUES (9, 1, 1, 1, 1, 1, 'REFUSEE', '{\"taux_annuel\": 7.35}',"
            " '[\"Score 1 < 40\"]')",
            "INSERT INTO journal_audit(acteur_id, action, entite) VALUES (3, 'TEST', 'x')",
        ):
            connection.execute(text(statement))
    engine.dispose()
    return url


@pytest.mark.skipif(SERVER_URL is None, reason="exige PostgreSQL")
def test_cr14_migration(source: str, database_url: str, db: Session) -> None:
    report = {r.table: r.lignes for r in migrate_data(source, database_url)}
    assert report["parametre_scoring"] == report["evaluation"] == report["journal_audit"] == 1
    assert len(report) == 9
    row = db.execute(text("SELECT id, taux_annuel FROM demande_credit")).one()
    assert tuple(row) == (9, 7.35)
    # Les séquences repartent après le plus grand identifiant copié.
    inserted = db.scalar(text("INSERT INTO agence(code, nom) VALUES ('B', 'B') RETURNING id"))
    assert inserted == 8
    db.commit()
    with pytest.raises(MigrationError, match="déjà des données"):
        migrate_data(source, database_url)


@pytest.mark.skipif(SERVER_URL is None, reason="exige PostgreSQL")
def test_mismatch_cancels_everything(
    source: str, database_url: str, db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    results = iter([(1, "a"), (1, "b")])
    monkeypatch.setattr(migration_donnees, "_read", lambda *_: next(results))
    assert cli.main(["migrer-donnees", source]) == 1
    assert db.scalar(text("SELECT COUNT(*) FROM agence")) == 0
    assert db.scalar(text("SELECT COUNT(*) FROM parametre_scoring")) == 1
