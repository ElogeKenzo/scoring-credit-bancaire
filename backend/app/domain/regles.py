"""Règles de validité issues des contraintes OCL du métamodèle (sans entrée-sortie)."""

from dataclasses import dataclass
from datetime import date

AGE_MIN = 18
AGE_MAX = 75
DUREE_MAX_MOIS = 360
# Borne des entiers du métamodèle (EInt) et du type INTEGER de PostgreSQL.
ENTIER_MAX = 2_147_483_647


@dataclass(frozen=True, slots=True)
class Violation:
    regle: str
    champ: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"regle": self.regle, "champ": self.champ, "message": self.message}


class ReglesNonRespecteesError(Exception):
    def __init__(self, violations: list[Violation]) -> None:
        super().__init__("; ".join(v.message for v in violations))
        self.violations = violations


def compute_age(date_naissance: date, today: date) -> int:
    before_birthday = (today.month, today.day) < (date_naissance.month, date_naissance.day)
    return today.year - date_naissance.year - int(before_birthday)


def client_violations(
    *, revenu: int, charges: int, incidents: int, date_naissance: date, today: date
) -> list[Violation]:
    checks = (
        (
            revenu > 0,
            "revenuPositif",
            "revenu_mensuel",
            "Le revenu mensuel doit être strictement positif.",
        ),
        (
            0 <= charges < revenu,
            "chargesCoherentes",
            "charges_mensuelles",
            "Les charges mensuelles doivent être positives ou nulles "
            "et inférieures au revenu mensuel.",
        ),
        (
            AGE_MIN <= compute_age(date_naissance, today) <= AGE_MAX,
            "ageValide",
            "date_naissance",
            f"Le client doit avoir entre {AGE_MIN} et {AGE_MAX} ans.",
        ),
        (
            incidents >= 0,
            "incidentsPositifs",
            "incidents_paiement",
            "Le nombre d'incidents de paiement doit être positif ou nul.",
        ),
    )
    return [Violation(rule, field, message) for ok, rule, field, message in checks if not ok]


def demande_violations(*, montant: int, duree_mois: int, taux_annuel: float) -> list[Violation]:
    checks = (
        (montant > 0, "montant", "Le montant doit être strictement positif."),
        (
            1 <= duree_mois <= DUREE_MAX_MOIS,
            "duree_mois",
            f"La durée doit être comprise entre 1 et {DUREE_MAX_MOIS} mois.",
        ),
        (taux_annuel >= 0, "taux_annuel", "Le taux annuel doit être positif ou nul."),
    )
    return [Violation("demandeValide", field, message) for ok, field, message in checks if not ok]


def check(violations: list[Violation]) -> None:
    if violations:
        raise ReglesNonRespecteesError(violations)
