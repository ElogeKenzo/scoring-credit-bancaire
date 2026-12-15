"""Moteur de scoring : conformité à l'IDM et cas limites."""

import ast
import inspect

import pytest

from app.domain import scoring
from app.domain.scoring import ScoringInput, ScoringParameters, evaluate
from tests.reference import CLIENTS, DEMANDES, DemandeRef

V1 = ScoringParameters(
    version=1,
    seuil_score_accept=60,
    seuil_score_etude=40,
    seuil_taux_effort=40,
    penalite_incident=10,
)


def data(**changes: float) -> ScoringInput:
    base: dict[str, float] = {
        "revenu_mensuel": 650_000,
        "charges_mensuelles": 120_000,
        "incidents_paiement": 0,
        "montant": 2_000_000,
        "duree_mois": 24,
        "taux_annuel": 9.5,
    }
    return ScoringInput(**(base | changes))  # type: ignore[arg-type]


@pytest.mark.parametrize("ref", DEMANDES, ids=lambda d: d.reference)
def test_annexe_e(ref: DemandeRef) -> None:
    client = CLIENTS[ref.client]
    result = evaluate(
        ScoringInput(
            client.revenu, client.charges, client.incidents, ref.montant, ref.duree, ref.taux
        ),
        V1,
    )
    assert result.ratio_endettement_pct == client.ratio
    assert result.score == client.score
    assert result.mensualite == ref.mensualite
    assert result.taux_effort_pct == ref.taux_effort
    assert result.decision_auto == ref.decision
    assert result.version_regles == 1


@pytest.mark.parametrize(
    ("value", "expected"), [(0.5, 1), (1.5, 2), (2.5, 3), (2.49, 2), (0.0, 0), (17.6, 18)]
)
def test_round_half_up(value: float, expected: int) -> None:
    assert scoring.round_half_up(value) == expected


def test_zero_rate_divides_amount_by_duration() -> None:
    assert scoring.compute_mensualite(500_000, 10, 0.0) == 50_000
    assert scoring.compute_mensualite(1_000, 3, 0.0) == 333


def test_score_never_goes_below_zero() -> None:
    result = evaluate(data(incidents_paiement=50), V1)
    assert result.score == 0
    assert result.decision_auto == "REFUSEE"


def test_longest_duration() -> None:
    # 45 000 000 XAF à 6,5 % sur 360 mois : 284 430,6 par la formule fermée.
    assert scoring.compute_mensualite(45_000_000, 360, 6.5) == 284_431


def test_extreme_rates_do_not_overflow() -> None:
    assert scoring.compute_mensualite(1_000, 360, 1_200_000.0) == 1_000_000
    assert scoring.compute_mensualite(1_200, 12, 1e-15) == 100


@pytest.mark.parametrize(
    ("score", "effort", "expected"),
    [
        (60, 40, "ACCEPTEE"),
        (59, 40, "A_ETUDIER"),
        (60, 41, "A_ETUDIER"),
        (40, 90, "A_ETUDIER"),
        (39, 10, "REFUSEE"),
    ],
)
def test_decision_thresholds(score: int, effort: int, expected: str) -> None:
    assert scoring.decide(score, effort, V1) == expected


def test_thresholds_come_from_parameters() -> None:
    strict = ScoringParameters(2, 90, 85, 10, 1)
    result = evaluate(data(incidents_paiement=1), strict)
    assert result.score == 81
    assert result.decision_auto == "REFUSEE"
    assert result.motifs == ("Score 81 < 85", "Taux d'effort 33 % > 10 %")


def test_reasons() -> None:
    assert evaluate(data(), V1).motifs == ("Score 82 ≥ 60", "Taux d'effort 33 % ≤ 40 %")
    assert evaluate(data(incidents_paiement=3), V1).motifs == (
        "Score 52 < 60",
        "Score 52 ≥ 40",
        "Taux d'effort 33 % ≤ 40 %",
    )


def test_no_threshold_is_hard_coded() -> None:
    """Les seuils 60, 40 et la pénalité 10 ne doivent apparaître nulle part dans le moteur."""
    tree = ast.parse(inspect.getsource(scoring))
    numbers = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)}
    assert not numbers & {60, 40, 10}
