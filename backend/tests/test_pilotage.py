"""F-14 à F-17 : paramètres, journal d'audit, tableau de bord, export."""

import csv
import io
import json
from typing import Any

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Client, JournalAudit, ParametreScoring, Utilisateur
from tests.conftest import Api
from tests.helpers import V1, create, submit
from tests.reference import CLIENTS, DEMANDES

SEUILS = {
    "seuil_score_accept": 70,
    "seuil_score_etude": 40,
    "seuil_taux_effort": 40,
    "penalite_incident": 10,
}


def activate(api: Api, **changes: int) -> int:
    admin = api("ADMIN")
    created = admin.post(f"{V1}/parametres-scoring", json=SEUILS | changes)
    assert created.status_code == 201
    assert created.json()["actif"] is False
    identifier: int = created.json()["id"]
    activated = admin.post(f"{V1}/parametres-scoring/{identifier}/activer")
    assert activated.json()["actif"] is True
    return identifier


def test_cr07_history_keeps_each_rules_version(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    identifier = submit(conseiller, clients, "D002")
    activate(api, seuil_score_accept=90)
    body = {"decision": "RETOURNEE", "motif": "Réévaluer avec les nouvelles règles"}
    api("ANALYSTE").post(f"{V1}/demandes/{identifier}/decision", json=body)
    conseiller.post(f"{V1}/demandes/{identifier}/soumettre")
    history = api("AUDITEUR").get(f"{V1}/demandes/{identifier}/evaluations").json()
    assert [e["version_regles"] for e in history] == [1, 2]
    assert history[0]["motifs"][0] == "Score 82 ≥ 60"
    assert history[1]["motifs"][0] == "Score 82 < 90"
    assert history[0]["entrees"]["revenu_mensuel"] == 650_000


def test_cr12_new_version_applies_to_new_evaluations_only(
    api: Api, clients: dict[str, int], db: Session
) -> None:
    conseiller = api("CONSEILLER")
    before = submit(conseiller, clients, "D001")
    old = conseiller.get(f"{V1}/demandes/{before}/evaluations").json()
    activate(api, seuil_score_accept=85)
    after = create(conseiller, clients, "D008")
    result = conseiller.post(f"{V1}/demandes/{after}/soumettre").json()
    assert (result["version_regles"], result["decision_auto"]) == (2, "A_ETUDIER")
    assert conseiller.get(f"{V1}/demandes/{before}/evaluations").json() == old
    active = db.scalar(select(func.count()).where(ParametreScoring.actif))
    assert active == 1


def test_threshold_of_70_from_the_acceptance_case(api: Api, clients: dict[str, int]) -> None:
    activate(api)
    conseiller = api("CONSEILLER")
    conseiller.patch(f"{V1}/clients/{clients['C005']}", json={"incidents_paiement": 2})
    identifier = create(conseiller, clients, "D008")  # score 64 : accepté avec 60, pas avec 70
    result = conseiller.post(f"{V1}/demandes/{identifier}/soumettre").json()
    assert (result["score"], result["decision_auto"]) == (64, "A_ETUDIER")


@pytest.mark.parametrize(
    "changes",
    [{"seuil_score_accept": 40}, {"penalite_incident": -1}, {"seuil_score_accept": 101}],
)
def test_invalid_parameters(api: Api, changes: dict[str, int]) -> None:
    response = api("ADMIN").post(f"{V1}/parametres-scoring", json=SEUILS | changes)
    assert response.status_code == 422


def test_activate_unknown_version(api: Api) -> None:
    assert api("ADMIN").post(f"{V1}/parametres-scoring/999/activer").status_code == 404


def test_audit_filters(api: Api, clients: dict[str, int], users: dict[str, Utilisateur]) -> None:
    submit(api("CONSEILLER"), clients, "D001")
    auditeur = api("AUDITEUR")

    def found(query: str) -> list[str]:
        page = auditeur.get(f"{V1}/audit?{query}").json()
        return [entry["action"] for entry in page["elements"]]

    assert found("") == ["DEMANDE_SOUMISE", "DEMANDE_CREEE"]
    assert found("action=DEMANDE_CREEE") == ["DEMANDE_CREEE"]
    assert found("entite=client") == []
    assert len(found(f"acteur_id={users['CONSEILLER'].id}")) == 2
    assert found("acteur_id=999") == []
    assert len(found("du=2020-01-01")) == 2
    assert found("au=2020-01-01") == []
    assert auditeur.get(f"{V1}/audit?action=INCONNUE").status_code == 422


def test_audit_contains_no_personal_data(
    api: Api, clients: dict[str, int], db: Session, users: dict[str, Utilisateur]
) -> None:
    """Parcours complet, puis recherche de chaque donnée personnelle dans le journal."""
    conseiller = api("CONSEILLER")
    conseiller.patch(f"{V1}/clients/{clients['C001']}", json={"revenu_mensuel": 651_234})
    for ref in DEMANDES:
        submit(conseiller, clients, ref.reference)
    api("RESPONSABLE").get(f"{V1}/exports/demandes.csv")
    api("RESPONSABLE").post(f"{V1}/clients/{clients['C001']}/anonymiser")
    api("CONSEILLER").get(f"{V1}/audit")
    rows = db.scalars(select(JournalAudit)).all()
    assert len(rows) > 18
    journal = json.dumps([[r.action, r.entite, r.details] for r in rows], ensure_ascii=False)
    secrets = [c.nom for c in CLIENTS.values()] + [str(c.revenu) for c in CLIENTS.values()]
    secrets += ["651234", "@", "argon2", *[u.nom for u in users.values()]]
    assert [s for s in secrets if s in journal] == []


CONTROLE_DECISION = """
    SELECT e.decision_auto, COUNT(*), SUM(d.montant)
    FROM demande_credit d JOIN evaluation e ON e.demande_id = d.id
    WHERE NOT EXISTS (
        SELECT 1 FROM evaluation n WHERE n.demande_id = d.id AND n.id > e.id
    ) GROUP BY e.decision_auto
"""


def test_cr13_dashboard_matches_control_query(
    api: Api, clients: dict[str, int], db: Session
) -> None:
    for ref in DEMANDES:
        submit(api("CONSEILLER"), clients, ref.reference)
    # Délais connus : deux heures de traitement pour chaque dossier clos.
    if db.get_bind().dialect.name == "sqlite":
        shift = "strftime('%Y-%m-%d %H:%M:%f', cloturee_le, '-2 hours')"
    else:
        shift = "cloturee_le - INTERVAL '2 hours'"
    db.execute(
        text(f"UPDATE demande_credit SET soumise_le = {shift} WHERE cloturee_le IS NOT NULL")
    )
    db.commit()
    board = api("RESPONSABLE").get(f"{V1}/tableau-de-bord").json()
    control = {row[0]: (row[1], row[2]) for row in db.execute(text(CONTROLE_DECISION))}
    shown = {r["libelle"]: (r["nombre"], r["montant"]) for r in board["par_decision"]}
    assert shown == control
    assert {k: n for k, (n, _) in shown.items()} == {"ACCEPTEE": 2, "A_ETUDIER": 4, "REFUSEE": 2}
    assert board["total_demandes"] == 8
    assert board["montant_total"] == sum(d.montant for d in DEMANDES)
    assert board["delai_moyen_secondes"] == pytest.approx(7200, abs=0.1)


def test_empty_dashboard(api: Api) -> None:
    board = api("RESPONSABLE").get(f"{V1}/tableau-de-bord").json()
    assert (board["total_demandes"], board["delai_moyen_secondes"]) == (0, None)


def export(api: Api, query: str = "") -> list[dict[str, Any]]:
    response = api("RESPONSABLE").get(f"{V1}/exports/demandes.csv{query}")
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    return list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";"))


def test_cr13_csv_export(api: Api, clients: dict[str, int]) -> None:
    for ref in DEMANDES:
        submit(api("CONSEILLER"), clients, ref.reference)
    rows = export(api)
    assert [r["reference"] for r in rows] == [d.reference for d in DEMANDES]
    for row, ref in zip(rows, DEMANDES, strict=True):
        assert row["client_nom"] == CLIENTS[ref.client].nom
        assert int(row["montant"]) == ref.montant
        assert int(row["mensualite"]) == ref.mensualite
        assert (row["decision_auto"], row["statut"]) == (ref.decision, ref.statut)
    assert [r["reference"] for r in export(api, "?statut=REJETEE")] == ["D005", "D007"]


def test_csv_neutralizes_formulas(api: Api, clients: dict[str, int], db: Session) -> None:
    client = db.get(Client, clients["C001"])
    assert client
    client.nom = '=HYPERLINK("http://exemple")'
    db.commit()
    create(api("CONSEILLER"), clients, "D001")
    row = export(api)[0]
    assert row["client_nom"].startswith("'=")
    assert row["score"] == ""  # brouillon : pas encore d'évaluation
