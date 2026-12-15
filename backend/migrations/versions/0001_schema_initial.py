"""Schéma initial, fidèle à schema_reference.sql."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# Types du schéma de référence (SQLite) et équivalents PostgreSQL annoncés dans son en-tête.
TIMESTAMP = sa.Text().with_variant(sa.DateTime(timezone=True), "postgresql")
DATE = sa.Text().with_variant(sa.Date(), "postgresql")
JSON = sa.Text().with_variant(postgresql.JSONB(), "postgresql")
BOOL = sa.Integer().with_variant(sa.Boolean(), "postgresql")
REAL = sa.REAL().with_variant(sa.Double(), "postgresql")  # même précision que SQLite (D-08)


def _is_sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _id() -> sa.Column:
    # Le schéma de référence n'écrit pas NOT NULL ; PostgreSQL refuse NULL sur une identité.
    return sa.Column(
        "id", sa.Integer, sa.Identity(always=True), primary_key=True, nullable=_is_sqlite()
    )


def _fk(name: str, target: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, sa.Integer, sa.ForeignKey(f"{target}.id"), nullable=nullable)


def _text(name: str, *, nullable: bool = False, **kw: object) -> sa.Column:
    return sa.Column(name, sa.Text, nullable=nullable, **kw)


def _int(name: str, default: str | None = None) -> sa.Column:
    server_default = sa.text(default) if default else None
    return sa.Column(name, sa.Integer, nullable=False, server_default=server_default)


def _now(name: str) -> sa.Column:
    return sa.Column(name, TIMESTAMP, nullable=False, server_default=sa.text("CURRENT_TIMESTAMP"))


def _bool(name: str, *, default: bool) -> sa.Column:
    return sa.Column(
        name, BOOL, nullable=False, server_default=sa.true() if default else sa.false()
    )


def _actif_check() -> list[sa.CheckConstraint]:
    # Sans objet sur PostgreSQL, où la colonne est un vrai booléen.
    return [sa.CheckConstraint("actif IN (0,1)")] if _is_sqlite() else []


def upgrade() -> None:
    op.create_table(
        "agence", _id(), _text("code", unique=True), _text("nom"), _text("ville", nullable=True)
    )
    op.create_table(
        "utilisateur",
        _id(),
        _fk("agence_id", "agence", nullable=True),
        _text("email", unique=True),
        _text("nom"),
        _text("role"),
        _text("mot_de_passe_hash"),
        _int("tentatives_echec", "0"),
        sa.Column("verrouille_jusqua", TIMESTAMP),
        _bool("actif", default=True),
        _now("cree_le"),
        sa.CheckConstraint("role IN ('CONSEILLER','ANALYSTE','RESPONSABLE','ADMIN','AUDITEUR')"),
        sa.CheckConstraint("tentatives_echec >= 0"),
        *_actif_check(),
    )
    op.create_table(
        "client",
        _id(),
        _fk("agence_id", "agence"),
        _text("identifiant"),
        _text("nom"),
        sa.Column("date_naissance", DATE, nullable=False),
        _int("revenu_mensuel"),
        _int("charges_mensuelles"),
        _int("incidents_paiement", "0"),
        _now("cree_le"),
        sa.Column("anonymise_le", TIMESTAMP),
        sa.CheckConstraint("revenu_mensuel > 0"),
        sa.CheckConstraint("charges_mensuelles >= 0 AND charges_mensuelles < revenu_mensuel"),
        sa.CheckConstraint("incidents_paiement >= 0"),
        sa.UniqueConstraint("agence_id", "identifiant"),
    )
    op.create_index("ix_client_agence_nom", "client", ["agence_id", "nom"])
    op.create_table(
        "parametre_scoring",
        _id(),
        sa.Column("version", sa.Integer, nullable=False, unique=True),
        _int("seuil_score_accept", "60"),
        _int("seuil_score_etude", "40"),
        _int("seuil_taux_effort", "40"),
        _int("penalite_incident", "10"),
        _bool("actif", default=False),
        _now("cree_le"),
        *_actif_check(),
        sa.CheckConstraint("seuil_score_accept > seuil_score_etude"),
    )
    op.create_table(
        "demande_credit",
        _id(),
        _fk("agence_id", "agence"),
        _fk("client_id", "client"),
        _text("reference"),
        _text("type_credit"),
        _int("montant"),
        _int("duree_mois"),
        sa.Column("taux_annuel", REAL, nullable=False),
        _text("statut", server_default="BROUILLON"),
        _fk("cree_par", "utilisateur", nullable=True),
        _now("cree_le"),
        sa.Column("soumise_le", TIMESTAMP),
        sa.Column("cloturee_le", TIMESTAMP),
        _int("version", "1"),
        sa.CheckConstraint("type_credit IN ('CONSOMMATION','IMMOBILIER','AUTO')"),
        sa.CheckConstraint("montant > 0"),
        sa.CheckConstraint("duree_mois > 0 AND duree_mois <= 360"),
        sa.CheckConstraint("taux_annuel >= 0"),
        sa.CheckConstraint(
            "statut IN ('BROUILLON','SOUMISE','EVALUEE','EN_ETUDE','APPROUVEE','REJETEE','ANNULEE')"
        ),
        sa.UniqueConstraint("agence_id", "reference"),
    )
    op.create_index("ix_demande_statut", "demande_credit", ["agence_id", "statut"])
    op.create_index("ix_demande_client", "demande_credit", ["client_id"])
    op.create_table(
        "evaluation",
        _id(),
        _fk("demande_id", "demande_credit"),
        _fk("parametre_id", "parametre_scoring"),
        _int("ratio_endettement_pct"),
        _int("score"),
        _int("mensualite"),
        _int("taux_effort_pct"),
        _text("decision_auto"),
        sa.Column("entrees", JSON, nullable=False),
        sa.Column("motifs", JSON),
        sa.Column("proba_defaut", REAL),
        _now("calcule_le"),
        _fk("calcule_par", "utilisateur", nullable=True),
        sa.CheckConstraint("ratio_endettement_pct >= 0"),
        sa.CheckConstraint("score BETWEEN 0 AND 100"),
        sa.CheckConstraint("mensualite > 0"),
        sa.CheckConstraint("taux_effort_pct >= 0"),
        sa.CheckConstraint("decision_auto IN ('ACCEPTEE','A_ETUDIER','REFUSEE')"),
        sa.CheckConstraint("proba_defaut BETWEEN 0 AND 1"),
    )
    op.create_index("ix_evaluation_demande", "evaluation", ["demande_id", "calcule_le"])
    op.create_table(
        "decision_manuelle",
        _id(),
        _fk("demande_id", "demande_credit"),
        _fk("analyste_id", "utilisateur"),
        _text("decision"),
        _text("motif"),
        _now("decide_le"),
        sa.CheckConstraint("decision IN ('APPROUVEE','REJETEE','RETOURNEE')"),
        sa.CheckConstraint("length(motif) >= 5"),
    )
    op.create_table(
        "historique_statut",
        _id(),
        _fk("demande_id", "demande_credit"),
        _text("ancien_statut", nullable=True),
        _text("nouveau_statut"),
        _fk("acteur_id", "utilisateur", nullable=True),
        _now("change_le"),
    )
    op.create_table(
        "journal_audit",
        _id(),
        _now("horodatage"),
        _fk("acteur_id", "utilisateur", nullable=True),
        _text("action"),
        _text("entite"),
        sa.Column("entite_id", sa.Integer),
        _text("correlation_id", nullable=True),
        sa.Column("details", JSON),
    )
    op.create_index("ix_audit_date", "journal_audit", ["horodatage"])


def downgrade() -> None:
    for table in (
        "journal_audit",
        "historique_statut",
        "decision_manuelle",
        "evaluation",
        "demande_credit",
        "parametre_scoring",
        "client",
        "utilisateur",
        "agence",
    ):
        op.drop_table(table)
