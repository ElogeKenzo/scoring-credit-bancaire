"""Dépôts : seule couche qui connaît le SQL.

``agence_id`` vaut ``None`` pour un utilisateur transverse (administrateur ou auditeur sans
agence) ; sinon chaque lecture est filtrée sur l'agence.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, Select, func, or_, select, update
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session
from sqlalchemy.sql.expression import FunctionElement
from sqlalchemy.types import Float

from app.db.models import (
    Agence,
    Client,
    DecisionManuelle,
    DemandeCredit,
    Evaluation,
    HistoriqueStatut,
    JournalAudit,
    ParametreScoring,
    Utilisateur,
)


class _SecondsBetween(FunctionElement[float]):
    """Durée en secondes entre deux horodatages, sur les deux moteurs."""

    type = Float()
    inherit_cache = True


@compiles(_SecondsBetween, "sqlite")
def _seconds_sqlite(element: Any, compiler: Any, **kw: Any) -> str:
    start, end = (compiler.process(c, **kw) for c in element.clauses)
    return f"((julianday({end}) - julianday({start})) * 86400.0)"


@compiles(_SecondsBetween, "postgresql")
def _seconds_postgresql(element: Any, compiler: Any, **kw: Any) -> str:
    start, end = (compiler.process(c, **kw) for c in element.clauses)
    return f"CAST(EXTRACT(EPOCH FROM ({end} - {start})) AS DOUBLE PRECISION)"


@dataclass(frozen=True, slots=True)
class Page[T]:
    elements: Sequence[T]
    total: int


def _paginate[T](session: Session, query: Select[tuple[T]], page: int, size: int) -> Page[T]:
    total = session.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    rows = session.scalars(query.limit(size).offset((page - 1) * size)).unique().all()
    return Page(rows, total)


def ping(session: Session) -> None:
    session.execute(select(1))


# --- Agences et utilisateurs -------------------------------------------------------------


def get_agence_by_code(session: Session, code: str) -> Agence | None:
    return session.scalar(select(Agence).where(Agence.code == code))


def get_utilisateur(session: Session, user_id: int) -> Utilisateur | None:
    return session.get(Utilisateur, user_id)


def get_utilisateur_by_email(session: Session, email: str) -> Utilisateur | None:
    return session.scalar(select(Utilisateur).where(Utilisateur.email == email.strip().lower()))


def list_utilisateurs(session: Session, page: int, size: int) -> Page[Utilisateur]:
    return _paginate(session, select(Utilisateur).order_by(Utilisateur.email), page, size)


def increment_login_failures(session: Session, user: Utilisateur) -> int:
    """Incrément atomique : deux échecs simultanés comptent pour deux."""
    session.execute(
        update(Utilisateur)
        .where(Utilisateur.id == user.id)
        .values(tentatives_echec=Utilisateur.tentatives_echec + 1)
        .execution_options(synchronize_session=False)
    )
    session.refresh(user, ["tentatives_echec"])
    return user.tentatives_echec


def list_emails(session: Session, *, agence_id: int, role: str) -> list[str]:
    return list(
        session.scalars(
            select(Utilisateur.email).where(
                Utilisateur.agence_id == agence_id, Utilisateur.role == role, Utilisateur.actif
            )
        )
    )


# --- Clients -----------------------------------------------------------------------------


def get_client(session: Session, client_id: int) -> Client | None:
    return session.get(Client, client_id)


def get_client_by_identifiant(session: Session, agence_id: int, identifiant: str) -> Client | None:
    return session.scalar(
        select(Client).where(Client.agence_id == agence_id, Client.identifiant == identifiant)
    )


def client_exists(session: Session, agence_id: int, identifiant: str) -> bool:
    return get_client_by_identifiant(session, agence_id, identifiant) is not None


def list_clients(
    session: Session, *, agence_id: int | None, q: str | None, page: int, size: int
) -> Page[Client]:
    query = select(Client).order_by(Client.nom, Client.id)
    if agence_id is not None:
        query = query.where(Client.agence_id == agence_id)
    if q:
        needle = q.lower()
        query = query.where(
            or_(
                func.lower(Client.nom).contains(needle, autoescape=True),
                func.lower(Client.identifiant).contains(needle, autoescape=True),
            )
        )
    return _paginate(session, query, page, size)


# --- Demandes ----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DemandeFilter:
    agence_id: int | None
    statut: str | None = None
    type_credit: str | None = None
    du: datetime | None = None
    au: datetime | None = None  # borne exclue

    def for_agence(self, agence_id: int | None) -> "DemandeFilter":
        return replace(self, agence_id=agence_id)

    def conditions(self) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = []
        if self.agence_id is not None:
            conditions.append(DemandeCredit.agence_id == self.agence_id)
        if self.statut:
            conditions.append(DemandeCredit.statut == self.statut)
        if self.type_credit:
            conditions.append(DemandeCredit.type_credit == self.type_credit)
        if self.du:
            conditions.append(DemandeCredit.cree_le >= self.du)
        if self.au:
            conditions.append(DemandeCredit.cree_le < self.au)
        return conditions


def get_demande(session: Session, demande_id: int) -> DemandeCredit | None:
    return session.get(DemandeCredit, demande_id)


def demande_exists(session: Session, agence_id: int, reference: str) -> bool:
    query = select(DemandeCredit.id).where(
        DemandeCredit.agence_id == agence_id, DemandeCredit.reference == reference
    )
    return session.scalar(query) is not None


def list_demandes(
    session: Session, filters: DemandeFilter, page: int, size: int
) -> Page[DemandeCredit]:
    query = select(DemandeCredit).where(*filters.conditions()).order_by(DemandeCredit.id.desc())
    return _paginate(session, query, page, size)


def _latest_evaluation_ids() -> Select[tuple[int]]:
    return select(func.max(Evaluation.id)).group_by(Evaluation.demande_id)


def list_portefeuille(
    session: Session, filters: DemandeFilter
) -> list[tuple[DemandeCredit, Evaluation | None]]:
    """Demandes filtrées, chacune avec sa dernière évaluation."""
    latest = (
        select(func.max(Evaluation.id))
        .where(Evaluation.demande_id == DemandeCredit.id)
        .correlate(DemandeCredit)
        .scalar_subquery()
    )
    query = (
        select(DemandeCredit, Evaluation)
        .outerjoin(Evaluation, Evaluation.id == latest)
        .where(*filters.conditions())
        .order_by(DemandeCredit.id)
    )
    return [(d, e) for d, e in session.execute(query).unique()]


def list_evaluations(session: Session, demande_id: int) -> Sequence[Evaluation]:
    query = (
        select(Evaluation)
        .where(Evaluation.demande_id == demande_id)
        .order_by(Evaluation.calcule_le, Evaluation.id)
    )
    return session.scalars(query).all()


def list_historique(session: Session, demande_id: int) -> Sequence[HistoriqueStatut]:
    query = select(HistoriqueStatut).where(HistoriqueStatut.demande_id == demande_id)
    return session.scalars(query.order_by(HistoriqueStatut.id)).all()


def list_decisions(session: Session, demande_id: int) -> Sequence[DecisionManuelle]:
    query = select(DecisionManuelle).where(DecisionManuelle.demande_id == demande_id)
    return session.scalars(query.order_by(DecisionManuelle.id)).all()


def count_transitions(session: Session, demande_id: int, origin: str, target: str) -> int:
    query = select(func.count()).where(
        HistoriqueStatut.demande_id == demande_id,
        HistoriqueStatut.ancien_statut == origin,
        HistoriqueStatut.nouveau_statut == target,
    )
    return session.scalar(query) or 0


def add_historique(
    session: Session, *, demande_id: int, origin: str | None, target: str, acteur_id: int | None
) -> None:
    session.add(
        HistoriqueStatut(
            demande_id=demande_id,
            ancien_statut=origin,
            nouveau_statut=target,
            acteur_id=acteur_id,
        )
    )


def add_decision(
    session: Session, *, demande_id: int, analyste_id: int, decision: str, motif: str
) -> None:
    session.add(
        DecisionManuelle(
            demande_id=demande_id, analyste_id=analyste_id, decision=decision, motif=motif
        )
    )


# --- Paramètres de scoring ---------------------------------------------------------------


def get_active_parametre(session: Session) -> ParametreScoring | None:
    return session.scalar(select(ParametreScoring).where(ParametreScoring.actif))


def get_parametre(session: Session, parametre_id: int) -> ParametreScoring | None:
    return session.get(ParametreScoring, parametre_id)


def list_parametres(session: Session) -> Sequence[ParametreScoring]:
    return session.scalars(select(ParametreScoring).order_by(ParametreScoring.version.desc())).all()


def next_parametre_version(session: Session) -> int:
    return (session.scalar(select(func.max(ParametreScoring.version))) or 0) + 1


def activate_parametre(session: Session, parametre: ParametreScoring) -> None:
    """Bascule en une seule instruction : jamais zéro ni deux versions actives."""
    session.execute(
        update(ParametreScoring)
        .values(actif=ParametreScoring.id == parametre.id)
        .execution_options(synchronize_session=False)
    )
    session.refresh(parametre)


# --- Tableau de bord ---------------------------------------------------------------------


def count_by_decision(session: Session, agence_id: int | None) -> dict[str, tuple[int, int]]:
    """Décision automatique la plus récente de chaque demande : (nombre, montant total)."""
    query = (
        select(
            Evaluation.decision_auto,
            func.count(),
            func.coalesce(func.sum(DemandeCredit.montant), 0),
        )
        .join(DemandeCredit, DemandeCredit.id == Evaluation.demande_id)
        .where(Evaluation.id.in_(_latest_evaluation_ids()))
        .group_by(Evaluation.decision_auto)
    )
    if agence_id is not None:
        query = query.where(DemandeCredit.agence_id == agence_id)
    return {decision: (count, int(total)) for decision, count, total in session.execute(query)}


def count_by_statut(session: Session, agence_id: int | None) -> dict[str, tuple[int, int]]:
    query = select(
        DemandeCredit.statut,
        func.count(),
        func.coalesce(func.sum(DemandeCredit.montant), 0),
    ).group_by(DemandeCredit.statut)
    if agence_id is not None:
        query = query.where(DemandeCredit.agence_id == agence_id)
    return {statut: (count, int(total)) for statut, count, total in session.execute(query)}


def average_processing_seconds(session: Session, agence_id: int | None) -> float | None:
    """Délai moyen entre la soumission et la clôture des demandes closes."""
    query = select(
        func.avg(_SecondsBetween(DemandeCredit.soumise_le, DemandeCredit.cloturee_le))
    ).where(DemandeCredit.soumise_le.is_not(None), DemandeCredit.cloturee_le.is_not(None))
    if agence_id is not None:
        query = query.where(DemandeCredit.agence_id == agence_id)
    value = session.scalar(query)
    return None if value is None else float(value)


# --- Journal d'audit ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AuditFilter:
    action: str | None = None
    entite: str | None = None
    acteur_id: int | None = None
    du: datetime | None = None
    au: datetime | None = None  # borne exclue


def list_audit(session: Session, filters: AuditFilter, page: int, size: int) -> Page[JournalAudit]:
    query = select(JournalAudit).order_by(JournalAudit.id.desc())
    if filters.action:
        query = query.where(JournalAudit.action == filters.action)
    if filters.entite:
        query = query.where(JournalAudit.entite == filters.entite)
    if filters.acteur_id is not None:
        query = query.where(JournalAudit.acteur_id == filters.acteur_id)
    if filters.du:
        query = query.where(JournalAudit.horodatage >= filters.du)
    if filters.au:
        query = query.where(JournalAudit.horodatage < filters.au)
    return _paginate(session, query, page, size)


def audit_detail_exists(
    session: Session, *, action: str, key: str, value: str, since: datetime
) -> bool:
    query = (
        select(JournalAudit.id)
        .where(
            JournalAudit.horodatage >= since,
            JournalAudit.action == action,
            JournalAudit.details[key].as_string() == value,
        )
        .limit(1)
    )
    return session.scalar(query) is not None
