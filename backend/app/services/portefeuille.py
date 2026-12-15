"""Tableau de bord et export CSV du portefeuille."""

import csv
import io
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.temps import LOCAL_TZ
from app.db import repositories as repo
from app.db.models import Utilisateur
from app.services.audit import Action, record

COLONNES = (
    "reference",
    "client_identifiant",
    "client_nom",
    "type_credit",
    "montant",
    "duree_mois",
    "taux_annuel",
    "statut",
    "cree_le",
    "soumise_le",
    "cloturee_le",
    "version_regles",
    "ratio_endettement_pct",
    "score",
    "mensualite",
    "taux_effort_pct",
    "decision_auto",
)


@dataclass(frozen=True, slots=True)
class Indicateurs:
    par_decision: dict[str, tuple[int, int]]
    par_statut: dict[str, tuple[int, int]]
    delai_moyen_secondes: float | None


def compute_indicateurs(session: Session, user: Utilisateur) -> Indicateurs:
    return Indicateurs(
        par_decision=repo.count_by_decision(session, user.agence_id),
        par_statut=repo.count_by_statut(session, user.agence_id),
        delai_moyen_secondes=repo.average_processing_seconds(session, user.agence_id),
    )


def _safe(value: object) -> object:
    """Empêche un tableur d'interpréter un texte saisi comme une formule."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{value}"
    return value


def export_csv(session: Session, user: Utilisateur, filters: repo.DemandeFilter) -> bytes:
    """UTF-8 avec BOM et points-virgules, pour s'ouvrir directement dans un tableur français."""
    rows = repo.list_portefeuille(session, filters)
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(COLONNES)
    for demande, evaluation in rows:
        dates = (demande.cree_le, demande.soumise_le, demande.cloturee_le)
        writer.writerow(
            _safe(value)
            for value in (
                demande.reference,
                demande.client.identifiant,
                demande.client.nom,
                demande.type_credit,
                demande.montant,
                demande.duree_mois,
                demande.taux_annuel,
                demande.statut,
                *(d.astimezone(LOCAL_TZ).isoformat(timespec="seconds") if d else "" for d in dates),
                *(
                    (
                        evaluation.parametre.version,
                        evaluation.ratio_endettement_pct,
                        evaluation.score,
                        evaluation.mensualite,
                        evaluation.taux_effort_pct,
                        evaluation.decision_auto,
                    )
                    if evaluation
                    else ("",) * 6
                ),
            )
        )
    record(session, Action.EXPORT_CSV, "demande_credit", acteur_id=user.id, lignes=len(rows))
    session.commit()
    return buffer.getvalue().encode("utf-8-sig")
