"""Import du jeu de données de la chaîne IDM (F-23).

Lit ``banque_relationnel.xmi`` (sortie ATL) ou ``schema.sql`` (sortie Acceleo). Les résultats de
scoring présents dans ces fichiers sont ignorés : les demandes arrivent en ``BROUILLON`` et seul
le moteur de l'application les évalue.
"""

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from defusedxml import ElementTree
from sqlalchemy.orm import Session

from app.core.errors import DonneesInvalidesError
from app.core.temps import today
from app.db import repositories as repo
from app.db.models import Agence, Client, DemandeCredit
from app.domain import regles
from app.domain.etats import StatutDemande
from app.services.audit import Action, record

type Row = dict[str, str]
_DENIED = {sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH, sqlite3.SQLITE_PRAGMA}


@dataclass(frozen=True, slots=True)
class ImportReport:
    clients: int
    demandes: int


def _read_xmi(path: Path) -> tuple[list[Row], list[Row]]:
    tables: dict[str, list[Row]] = {}
    for table in ElementTree.parse(path).iter("tables"):
        columns = [column.attrib["nom"] for column in table.iter("colonnes")]
        tables[table.attrib["nom"]] = [
            {
                columns[int(cell.attrib["colonne"].rsplit(".", 1)[1])]: cell.attrib["valeur"]
                for cell in line.iter("cellules")
            }
            for line in table.iter("lignes")
        ]
    return tables["CLIENT"], tables["DEMANDE"]


def _read_sql(path: Path) -> tuple[list[Row], list[Row]]:
    """Exécute le script dans une base en mémoire, sans accès au disque."""
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.set_authorizer(
            lambda action, *_: sqlite3.SQLITE_DENY if action in _DENIED else sqlite3.SQLITE_OK
        )
        db.executescript(path.read_text(encoding="utf-8"))

        def rows(query: str) -> list[Row]:
            return [{k: str(row[k]) for k in row.keys()} for row in db.execute(query)]  # noqa: SIM118

        return (
            rows("SELECT * FROM CLIENT ORDER BY id"),
            rows("SELECT * FROM DEMANDE ORDER BY id"),
        )


def import_file(
    session: Session, path: Path, *, agence: Agence, cree_par: int | None
) -> ImportReport:
    """Ajoute les clients et demandes absents de l'agence ; rejouable sans doublon."""
    try:
        clients, demandes = _read_xmi(path) if path.suffix == ".xmi" else _read_sql(path)
        report = _insert(session, clients, demandes, agence=agence, cree_par=cree_par)
    except (KeyError, IndexError, ValueError, ElementTree.ParseError, sqlite3.Error) as exc:
        session.rollback()
        raise DonneesInvalidesError("Fichier IDM illisible ou incomplet.") from exc
    record(
        session,
        Action.IMPORT_IDM,
        "agence",
        agence.id,
        acteur_id=cree_par,
        clients=report.clients,
        demandes=report.demandes,
    )
    session.commit()
    return report


def _insert(
    session: Session,
    clients: list[Row],
    demandes: list[Row],
    *,
    agence: Agence,
    cree_par: int | None,
) -> ImportReport:
    ids: dict[str, str] = {}
    new_clients = new_demandes = 0
    for row in clients:
        ids[row["id"]] = row["identifiant"]
        if repo.client_exists(session, agence.id, row["identifiant"]):
            continue
        client = Client(
            agence_id=agence.id,
            identifiant=row["identifiant"],
            nom=row["nom"],
            # L'IDM ne fournit qu'un âge : 1er janvier de l'année correspondante (D-11).
            date_naissance=date(today().year - int(row["age"]), 1, 1),
            revenu_mensuel=int(row["revenu"]),
            charges_mensuelles=int(row["charges"]),
            incidents_paiement=int(row["incidents"]),
        )
        regles.check(
            regles.client_violations(
                revenu=client.revenu_mensuel,
                charges=client.charges_mensuelles,
                incidents=client.incidents_paiement,
                date_naissance=client.date_naissance,
                today=today(),
            )
        )
        session.add(client)
        new_clients += 1
    session.flush()
    for row in demandes:
        if repo.demande_exists(session, agence.id, row["reference"]):
            continue
        owner = repo.get_client_by_identifiant(session, agence.id, ids[row["clientId"]])
        if owner is None:
            raise KeyError(row["clientId"])
        demande = DemandeCredit(
            agence_id=agence.id,
            client_id=owner.id,
            reference=row["reference"],
            type_credit=row["typeCredit"],
            montant=int(row["montant"]),
            duree_mois=int(row["duree"]),
            taux_annuel=float(row["taux"]),
            statut=StatutDemande.BROUILLON,
            cree_par=cree_par,
        )
        regles.check(
            regles.demande_violations(
                montant=demande.montant,
                duree_mois=demande.duree_mois,
                taux_annuel=demande.taux_annuel,
            )
        )
        session.add(demande)
        session.flush()
        repo.add_historique(
            session,
            demande_id=demande.id,
            origin=None,
            target=StatutDemande.BROUILLON,
            acteur_id=cree_par,
        )
        new_demandes += 1
    return ImportReport(new_clients, new_demandes)
