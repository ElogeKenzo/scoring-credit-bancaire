"""Modèles SQLAlchemy. Les contraintes et triggers sont créés par les migrations Alembic."""

from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import Boolean, Date, Double, ForeignKey, Identity, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.db.types import PortableJSON, UtcDateTime


def utcnow() -> datetime:
    return datetime.now(UTC)


class Role(StrEnum):
    CONSEILLER = "CONSEILLER"
    ANALYSTE = "ANALYSTE"
    RESPONSABLE = "RESPONSABLE"
    ADMIN = "ADMIN"
    AUDITEUR = "AUDITEUR"


class Base(DeclarativeBase):
    type_annotation_map = {  # noqa: RUF012
        str: Text,
        int: Integer,
        float: Double,
        bool: Boolean,
        date: Date,
        datetime: UtcDateTime,
    }


class _WithId(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)


class Agence(_WithId):
    __tablename__ = "agence"
    code: Mapped[str]
    nom: Mapped[str]
    ville: Mapped[str | None]


class Utilisateur(_WithId):
    __tablename__ = "utilisateur"
    agence_id: Mapped[int | None] = mapped_column(ForeignKey("agence.id"))
    email: Mapped[str]
    nom: Mapped[str]
    role: Mapped[str]
    mot_de_passe_hash: Mapped[str]
    tentatives_echec: Mapped[int] = mapped_column(default=0)
    verrouille_jusqua: Mapped[datetime | None]
    actif: Mapped[bool] = mapped_column(default=True)
    cree_le: Mapped[datetime] = mapped_column(default=utcnow)
    agence: Mapped[Agence | None] = relationship(lazy="joined")


class Client(_WithId):
    __tablename__ = "client"
    agence_id: Mapped[int] = mapped_column(ForeignKey("agence.id"))
    identifiant: Mapped[str]
    nom: Mapped[str]
    date_naissance: Mapped[date]
    revenu_mensuel: Mapped[int]
    charges_mensuelles: Mapped[int]
    incidents_paiement: Mapped[int] = mapped_column(default=0)
    cree_le: Mapped[datetime] = mapped_column(default=utcnow)
    anonymise_le: Mapped[datetime | None]


class ParametreScoring(_WithId):
    __tablename__ = "parametre_scoring"
    version: Mapped[int] = mapped_column()
    seuil_score_accept: Mapped[int]
    seuil_score_etude: Mapped[int]
    seuil_taux_effort: Mapped[int]
    penalite_incident: Mapped[int]
    actif: Mapped[bool] = mapped_column(default=False)
    cree_le: Mapped[datetime] = mapped_column(default=utcnow)


class DemandeCredit(_WithId):
    __tablename__ = "demande_credit"
    agence_id: Mapped[int] = mapped_column(ForeignKey("agence.id"))
    client_id: Mapped[int] = mapped_column(ForeignKey("client.id"))
    reference: Mapped[str]
    type_credit: Mapped[str]
    montant: Mapped[int]
    duree_mois: Mapped[int]
    taux_annuel: Mapped[float]
    statut: Mapped[str] = mapped_column(default="BROUILLON")
    cree_par: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"))
    cree_le: Mapped[datetime] = mapped_column(default=utcnow)
    soumise_le: Mapped[datetime | None]
    cloturee_le: Mapped[datetime | None]
    version: Mapped[int] = mapped_column()
    client: Mapped[Client] = relationship(lazy="joined")
    # Verrouillage optimiste : chaque UPDATE vérifie puis incrémente ``version``.
    __mapper_args__ = {"version_id_col": version}  # noqa: RUF012


class Evaluation(_WithId):
    __tablename__ = "evaluation"
    demande_id: Mapped[int] = mapped_column(ForeignKey("demande_credit.id"))
    parametre_id: Mapped[int] = mapped_column(ForeignKey("parametre_scoring.id"))
    ratio_endettement_pct: Mapped[int]
    score: Mapped[int]
    mensualite: Mapped[int]
    taux_effort_pct: Mapped[int]
    decision_auto: Mapped[str]
    entrees: Mapped[dict[str, Any]] = mapped_column(PortableJSON)
    motifs: Mapped[list[str] | None] = mapped_column(PortableJSON)
    proba_defaut: Mapped[float | None]
    calcule_le: Mapped[datetime] = mapped_column(default=utcnow)
    calcule_par: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"))
    parametre: Mapped[ParametreScoring] = relationship(lazy="joined")


class DecisionManuelle(_WithId):
    __tablename__ = "decision_manuelle"
    demande_id: Mapped[int] = mapped_column(ForeignKey("demande_credit.id"))
    analyste_id: Mapped[int] = mapped_column(ForeignKey("utilisateur.id"))
    decision: Mapped[str]
    motif: Mapped[str]
    decide_le: Mapped[datetime] = mapped_column(default=utcnow)


class HistoriqueStatut(_WithId):
    __tablename__ = "historique_statut"
    demande_id: Mapped[int] = mapped_column(ForeignKey("demande_credit.id"))
    ancien_statut: Mapped[str | None]
    nouveau_statut: Mapped[str]
    acteur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"))
    change_le: Mapped[datetime] = mapped_column(default=utcnow)


class JournalAudit(_WithId):
    __tablename__ = "journal_audit"
    horodatage: Mapped[datetime] = mapped_column(default=utcnow)
    acteur_id: Mapped[int | None] = mapped_column(ForeignKey("utilisateur.id"))
    action: Mapped[str]
    entite: Mapped[str]
    entite_id: Mapped[int | None]
    correlation_id: Mapped[str | None]
    details: Mapped[dict[str, Any] | None] = mapped_column(PortableJSON)
