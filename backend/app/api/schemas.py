"""Schémas Pydantic : entrées strictes (champs inconnus refusés) et réponses."""

from collections.abc import Sequence
from datetime import date, datetime
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    computed_field,
    model_validator,
)

from app.core.temps import today
from app.db.models import Role
from app.domain import regles
from app.domain.etats import DecisionAnalyste, StatutDemande
from app.domain.scoring import DecisionAuto

TypeCredit = Literal["CONSOMMATION", "IMMOBILIER", "AUTO"]


def _no_control_character(value: str) -> str:
    if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
        raise ValueError("Caractère de contrôle interdit.")
    return value


def _texte(minimum: int, maximum: int) -> Any:
    """Espaces retirés avant le contrôle de longueur : un texte vide est refusé."""
    return StringConstraints(strip_whitespace=True, min_length=minimum, max_length=maximum)


Texte = Annotated[str, AfterValidator(_no_control_character)]
Nom = Annotated[str, _texte(1, 120), AfterValidator(_no_control_character)]
Code = Annotated[str, _texte(1, 20), AfterValidator(_no_control_character)]
Motif = Annotated[str, _texte(5, 1000), AfterValidator(_no_control_character)]
MotDePasse = Annotated[str, StringConstraints(min_length=12, max_length=128)]
Id = Annotated[int, Field(ge=1, le=regles.ENTIER_MAX)]


def _entier(minimum: int) -> Any:
    """Le minimum est documenté ici et contrôlé par la règle métier, qui porte le message."""
    return Field(
        strict=True,
        ge=-regles.ENTIER_MAX,
        le=regles.ENTIER_MAX,
        json_schema_extra={"minimum": minimum},
    )


EntierPositif = Annotated[int, _entier(1)]
EntierPositifOuNul = Annotated[int, _entier(0)]
DureeMois = Annotated[
    int, Field(strict=True, json_schema_extra={"minimum": 1, "maximum": regles.DUREE_MAX_MOIS})
]
Taux = Annotated[float, Field(strict=True, allow_inf_nan=False, json_schema_extra={"minimum": 0})]


