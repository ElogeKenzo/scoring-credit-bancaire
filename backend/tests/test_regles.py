"""Contraintes OCL : un cas valide et un cas invalide pour chacune."""

from datetime import date
from typing import Any

import pytest

from app.domain.regles import client_violations, compute_age, demande_violations

TODAY = date(2026, 12, 14)
CLIENT: dict[str, Any] = {
    "revenu": 100,
    "charges": 10,
    "incidents": 0,
    "date_naissance": date(1990, 1, 1),
    "today": TODAY,
}


def broken(**changes: Any) -> list[str]:
    return [v.regle for v in client_violations(**(CLIENT | changes))]


@pytest.mark.parametrize(
    ("valid", "invalid", "rule"),
    [
        ({"revenu": 11}, {"revenu": 0, "charges": -0}, "revenuPositif"),
        ({"charges": 0}, {"charges": -1}, "chargesCoherentes"),
        ({"charges": 99}, {"charges": 100}, "chargesCoherentes"),
        ({"incidents": 0}, {"incidents": -1}, "incidentsPositifs"),
        (
            {"date_naissance": date(2008, 12, 14)},
            {"date_naissance": date(2008, 12, 15)},
            "ageValide",
        ),
        (
            {"date_naissance": date(1950, 12, 15)},
            {"date_naissance": date(1950, 12, 14)},
            "ageValide",
        ),
    ],
)
def test_client_rules(valid: dict[str, Any], invalid: dict[str, Any], rule: str) -> None:
    assert broken(**valid) == []
    assert rule in broken(**invalid)


def test_each_broken_rule_has_its_own_message() -> None:
    found = broken(revenu=-5, charges=-1, incidents=-1, date_naissance=date(2020, 1, 1))
    assert found == ["revenuPositif", "chargesCoherentes", "ageValide", "incidentsPositifs"]


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"montant": 0}, "montant"),
        ({"duree_mois": 0}, "duree_mois"),
        ({"duree_mois": 361}, "duree_mois"),
        ({"taux_annuel": -0.1}, "taux_annuel"),
    ],
)
def test_demande_rule(changes: dict[str, Any], field: str) -> None:
    valid: dict[str, Any] = {"montant": 1, "duree_mois": 360, "taux_annuel": 0.0}
    assert demande_violations(**valid) == []
    assert [v.champ for v in demande_violations(**(valid | changes))] == [field]


def test_age_changes_on_birthday() -> None:
    assert compute_age(date(2000, 12, 14), TODAY) == 26
    assert compute_age(date(2000, 12, 15), TODAY) == 25
