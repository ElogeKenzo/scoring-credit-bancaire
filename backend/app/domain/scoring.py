"""Moteur de scoring pur : miroir des helpers de ``Credit2Relationnel.atl``.

Aucun seuil n'est écrit ici : ils arrivent tous par ``ScoringParameters``.
"""

import math
from dataclasses import asdict, dataclass
from enum import StrEnum


class DecisionAuto(StrEnum):
    ACCEPTEE = "ACCEPTEE"
    A_ETUDIER = "A_ETUDIER"
    REFUSEE = "REFUSEE"


@dataclass(frozen=True, slots=True)
class ScoringInput:
    revenu_mensuel: int
    charges_mensuelles: int
    incidents_paiement: int
    montant: int
    duree_mois: int
    taux_annuel: float

    def as_dict(self) -> dict[str, int | float]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ScoringParameters:
    version: int
    seuil_score_accept: int
    seuil_score_etude: int
    seuil_taux_effort: int
    penalite_incident: int


@dataclass(frozen=True, slots=True)
class ScoringResult:
    version_regles: int
    ratio_endettement_pct: int
    score: int
    mensualite: int
    taux_effort_pct: int
    decision_auto: DecisionAuto
    motifs: tuple[str, ...]


def round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


def compute_ratio_endettement(charges: int, revenu: int) -> int:
    return round_half_up(100 * charges / revenu)


def compute_score(ratio: int, incidents: int, penalite: int) -> int:
    return max(0, 100 - ratio - penalite * incidents)


def compute_mensualite(montant: int, duree_mois: int, taux_annuel: float) -> int:
    """Annuités constantes. Le facteur est calculé par produit itéré, comme dans l'ATL."""
    r = taux_annuel / 1200
    facteur = 1.0
    for _ in range(duree_mois):
        facteur *= 1 + r
    if facteur == 1.0:
        # r = 0, ou taux si petit que 1 + r vaut 1 en double précision.
        return round_half_up(montant / duree_mois)
    if math.isinf(montant * r * facteur):
        # Limite de la formule quand (1 + r)^n dépasse la double précision.
        return round_half_up(montant * r)
    return round_half_up(montant * r * facteur / (facteur - 1))


def compute_taux_effort(charges: int, mensualite: int, revenu: int) -> int:
    return round_half_up(100 * (charges + mensualite) / revenu)


def decide(score: int, taux_effort: int, p: ScoringParameters) -> DecisionAuto:
    if score >= p.seuil_score_accept and taux_effort <= p.seuil_taux_effort:
        return DecisionAuto.ACCEPTEE
    if score >= p.seuil_score_etude:
        return DecisionAuto.A_ETUDIER
    return DecisionAuto.REFUSEE


def explain(score: int, taux_effort: int, p: ScoringParameters) -> tuple[str, ...]:
    """Motifs affichés : chaque seuil comparé à la valeur obtenue."""
    motifs = []
    if score >= p.seuil_score_accept:
        motifs.append(f"Score {score} ≥ {p.seuil_score_accept}")
    elif score >= p.seuil_score_etude:
        motifs.append(f"Score {score} < {p.seuil_score_accept}")
        motifs.append(f"Score {score} ≥ {p.seuil_score_etude}")
    else:
        motifs.append(f"Score {score} < {p.seuil_score_etude}")
    sign = "≤" if taux_effort <= p.seuil_taux_effort else ">"
    motifs.append(f"Taux d'effort {taux_effort} % {sign} {p.seuil_taux_effort} %")
    return tuple(motifs)


def evaluate(data: ScoringInput, parameters: ScoringParameters) -> ScoringResult:
    ratio = compute_ratio_endettement(data.charges_mensuelles, data.revenu_mensuel)
    score = compute_score(ratio, data.incidents_paiement, parameters.penalite_incident)
    mensualite = compute_mensualite(data.montant, data.duree_mois, data.taux_annuel)
    taux_effort = compute_taux_effort(data.charges_mensuelles, mensualite, data.revenu_mensuel)
    return ScoringResult(
        version_regles=parameters.version,
        ratio_endettement_pct=ratio,
        score=score,
        mensualite=mensualite,
        taux_effort_pct=taux_effort,
        decision_auto=decide(score, taux_effort, parameters),
        motifs=explain(score, taux_effort, parameters),
    )