class Entree(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Sortie(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Erreurs et authentification ---------------------------------------------------------


class Erreur(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]] = []


class Login(Entree):
    email: EmailStr
    mot_de_passe: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class UtilisateurOut(Sortie):
    id: int
    email: str
    nom: str
    role: Role
    agence_code: str | None
    agence_nom: str | None
    actif: bool
    verrouille_jusqua: datetime | None


class UtilisateurCreation(Entree):
    email: EmailStr
    nom: Nom
    role: Role
    agence_code: Code | None = None
    mot_de_passe: MotDePasse


class UtilisateurModification(Entree):
    actif: bool | None = None
    mot_de_passe: MotDePasse | None = None


# --- Clients -----------------------------------------------------------------------------


class ClientCreation(Entree):
    identifiant: Code
    nom: Nom
    date_naissance: date
    revenu_mensuel: EntierPositif
    charges_mensuelles: EntierPositifOuNul
    incidents_paiement: EntierPositifOuNul = 0

    @model_validator(mode="after")
    def _regles(self) -> Self:
        regles.check(
            regles.client_violations(
                revenu=self.revenu_mensuel,
                charges=self.charges_mensuelles,
                incidents=self.incidents_paiement,
                date_naissance=self.date_naissance,
                today=today(),
            )
        )
        return self


class ClientModification(Entree):
    """Champs absents ou nuls : inchangés. Les règles portent sur la fiche complète."""

    nom: Nom | None = None
    date_naissance: date | None = None
    revenu_mensuel: EntierPositif | None = None
    charges_mensuelles: EntierPositifOuNul | None = None
    incidents_paiement: EntierPositifOuNul | None = None


class ClientOut(Sortie):
    id: int
    identifiant: str
    nom: str
    date_naissance: date
    revenu_mensuel: int
    charges_mensuelles: int
    incidents_paiement: int
    cree_le: datetime
    anonymise_le: datetime | None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def age(self) -> int:
        return regles.compute_age(self.date_naissance, today())


# --- Demandes ----------------------------------------------------------------------------


class DemandeCreation(Entree):
    client_id: Id
    reference: Code
    type_credit: TypeCredit
    montant: EntierPositif
    duree_mois: DureeMois
    taux_annuel: Taux

    @model_validator(mode="after")
    def _regles(self) -> Self:
        regles.check(
            regles.demande_violations(
                montant=self.montant, duree_mois=self.duree_mois, taux_annuel=self.taux_annuel
            )
        )
        return self


class DemandeModification(Entree):
    version: Id
    client_id: Id | None = None
    type_credit: TypeCredit | None = None
    montant: EntierPositif | None = None
    duree_mois: DureeMois | None = None
    taux_annuel: Taux | None = None


class ClientResume(Sortie):
    id: int
    identifiant: str
    nom: str


class DemandeOut(Sortie):
    id: int
    client: ClientResume
    reference: str
    type_credit: TypeCredit
    montant: int
    duree_mois: int
    taux_annuel: float
    statut: StatutDemande
    cree_par: int | None
    cree_le: datetime
    soumise_le: datetime | None
    cloturee_le: datetime | None
    version: int


class ChangementStatut(Sortie):
    ancien_statut: StatutDemande | None
    nouveau_statut: StatutDemande
    change_le: datetime


class DecisionOut(Sortie):
    decision: DecisionAnalyste
    motif: str
    decide_le: datetime


class DemandeDetail(DemandeOut):
    historique: list[ChangementStatut]
    decisions: list[DecisionOut]
    contestable: bool


class EvaluationOut(Sortie):
    version_regles: int
    ratio_endettement_pct: int
    score: int = Field(ge=0, le=100)
    mensualite: int
    taux_effort_pct: int
    decision_auto: DecisionAuto
    motifs: list[str]


class SoumissionOut(EvaluationOut):
    statut: StatutDemande


class EvaluationHistorique(EvaluationOut):
    id: int
    entrees: dict[str, float]
    calcule_le: datetime


class DecisionManuelle(Entree):
    decision: DecisionAnalyste
    motif: Motif


class Contestation(Entree):
    motif: Motif


class StatutOut(Sortie):
    id: int
    statut: StatutDemande
    version: int


class Simulation(Entree):
    revenu_mensuel: EntierPositif
    charges_mensuelles: EntierPositifOuNul
    incidents_paiement: EntierPositifOuNul
    montant: EntierPositif
    duree_mois: DureeMois
    taux_annuel: Taux

    @model_validator(mode="after")
    def _regles(self) -> Self:
        client = regles.client_violations(
            revenu=self.revenu_mensuel,
            charges=self.charges_mensuelles,
            incidents=self.incidents_paiement,
            date_naissance=today(),
            today=today(),
        )
        # La simulation ne demande pas de date de naissance : ageValide est sans objet.
        violations = [v for v in client if v.regle != "ageValide"]
        violations += regles.demande_violations(
            montant=self.montant, duree_mois=self.duree_mois, taux_annuel=self.taux_annuel
        )
        regles.check(violations)
        return self


# --- Paramètres, tableau de bord, audit --------------------------------------------------


class ParametreCreation(Entree):
    seuil_score_accept: int = Field(strict=True, ge=0, le=100)
    seuil_score_etude: int = Field(strict=True, ge=0, le=100)
    seuil_taux_effort: int = Field(strict=True, ge=0, le=100)
    penalite_incident: int = Field(strict=True, ge=0, le=100)

    @model_validator(mode="after")
    def _seuils(self) -> Self:
        if self.seuil_score_accept <= self.seuil_score_etude:
            regles.check(
                [
                    regles.Violation(
                        "seuilsCoherents",
                        "seuil_score_accept",
                        "Le seuil d'acceptation doit être supérieur au seuil d'étude.",
                    )
                ]
            )
        return self


class ParametreOut(Sortie):
    id: int
    version: int
    seuil_score_accept: int
    seuil_score_etude: int
    seuil_taux_effort: int
    penalite_incident: int
    actif: bool
    cree_le: datetime


class Repartition(BaseModel):
    libelle: str
    nombre: int
    montant: int


class TableauDeBord(BaseModel):
    par_decision: list[Repartition]
    par_statut: list[Repartition]
    total_demandes: int
    montant_total: int
    delai_moyen_secondes: float | None


class AuditOut(Sortie):
    id: int
    horodatage: datetime
    acteur_id: int | None
    action: str
    entite: str
    entite_id: int | None
    correlation_id: str | None
    details: dict[str, Any] | None


class Sante(BaseModel):
    statut: Literal["ok", "indisponible"]
    base_de_donnees: Literal["ok", "indisponible"]


class PageOut[T](BaseModel):
    elements: Sequence[T]
    page: int
    size: int
    total: int
