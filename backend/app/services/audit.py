"""Journal d'audit : identifiants techniques seulement, jamais de donnée personnelle."""

from enum import StrEnum

from sqlalchemy.orm import Session

from app.core.logging import correlation_id
from app.db.models import JournalAudit


class Action(StrEnum):
    LOGIN_OK = "LOGIN_OK"
    LOGIN_KO = "LOGIN_KO"
    COMPTE_VERROUILLE = "COMPTE_VERROUILLE"
    JETON_RENOUVELE = "JETON_RENOUVELE"
    JETON_REVOQUE = "JETON_REVOQUE"
    ACCES_REFUSE = "ACCES_REFUSE"
    UTILISATEUR_CREE = "UTILISATEUR_CREE"
    UTILISATEUR_MODIFIE = "UTILISATEUR_MODIFIE"
    CLIENT_CREE = "CLIENT_CREE"
    CLIENT_MODIFIE = "CLIENT_MODIFIE"
    CLIENT_ANONYMISE = "CLIENT_ANONYMISE"
    DEMANDE_CREEE = "DEMANDE_CREEE"
    DEMANDE_MODIFIEE = "DEMANDE_MODIFIEE"
    DEMANDE_SOUMISE = "DEMANDE_SOUMISE"
    DECISION_MANUELLE = "DECISION_MANUELLE"
    DEMANDE_CONTESTEE = "DEMANDE_CONTESTEE"
    PARAMETRES_CREES = "PARAMETRES_CREES"
    PARAMETRES_ACTIVES = "PARAMETRES_ACTIVES"
    EXPORT_CSV = "EXPORT_CSV"
    IMPORT_IDM = "IMPORT_IDM"


def record(
    session: Session,
    action: Action,
    entite: str,
    entite_id: int | None = None,
    *,
    acteur_id: int | None = None,
    **details: str | int | bool | list[str] | None,
) -> None:
    """Ajoute la ligne à la transaction en cours, sans la valider."""
    session.add(
        JournalAudit(
            action=action,
            entite=entite,
            entite_id=entite_id,
            acteur_id=acteur_id,
            correlation_id=correlation_id.get(),
            details=details or None,
        )
    )
