"""Machine à états d'une demande de crédit (figure 7 du cahier des charges)."""

from enum import StrEnum

from app.domain.scoring import DecisionAuto


class StatutDemande(StrEnum):
    BROUILLON = "BROUILLON"
    SOUMISE = "SOUMISE"
    EVALUEE = "EVALUEE"
    EN_ETUDE = "EN_ETUDE"
    APPROUVEE = "APPROUVEE"
    REJETEE = "REJETEE"
    ANNULEE = "ANNULEE"


class DecisionAnalyste(StrEnum):
    APPROUVEE = "APPROUVEE"
    REJETEE = "REJETEE"
    RETOURNEE = "RETOURNEE"


_S = StatutDemande

TRANSITIONS: dict[StatutDemande, frozenset[StatutDemande]] = {
    _S.BROUILLON: frozenset({_S.SOUMISE, _S.ANNULEE}),
    _S.SOUMISE: frozenset({_S.EVALUEE}),
    _S.EVALUEE: frozenset({_S.APPROUVEE, _S.EN_ETUDE, _S.REJETEE, _S.ANNULEE}),
    _S.EN_ETUDE: frozenset({_S.APPROUVEE, _S.REJETEE, _S.BROUILLON, _S.ANNULEE}),
    _S.APPROUVEE: frozenset(),
    _S.REJETEE: frozenset({_S.EN_ETUDE}),
    _S.ANNULEE: frozenset(),
}

STATUTS_CLOS = frozenset({_S.APPROUVEE, _S.REJETEE, _S.ANNULEE})

STATUT_PAR_DECISION_AUTO = {
    DecisionAuto.ACCEPTEE: _S.APPROUVEE,
    DecisionAuto.A_ETUDIER: _S.EN_ETUDE,
    DecisionAuto.REFUSEE: _S.REJETEE,
}

STATUT_PAR_DECISION_ANALYSTE = {
    DecisionAnalyste.APPROUVEE: _S.APPROUVEE,
    DecisionAnalyste.REJETEE: _S.REJETEE,
    DecisionAnalyste.RETOURNEE: _S.BROUILLON,
}


class TransitionInterditeError(Exception):
    def __init__(self, origin: StatutDemande, target: StatutDemande) -> None:
        super().__init__(f"Transition interdite : {origin} vers {target}.")


def check_transition(origin: StatutDemande, target: StatutDemande) -> None:
    if target not in TRANSITIONS[origin]:
        raise TransitionInterditeError(origin, target)
