"""Cas d'usage des demandes : création, soumission, décision, contestation, simulation."""

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflitError, IntrouvableError
from app.core.temps import today
from app.db import repositories as repo
from app.db.models import (
    DemandeCredit,
    Evaluation,
    ParametreScoring,
    Role,
    Utilisateur,
    utcnow,
)
from app.domain import regles
from app.domain.etats import (
    STATUT_PAR_DECISION_ANALYSTE,
    STATUT_PAR_DECISION_AUTO,
    STATUTS_CLOS,
    DecisionAnalyste,
    StatutDemande,
    check_transition,
)
from app.domain.scoring import ScoringInput, ScoringParameters, ScoringResult, evaluate
from app.services.acces import check_agence, refuse
from app.services.audit import Action, record
from app.services.notifications import Notification

DOUBLON = "Cette référence existe déjà dans l'agence."
CLIENT_AUTRE_AGENCE = regles.Violation(
    "clientMemeAgence", "client_id", "Le client doit exister et appartenir à votre agence."
)
CLIENT_ANONYMISE = regles.Violation(
    "clientAnonymise", "client_id", "Ce client est anonymisé : aucune demande n'est possible."
)
HORS_BORNES = regles.Violation(
    "resultatHorsBornes",
    "montant",
    "Le montant, la durée et le taux donnent une mensualité impossible à enregistrer.",
)


# --- Lecture -----------------------------------------------------------------------------


def get_demande(session: Session, user: Utilisateur, demande_id: int) -> DemandeCredit:
    demande = repo.get_demande(session, demande_id)
    if demande is None:
        raise IntrouvableError("Demande introuvable.")
    check_agence(session, user, demande.agence_id, "demande_credit", demande.id)
    return demande


# --- Saisie ------------------------------------------------------------------------------


def _check_client(session: Session, agence_id: int | None, client_id: int) -> None:
    client = repo.get_client(session, client_id)
    if client is None or client.agence_id != agence_id:
        regles.check([CLIENT_AUTRE_AGENCE])
    elif client.anonymise_le:
        regles.check([CLIENT_ANONYMISE])


def _check_demande(demande: DemandeCredit) -> None:
    regles.check(
        regles.demande_violations(
            montant=demande.montant, duree_mois=demande.duree_mois, taux_annuel=demande.taux_annuel
        )
    )


def create_demande(session: Session, user: Utilisateur, data: dict[str, Any]) -> DemandeCredit:
    _check_client(session, user.agence_id, data["client_id"])
    demande = DemandeCredit(
        agence_id=user.agence_id, cree_par=user.id, statut=StatutDemande.BROUILLON, **data
    )
    _check_demande(demande)
    if repo.demande_exists(session, demande.agence_id, demande.reference):
        raise ConflitError(DOUBLON)
    session.add(demande)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflitError(DOUBLON) from exc
    repo.add_historique(
        session,
        demande_id=demande.id,
        origin=None,
        target=StatutDemande.BROUILLON,
        acteur_id=user.id,
    )
    record(session, Action.DEMANDE_CREEE, "demande_credit", demande.id, acteur_id=user.id)
    session.commit()
    session.refresh(demande)
    return demande


def update_demande(
    session: Session, user: Utilisateur, demande_id: int, version: int, changes: dict[str, Any]
) -> DemandeCredit:
    """Correction d'un brouillon, notamment après un retour de l'analyste (D-03)."""
    demande = get_demande(session, user, demande_id)
    if demande.statut != StatutDemande.BROUILLON:
        raise ConflitError("Seule une demande en brouillon peut être modifiée.")
    if demande.version != version:
        raise ConflitError("La demande a été modifiée entre-temps. Rechargez-la.")
    if "client_id" in changes:
        _check_client(session, demande.agence_id, changes["client_id"])
    for field, value in changes.items():
        setattr(demande, field, value)
    _check_demande(demande)
    record(
        session,
        Action.DEMANDE_MODIFIEE,
        "demande_credit",
        demande.id,
        acteur_id=user.id,
        champs=sorted(changes),
    )
    session.commit()
    session.refresh(demande)
    return demande


# --- Évaluation --------------------------------------------------------------------------


def to_parameters(parametre: ParametreScoring) -> ScoringParameters:
    return ScoringParameters(
        version=parametre.version,
        seuil_score_accept=parametre.seuil_score_accept,
        seuil_score_etude=parametre.seuil_score_etude,
        seuil_taux_effort=parametre.seuil_taux_effort,
        penalite_incident=parametre.penalite_incident,
    )


def _active_parametre(session: Session) -> ParametreScoring:
    parametre = repo.get_active_parametre(session)
    if parametre is None:
        raise RuntimeError("Aucune version active des paramètres de scoring.")
    return parametre


def _evaluate(data: ScoringInput, parametre: ParametreScoring) -> ScoringResult:
    """Même calcul pour la soumission et la simulation (F-12)."""
    try:
        result = evaluate(data, to_parameters(parametre))
    except OverflowError as exc:  # taux si grand que la mensualité est infinie
        raise regles.ReglesNonRespecteesError([HORS_BORNES]) from exc
    if result.mensualite < 1 or max(result.mensualite, result.taux_effort_pct) > regles.ENTIER_MAX:
        regles.check([HORS_BORNES])
    return result


def simulate(session: Session, data: ScoringInput) -> ScoringResult:
    return _evaluate(data, _active_parametre(session))


