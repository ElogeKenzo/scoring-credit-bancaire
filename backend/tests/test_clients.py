"""F-04, F-05, F-22 : clients."""

import time
from datetime import date
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Client, JournalAudit
from tests.conftest import Api
from tests.helpers import V1, create, rules, submit

YEAR = date.today().year  # noqa: DTZ011
VALIDE: dict[str, Any] = {
    "identifiant": "C100",
    "nom": "Ngo Bell Élise",
    "date_naissance": f"{YEAR - 30}-01-01",
    "revenu_mensuel": 500_000,
    "charges_mensuelles": 100_000,
}


def test_create_client(api: Api) -> None:
    response = api("CONSEILLER").post(f"{V1}/clients", json=VALIDE)
    assert response.status_code == 201
    body = response.json()
    assert (body["age"], body["incidents_paiement"]) == (30, 0)


def test_cr03_one_message_per_rule(api: Api) -> None:
    conseiller = api("CONSEILLER")
    equal = conseiller.post(f"{V1}/clients", json=VALIDE | {"charges_mensuelles": 500_000})
    assert equal.status_code == 422
    assert rules(equal) == ["chargesCoherentes"]
    minor = conseiller.post(f"{V1}/clients", json=VALIDE | {"date_naissance": f"{YEAR - 17}-01-01"})
    assert minor.status_code == 422
    assert rules(minor) == ["ageValide"]
    everything = VALIDE | {
        "revenu_mensuel": 0,
        "charges_mensuelles": -1,
        "incidents_paiement": -1,
        "date_naissance": f"{YEAR - 80}-01-01",
    }
    response = conseiller.post(f"{V1}/clients", json=everything)
    assert rules(response) == [
        "revenuPositif",
        "chargesCoherentes",
        "ageValide",
        "incidentsPositifs",
    ]
    assert all(detail["message"] for detail in response.json()["details"])


def test_duplicate_identifier(api: Api, clients: dict[str, int]) -> None:
    body = VALIDE | {"identifiant": "C001"}
    assert api("CONSEILLER").post(f"{V1}/clients", json=body).status_code == 409
    # L'unicité est limitée à l'agence.
    assert api("AUTRE").post(f"{V1}/clients", json=body).status_code == 201


@pytest.mark.parametrize(
    "changes",
    [
        {"revenu_mensuel": "500000"},
        {"revenu_mensuel": 1.5},
        {"revenu_mensuel": 2**31},
        {"nom": "   "},
        {"nom": "a\u0000b"},
        {"nom": "x" * 121},
        {"date_naissance": "31/12/1990"},
        {"telephone": "690000000"},
    ],
)
def test_strict_input(api: Api, changes: dict[str, Any]) -> None:
    response = api("CONSEILLER").post(f"{V1}/clients", json=VALIDE | changes)
    assert response.status_code == 422
    assert response.json()["code"] == "DONNEES_INVALIDES"
    assert response.json()["details"][0]["champ"] == next(iter(changes))


def test_update_client(api: Api, clients: dict[str, int], db: Session) -> None:
    url = f"{V1}/clients/{clients['C001']}"
    conseiller = api("CONSEILLER")
    assert conseiller.patch(url, json={"revenu_mensuel": 700_000}).json()["revenu_mensuel"] == (
        700_000
    )
    # La règle porte sur la fiche complète, pas seulement sur le champ envoyé.
    assert rules(conseiller.patch(url, json={"revenu_mensuel": 120_000})) == ["chargesCoherentes"]
    assert conseiller.patch(f"{V1}/clients/999", json={"nom": "X"}).status_code == 404
    entry = db.scalars(select(JournalAudit).where(JournalAudit.action == "CLIENT_MODIFIE")).one()
    assert entry.details == {"champs": ["revenu_mensuel"]}


def test_search_and_pagination(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    conseiller.post(f"{V1}/clients", json=VALIDE)

    def found(**params: Any) -> list[str]:
        page = conseiller.get(f"{V1}/clients", params=params).json()
        return [c["identifiant"] for c in page["elements"]]

    assert found(q="mballa") == ["C001"]
    assert found(q="c00") == ["C006", "C004", "C005", "C001", "C002", "C003"]  # tri par nom
    assert found(q="élise") == found(q="ÉLISE") == ["C100"]
    assert found(q="%") == found(q="_") == []
    assert found(size=2, page=2) == ["C005", "C001"]
    assert conseiller.get(f"{V1}/clients").json()["size"] == 20
    assert conseiller.get(f"{V1}/clients?size=101").status_code == 422


def test_search_is_fast_on_the_planned_volume(api: Api, db: Session, clients: object) -> None:
    """20 000 clients (section 3.14), réponse en moins de 500 ms (F-05)."""
    agence_id = db.scalars(select(Client.agence_id)).first()
    db.bulk_insert_mappings(
        Client.__mapper__,
        [
            {
                "agence_id": agence_id,
                "identifiant": f"V{i:05}",
                "nom": f"Client fictif {i}",
                "date_naissance": date(1990, 1, 1),
                "revenu_mensuel": 100,
                "charges_mensuelles": 1,
            }
            for i in range(20_000)
        ],
    )
    db.commit()
    conseiller = api("CONSEILLER")
    start = time.perf_counter()
    response = conseiller.get(f"{V1}/clients?q=fictif 19999")
    assert time.perf_counter() - start < 0.5
    assert response.json()["total"] == 1


def test_anonymization(api: Api, clients: dict[str, int], db: Session) -> None:
    conseiller, responsable = api("CONSEILLER"), api("RESPONSABLE")
    demande = submit(conseiller, clients, "D001")
    before = conseiller.get(f"{V1}/demandes/{demande}/evaluations").json()
    url = f"{V1}/clients/{clients['C001']}/anonymiser"
    body = responsable.post(url).json()
    assert body["nom"] == "Client anonymisé"
    assert body["identifiant"] == f"ANONYME-{clients['C001']}"
    assert body["anonymise_le"]
    assert responsable.post(url).json() == body  # rejouable
    assert conseiller.get(f"{V1}/demandes/{demande}/evaluations").json() == before
    assert conseiller.get(f"{V1}/clients?q=Mballa").json()["total"] == 0
    # Plus aucune modification ni demande sur cette fiche.
    patch = conseiller.patch(f"{V1}/clients/{clients['C001']}", json={"nom": "Retour"})
    assert patch.status_code == 422
    response = conseiller.post(
        f"{V1}/demandes",
        json={
            "client_id": clients["C001"],
            "reference": "X",
            "type_credit": "AUTO",
            "montant": 1,
            "duree_mois": 1,
            "taux_annuel": 0,
        },
    )
    assert rules(response) == ["clientAnonymise"]


def test_anonymized_client_blocks_pending_draft(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    draft = create(conseiller, clients, "D001")
    api("ADMIN").post(f"{V1}/clients/{clients['C001']}/anonymiser")
    assert conseiller.post(f"{V1}/demandes/{draft}/soumettre").status_code == 422
