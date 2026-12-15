"""Cas d'usage des clients : création, modification, recherche, anonymisation."""

from datetime import date
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflitError, DonneesInvalidesError, IntrouvableError
from app.core.temps import today
from app.db import repositories as repo
from app.db.models import Client, Utilisateur, utcnow
from app.domain import regles
from app.services.acces import check_agence
from app.services.audit import Action, record

DOUBLON = "Cet identifiant de client existe déjà dans l'agence."


def _check_rules(client: Client) -> None:
    regles.check(
        regles.client_violations(
            revenu=client.revenu_mensuel,
            charges=client.charges_mensuelles,
            incidents=client.incidents_paiement,
            date_naissance=client.date_naissance,
            today=today(),
        )
    )


def create_client(session: Session, user: Utilisateur, data: dict[str, Any]) -> Client:
    if user.agence_id is None:
        raise DonneesInvalidesError("Votre compte n'est rattaché à aucune agence.")
    client = Client(agence_id=user.agence_id, **data)
    _check_rules(client)
    if repo.client_exists(session, user.agence_id, client.identifiant):
        raise ConflitError(DOUBLON)
    session.add(client)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflitError(DOUBLON) from exc
    record(session, Action.CLIENT_CREE, "client", client.id, acteur_id=user.id)
    session.commit()
    return client


def update_client(
    session: Session, user: Utilisateur, client_id: int, changes: dict[str, Any]
) -> Client:
    client = _load(session, user, client_id)
    if client.anonymise_le:
        raise DonneesInvalidesError("Ce client est anonymisé et ne peut plus être modifié.")
    for field, value in changes.items():
        setattr(client, field, value)
    _check_rules(client)
    record(
        session,
        Action.CLIENT_MODIFIE,
        "client",
        client.id,
        acteur_id=user.id,
        champs=sorted(changes),
    )
    session.commit()
    return client


def anonymize_client(session: Session, user: Utilisateur, client_id: int) -> Client:
    """Retire ce qui identifie la personne ; les montants restent pour les statistiques (D-10)."""
    client = _load(session, user, client_id)
    if client.anonymise_le is None:
        client.nom = "Client anonymisé"
        client.identifiant = f"ANONYME-{client.id}"
        client.date_naissance = date(client.date_naissance.year, 1, 1)
        client.anonymise_le = utcnow()
        record(session, Action.CLIENT_ANONYMISE, "client", client.id, acteur_id=user.id)
        session.commit()
    return client


def _load(session: Session, user: Utilisateur, client_id: int) -> Client:
    client = repo.get_client(session, client_id)
    if client is None:
        raise IntrouvableError("Client introuvable.")
    check_agence(session, user, client.agence_id, "client", client.id)
    return client
