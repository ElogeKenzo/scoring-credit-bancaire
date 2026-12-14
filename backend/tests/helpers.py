from typing import Any

from fastapi.testclient import TestClient

from tests.reference import DEMANDES, DemandeRef

V1 = "/api/v1"


def demande_body(ref: DemandeRef, clients: dict[str, int], **changes: Any) -> dict[str, Any]:
    return {
        "client_id": clients[ref.client],
        "reference": ref.reference,
        "type_credit": ref.type_credit,
        "montant": ref.montant,
        "duree_mois": ref.duree,
        "taux_annuel": ref.taux,
    } | changes


def create(conseiller: TestClient, clients: dict[str, int], reference: str, **changes: Any) -> int:
    ref = next(d for d in DEMANDES if d.reference == reference)
    response = conseiller.post(f"{V1}/demandes", json=demande_body(ref, clients, **changes))
    assert response.status_code == 201, response.text
    identifier: int = response.json()["id"]
    return identifier


def submit(conseiller: TestClient, clients: dict[str, int], reference: str) -> int:
    identifier = create(conseiller, clients, reference)
    response = conseiller.post(f"{V1}/demandes/{identifier}/soumettre")
    assert response.status_code == 200, response.text
    return identifier


def rules(response: Any) -> list[str]:
    return [detail["regle"] for detail in response.json()["details"]]
