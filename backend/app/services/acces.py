"""Refus d'accès journalisés : rôle, agence, séparation des tâches."""

from typing import NoReturn

from sqlalchemy.orm import Session

from app.core.errors import AccesRefuseError
from app.db.models import Utilisateur
from app.services.audit import Action, record


def refuse(
    session: Session,
    user: Utilisateur,
    motif: str,
    message: str,
    entite: str = "endpoint",
    entite_id: int | None = None,
    **details: str,
) -> NoReturn:
    session.rollback()
    record(
        session,
        Action.ACCES_REFUSE,
        entite,
        entite_id,
        acteur_id=user.id,
        motif=motif,
        **details,
    )
    session.commit()
    raise AccesRefuseError(message)


def check_agence(
    session: Session, user: Utilisateur, agence_id: int, entite: str, entite_id: int
) -> None:
    if user.agence_id is not None and user.agence_id != agence_id:
        refuse(
            session,
            user,
            "agence",
            "Cet élément appartient à une autre agence.",
            entite,
            entite_id,
        )
