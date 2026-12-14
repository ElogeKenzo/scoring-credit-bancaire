"""Jeu de référence de l'Annexe E. Ne jamais l'adapter au code : c'est l'étalon."""

from typing import NamedTuple


class ClientRef(NamedTuple):
    identifiant: str
    nom: str
    age: int
    revenu: int
    charges: int
    incidents: int
    ratio: int
    score: int


class DemandeRef(NamedTuple):
    reference: str
    client: str
    type_credit: str
    montant: int
    duree: int
    taux: float
    mensualite: int
    taux_effort: int
    decision: str
    statut: str


CLIENTS = {
    c.identifiant: c
    for c in (
        ClientRef("C001", "Mballa Jean", 35, 650_000, 120_000, 0, 18, 82),
        ClientRef("C002", "Nguemo Aline", 28, 420_000, 150_000, 1, 36, 54),
        ClientRef("C003", "Tchoua Paul", 45, 1_200_000, 300_000, 0, 25, 75),
        ClientRef("C004", "Fotso Marie", 52, 300_000, 180_000, 3, 60, 10),
        ClientRef("C005", "Kamga Eric", 23, 250_000, 40_000, 0, 16, 84),
        ClientRef("C006", "Essomba Claire", 41, 900_000, 500_000, 2, 56, 24),
    )
}

# fmt: off
DEMANDES = (
    DemandeRef("D001", "C001", "CONSOMMATION", 2_000_000, 24, 9.5, 91_829, 33, "ACCEPTEE", "APPROUVEE"),  # noqa: E501
    DemandeRef("D002", "C001", "AUTO", 8_000_000, 60, 8.0, 162_211, 43, "A_ETUDIER", "EN_ETUDE"),
    DemandeRef("D003", "C002", "CONSOMMATION", 1_500_000, 18, 10.0, 90_086, 57, "A_ETUDIER", "EN_ETUDE"),  # noqa: E501
    DemandeRef("D004", "C003", "IMMOBILIER", 45_000_000, 240, 6.5, 335_508, 53, "A_ETUDIER", "EN_ETUDE"),  # noqa: E501
    DemandeRef("D005", "C004", "CONSOMMATION", 1_000_000, 12, 12.0, 88_849, 90, "REFUSEE", "REJETEE"),  # noqa: E501
    DemandeRef("D006", "C005", "AUTO", 3_500_000, 36, 7.5, 108_872, 60, "A_ETUDIER", "EN_ETUDE"),
    DemandeRef("D007", "C006", "IMMOBILIER", 30_000_000, 180, 7.0, 269_648, 86, "REFUSEE", "REJETEE"),  # noqa: E501
    DemandeRef("D008", "C005", "CONSOMMATION", 500_000, 10, 0.0, 50_000, 36, "ACCEPTEE", "APPROUVEE"),  # noqa: E501
)
# fmt: on
