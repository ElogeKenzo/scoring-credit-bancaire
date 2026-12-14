"""Versions des paramètres de scoring (F-15)."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflitError, IntrouvableError
from app.db import repositories as repo
from app.db.models import ParametreScoring, Utilisateur
from app.services.audit import Action, record


def create_version(session: Session, user: Utilisateur, seuils: dict[str, int]) -> ParametreScoring:
    """La nouvelle version est inactive : l'activation est un acte séparé."""
    parametre = ParametreScoring(version=repo.next_parametre_version(session), **seuils)
    session.add(parametre)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflitError("Une autre version vient d'être créée. Réessayez.") from exc
    record(
        session,
        Action.PARAMETRES_CREES,
        "parametre_scoring",
        parametre.id,
        acteur_id=user.id,
        version=parametre.version,
    )
    session.commit()
    return parametre


def activate_version(session: Session, user: Utilisateur, parametre_id: int) -> ParametreScoring:
    parametre = repo.get_parametre(session, parametre_id)
    if parametre is None:
        raise IntrouvableError("Version de paramètres introuvable.")
    repo.activate_parametre(session, parametre)
    record(
        session,
        Action.PARAMETRES_ACTIVES,
        "parametre_scoring",
        parametre.id,
        acteur_id=user.id,
        version=parametre.version,
    )
    session.commit()
    return parametre