def _move(
    session: Session, demande: DemandeCredit, target: StatutDemande, acteur_id: int | None
) -> None:
    """Seul point de changement de statut : transition contrôlée et historisée."""
    origin = StatutDemande(demande.statut)
    check_transition(origin, target)
    demande.statut = target
    demande.cloturee_le = utcnow() if target in STATUTS_CLOS else None
    repo.add_historique(
        session, demande_id=demande.id, origin=origin, target=target, acteur_id=acteur_id
    )


def _notification(session: Session, demande: DemandeCredit) -> Notification | None:
    """EN_ETUDE : analystes de l'agence. Décision finale : créateur du dossier (D-12)."""
    statut = StatutDemande(demande.statut)
    if statut == StatutDemande.EN_ETUDE:
        emails = repo.list_emails(session, agence_id=demande.agence_id, role=Role.ANALYSTE)
    elif statut in STATUTS_CLOS and demande.cree_par is not None:
        creator = repo.get_utilisateur(session, demande.cree_par)
        emails = [creator.email] if creator and creator.actif else []
    else:
        emails = []
    return Notification(tuple(emails), demande.reference, statut) if emails else None


def submit(
    session: Session, user: Utilisateur, demande_id: int
) -> tuple[DemandeCredit, ScoringResult, Notification | None]:
    """Une seule transaction : statuts, évaluation, historique et audit, ou rien."""
    demande = get_demande(session, user, demande_id)
    client = demande.client
    check_transition(StatutDemande(demande.statut), StatutDemande.SOUMISE)
    if client.anonymise_le:
        regles.check([CLIENT_ANONYMISE])
    regles.check(
        regles.client_violations(
            revenu=client.revenu_mensuel,
            charges=client.charges_mensuelles,
            incidents=client.incidents_paiement,
            date_naissance=client.date_naissance,
            today=today(),
        )
    )
    _check_demande(demande)

    _move(session, demande, StatutDemande.SOUMISE, user.id)
    demande.soumise_le = utcnow()
    parametre = _active_parametre(session)
    entrees = ScoringInput(
        revenu_mensuel=client.revenu_mensuel,
        charges_mensuelles=client.charges_mensuelles,
        incidents_paiement=client.incidents_paiement,
        montant=demande.montant,
        duree_mois=demande.duree_mois,
        taux_annuel=demande.taux_annuel,
    )
    result = _evaluate(entrees, parametre)
    session.add(
        Evaluation(
            demande_id=demande.id,
            parametre_id=parametre.id,
            ratio_endettement_pct=result.ratio_endettement_pct,
            score=result.score,
            mensualite=result.mensualite,
            taux_effort_pct=result.taux_effort_pct,
            decision_auto=result.decision_auto,
            entrees=entrees.as_dict(),
            motifs=list(result.motifs),
            calcule_par=user.id,
        )
    )
    _move(session, demande, StatutDemande.EVALUEE, user.id)
    _move(session, demande, STATUT_PAR_DECISION_AUTO[result.decision_auto], user.id)
    record(
        session,
        Action.DEMANDE_SOUMISE,
        "demande_credit",
        demande.id,
        acteur_id=user.id,
        decision=result.decision_auto,
        version_regles=result.version_regles,
    )
    session.commit()
    return demande, result, _notification(session, demande)


# --- Décision manuelle et contestation ---------------------------------------------------


def decide(
    session: Session, user: Utilisateur, demande_id: int, decision: DecisionAnalyste, motif: str
) -> tuple[DemandeCredit, Notification | None]:
    demande = get_demande(session, user, demande_id)
    if demande.cree_par == user.id:
        refuse(
            session,
            user,
            "separation_des_taches",
            "Vous avez créé cette demande : une autre personne doit rendre la décision.",
            "demande_credit",
            demande_id,
        )
    if demande.statut != StatutDemande.EN_ETUDE:
        raise ConflitError("Seule une demande en étude peut recevoir une décision.")
    _move(session, demande, STATUT_PAR_DECISION_ANALYSTE[decision], user.id)
    repo.add_decision(
        session, demande_id=demande.id, analyste_id=user.id, decision=decision, motif=motif
    )
    record(
        session,
        Action.DECISION_MANUELLE,
        "demande_credit",
        demande.id,
        acteur_id=user.id,
        decision=decision,
    )
    session.commit()
    return demande, _notification(session, demande)


def is_contested(session: Session, demande_id: int) -> bool:
    return (
        repo.count_transitions(session, demande_id, StatutDemande.REJETEE, StatutDemande.EN_ETUDE)
        > 0
    )


def contest(
    session: Session, user: Utilisateur, demande_id: int, motif: str
) -> tuple[DemandeCredit, Notification | None]:
    """Le motif est exigé mais non conservé : aucune colonne ne le prévoit (Q-01)."""
    demande = get_demande(session, user, demande_id)
    if demande.statut != StatutDemande.REJETEE:
        raise ConflitError("Seule une demande rejetée peut être contestée.")
    if is_contested(session, demande.id):
        raise ConflitError("Cette demande a déjà été contestée une fois.")
    _move(session, demande, StatutDemande.EN_ETUDE, user.id)
    record(
        session,
        Action.DEMANDE_CONTESTEE,
        "demande_credit",
        demande.id,
        acteur_id=user.id,
        longueur_motif=len(motif),
    )
    session.commit()
    return demande, _notification(session, demande)
