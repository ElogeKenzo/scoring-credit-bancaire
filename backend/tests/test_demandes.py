"""F-06 à F-13 : saisie, soumission, évaluation, décision, contestation, simulation."""

import threading
from typing import Any

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.db.models import (
    Client,
    DemandeCredit,
    Evaluation,
    HistoriqueStatut,
    JournalAudit,
    ParametreScoring,
    Utilisateur,
)
from app.db.session import get_sessionmaker
from app.domain.scoring import ScoringInput, evaluate
from app.services import demandes as service
from tests.conftest import Api
from tests.helpers import V1, create, demande_body, rules, submit
from tests.reference import DEMANDES, DemandeRef

D001 = DEMANDES[0]


def statut(api: Api, identifier: int) -> str:
    value: str = api("ANALYSTE").get(f"{V1}/demandes/{identifier}").json()["statut"]
    return value


def decide(api: Api, identifier: int, decision: str, role: str = "ANALYSTE") -> Any:
    body = {"decision": decision, "motif": "Dossier complet et cohérent"}
    return api(role).post(f"{V1}/demandes/{identifier}/decision", json=body)


# --- Saisie (F-06) -----------------------------------------------------------------------


def test_create_draft(api: Api, clients: dict[str, int], users: dict[str, Utilisateur]) -> None:
    response = api("CONSEILLER").post(f"{V1}/demandes", json=demande_body(D001, clients))
    assert response.status_code == 201
    body = response.json()
    assert (body["statut"], body["version"]) == ("BROUILLON", 1)
    assert body["cree_par"] == users["CONSEILLER"].id
    assert body["client"]["nom"] == "Mballa Jean"


def test_cr04_invalid_duration_then_duplicate(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    long = conseiller.post(f"{V1}/demandes", json=demande_body(D001, clients, duree_mois=999))
    assert long.status_code == 422
    assert long.json()["details"][0]["champ"] == "duree_mois"
    create(conseiller, clients, "D001")
    duplicate = conseiller.post(f"{V1}/demandes", json=demande_body(D001, clients))
    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "changes", [{"montant": 0}, {"duree_mois": 0}, {"taux_annuel": -1}, {"type_credit": "VOYAGE"}]
)
def test_invalid_demande(api: Api, clients: dict[str, int], changes: dict[str, Any]) -> None:
    body = demande_body(D001, clients, **changes)
    assert api("CONSEILLER").post(f"{V1}/demandes", json=body).status_code == 422


def test_client_of_another_agency(api: Api, clients: dict[str, int]) -> None:
    foreign = api("AUTRE").post(f"{V1}/demandes", json=demande_body(D001, clients))
    unknown = api("CONSEILLER").post(
        f"{V1}/demandes", json=demande_body(D001, clients, client_id=999)
    )
    for response in (foreign, unknown):
        assert response.status_code == 422
        assert rules(response) == ["clientMemeAgence"]


def test_update_draft(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    identifier = create(conseiller, clients, "D001")
    url = f"{V1}/demandes/{identifier}"
    updated = conseiller.patch(
        url, json={"version": 1, "montant": 500_000, "client_id": clients["C002"]}
    )
    assert updated.status_code == 200
    assert (updated.json()["montant"], updated.json()["version"]) == (500_000, 2)
    assert updated.json()["client"]["identifiant"] == "C002"
    assert conseiller.patch(url, json={"version": 1, "montant": 6}).status_code == 409
    assert conseiller.patch(url, json={"version": 2, "duree_mois": 361}).status_code == 422
    conseiller.post(f"{url}/soumettre")
    late = conseiller.get(url).json()["version"]
    assert conseiller.patch(url, json={"version": late, "montant": 6}).status_code == 409


def test_list_filters(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    for reference in ("D001", "D002", "D005"):
        submit(conseiller, clients, reference)
    create(conseiller, clients, "D006")

    def found(query: str) -> list[str]:
        page = conseiller.get(f"{V1}/demandes?{query}").json()
        return [d["reference"] for d in page["elements"]]

    assert found("") == ["D006", "D005", "D002", "D001"]
    assert found("statut=REJETEE") == ["D005"]
    assert found("type_credit=AUTO") == ["D006", "D002"]
    assert found("type_credit=AUTO&statut=BROUILLON") == ["D006"]
    assert found("du=2020-01-01&au=2199-12-31") == found("")
    assert found("au=2020-01-01") == []
    assert conseiller.get(f"{V1}/demandes?du=hier").status_code == 422


# --- Évaluation (F-07, F-08, F-09, F-13) -------------------------------------------------


@pytest.mark.parametrize("ref", DEMANDES, ids=lambda d: d.reference)
def test_cr05_reference_demandes(api: Api, clients: dict[str, int], ref: DemandeRef) -> None:
    conseiller = api("CONSEILLER")
    identifier = create(conseiller, clients, ref.reference)
    response = conseiller.post(f"{V1}/demandes/{identifier}/soumettre")
    body = response.json()
    assert body["mensualite"] == ref.mensualite
    assert body["taux_effort_pct"] == ref.taux_effort
    assert body["decision_auto"] == ref.decision
    assert body["statut"] == statut(api, identifier) == ref.statut
    assert body["motifs"]


def test_exact_answer_of_section_3_6(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    identifier = create(conseiller, clients, "D001")
    assert conseiller.post(f"{V1}/demandes/{identifier}/soumettre").json() == {
        "version_regles": 1,
        "ratio_endettement_pct": 18,
        "score": 82,
        "mensualite": 91829,
        "taux_effort_pct": 33,
        "decision_auto": "ACCEPTEE",
        "statut": "APPROUVEE",
        "motifs": ["Score 82 ≥ 60", "Taux d'effort 33 % ≤ 40 %"],
    }


def test_submission_writes_history_and_audit(
    api: Api, clients: dict[str, int], db: Session
) -> None:
    identifier = submit(api("CONSEILLER"), clients, "D002")
    steps = db.execute(
        select(HistoriqueStatut.ancien_statut, HistoriqueStatut.nouveau_statut).order_by(
            HistoriqueStatut.id
        )
    ).all()
    assert [tuple(s) for s in steps] == [
        (None, "BROUILLON"),
        ("BROUILLON", "SOUMISE"),
        ("SOUMISE", "EVALUEE"),
        ("EVALUEE", "EN_ETUDE"),
    ]
    entry = db.scalars(select(JournalAudit).where(JournalAudit.action == "DEMANDE_SOUMISE")).one()
    assert entry.entite_id == identifier
    assert entry.details == {"decision": "A_ETUDIER", "version_regles": 1}
    assert entry.correlation_id


def test_cr06_second_submission(api: Api, clients: dict[str, int], db: Session) -> None:
    conseiller = api("CONSEILLER")
    identifier = submit(conseiller, clients, "D001")
    again = conseiller.post(f"{V1}/demandes/{identifier}/soumettre")
    assert again.status_code == 409
    assert db.scalar(select(func.count()).select_from(Evaluation)) == 1


def test_concurrent_submissions_evaluate_once(
    api: Api, clients: dict[str, int], db: Session
) -> None:
    conseiller = api("CONSEILLER")
    identifier = create(conseiller, clients, "D001")
    barrier, codes = threading.Barrier(4), []

    def run() -> None:
        client = api("CONSEILLER")
        barrier.wait()
        codes.append(client.post(f"{V1}/demandes/{identifier}/soumettre").status_code)

    threads = [threading.Thread(target=run) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(codes) == [200, 409, 409, 409]
    assert db.scalar(select(func.count()).select_from(Evaluation)) == 1


def test_optimistic_locking(api: Api, clients: dict[str, int], db: Session) -> None:
    identifier = create(api("CONSEILLER"), clients, "D001")
    with get_sessionmaker()() as first, get_sessionmaker()() as second:
        one, two = first.get(DemandeCredit, identifier), second.get(DemandeCredit, identifier)
        assert one
        assert two
        one.montant = 1
        first.commit()
        two.montant = 2
        with pytest.raises(StaleDataError):
            second.commit()


def test_failed_submission_writes_nothing(
    api: Api, clients: dict[str, int], db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    identifier = create(api("CONSEILLER"), clients, "D001")

    def explode(*_args: object, **_kw: object) -> None:
        raise RuntimeError("panne pendant l'écriture de l'audit")

    monkeypatch.setattr(service, "record", explode)
    response = api("CONSEILLER").post(f"{V1}/demandes/{identifier}/soumettre")
    assert response.status_code == 500
    assert response.json() == {
        "code": "ERREUR_INTERNE",
        "message": "Une erreur interne est survenue.",
        "details": [],
    }
    assert statut(api, identifier) == "BROUILLON"
    assert db.scalar(select(func.count()).select_from(Evaluation)) == 0


def test_result_too_small_to_store(api: Api, clients: dict[str, int]) -> None:
    conseiller = api("CONSEILLER")
    for changes in (
        {"montant": 1, "duree_mois": 360, "taux_annuel": 0},
        {"montant": 2_000_000_000, "taux_annuel": 1e300},
        {"montant": 2_000_000_001, "taux_annuel": 1e308},
    ):
        body = demande_body(D001, clients, reference=f"X{changes['montant']}", **changes)
        identifier = conseiller.post(f"{V1}/demandes", json=body).json()["id"]
        response = conseiller.post(f"{V1}/demandes/{identifier}/soumettre")
        assert response.status_code == 422
        assert rules(response) == ["resultatHorsBornes"]


def test_nf11_decision_can_be_replayed(api: Api, clients: dict[str, int], db: Session) -> None:
    """Même après modification du client : seules les entrées figées comptent."""
    submit(api("CONSEILLER"), clients, "D003")
    api("CONSEILLER").patch(f"{V1}/clients/{clients['C002']}", json={"revenu_mensuel": 9_000_000})
    saved = db.scalars(select(Evaluation)).one()
    parametre = db.get(ParametreScoring, saved.parametre_id)
    assert parametre
    replay = evaluate(ScoringInput(**saved.entrees), service.to_parameters(parametre))
    assert (replay.score, replay.mensualite, replay.taux_effort_pct, replay.decision_auto) == (
        saved.score,
        saved.mensualite,
        saved.taux_effort_pct,
        saved.decision_auto,
    )
    assert list(replay.motifs) == saved.motifs


# --- Décision manuelle (F-10) ------------------------------------------------------------


def test_cr08_decision_and_separation_of_duties(
    api: Api, clients: dict[str, int], db: Session, users: dict[str, Utilisateur]
) -> None:
    conseiller = api("CONSEILLER")
    d002, d003 = submit(conseiller, clients, "D002"), submit(conseiller, clients, "D003")
    approved = decide(api, d002, "APPROUVEE")
    assert approved.status_code == 200
    assert approved.json()["statut"] == "APPROUVEE"
    # Le créateur est devenu analyste : il ne peut pas décider de son propre dossier.
    users["CONSEILLER"].role = "ANALYSTE"
    db.commit()
    refused = decide(api, d003, "APPROUVEE", role="CONSEILLER")
    assert refused.status_code == 403
    assert statut(api, d003) == "EN_ETUDE"
    entry = db.scalars(select(JournalAudit).where(JournalAudit.action == "ACCES_REFUSE")).one()
    assert entry.details == {"motif": "separation_des_taches"}
    detail = api("ANALYSTE").get(f"{V1}/demandes/{d002}").json()
    assert detail["decisions"][0]["motif"] == "Dossier complet et cohérent"


@pytest.mark.parametrize("motif", ["", "abcd", "  ab  "])
def test_reason_is_mandatory(api: Api, clients: dict[str, int], motif: str) -> None:
    identifier = submit(api("CONSEILLER"), clients, "D002")
    response = api("ANALYSTE").post(
        f"{V1}/demandes/{identifier}/decision", json={"decision": "REJETEE", "motif": motif}
    )
    assert response.status_code == 422


def test_returned_demande_is_corrected_and_submitted_again(
    api: Api, clients: dict[str, int]
) -> None:
    conseiller = api("CONSEILLER")
    identifier = submit(conseiller, clients, "D002")
    assert decide(api, identifier, "RETOURNEE", role="RESPONSABLE").json()["statut"] == "BROUILLON"
    url = f"{V1}/demandes/{identifier}"
    version = conseiller.get(url).json()["version"]
    conseiller.patch(url, json={"version": version, "montant": 2_000_000})
    assert conseiller.post(f"{url}/soumettre").json()["statut"] == "APPROUVEE"
    assert len(conseiller.get(f"{url}/evaluations").json()) == 2


@pytest.mark.parametrize(
    "state", ["BROUILLON", "SOUMISE", "EVALUEE", "EN_ETUDE", "APPROUVEE", "REJETEE", "ANNULEE"]
)
def test_every_action_in_every_state(
    api: Api, clients: dict[str, int], db: Session, state: str
) -> None:
    """Une action n'est possible que dans l'état prévu ; partout ailleurs, 409."""
    allowed = {"soumettre": "BROUILLON", "decision": "EN_ETUDE", "contester": "REJETEE"}
    bodies = {
        "soumettre": ("CONSEILLER", None),
        "decision": ("ANALYSTE", {"decision": "REJETEE", "motif": "Motif valable"}),
        "contester": ("CONSEILLER", {"motif": "Motif valable"}),
    }
    identifier = create(api("CONSEILLER"), clients, "D001")
    for action, (role, body) in bodies.items():
        db.execute(text("UPDATE demande_credit SET statut = :s"), {"s": state})
        db.commit()
        response = api(role).post(f"{V1}/demandes/{identifier}/{action}", json=body)
        assert response.status_code == (200 if allowed[action] == state else 409), action


# --- Contestation (F-11) -----------------------------------------------------------------


def test_cr09_contest_once(api: Api, clients: dict[str, int], db: Session) -> None:
    conseiller = api("CONSEILLER")
    identifier = submit(conseiller, clients, "D005")
    url = f"{V1}/demandes/{identifier}"
    assert conseiller.get(url).json()["contestable"] is True
    body = {"motif": "Revenus complémentaires de M. Fotso"}
    assert conseiller.post(f"{url}/contester", json={"motif": "non"}).status_code == 422
    first = conseiller.post(f"{url}/contester", json=body)
    assert first.status_code == 200
    assert first.json()["statut"] == "EN_ETUDE"
    assert decide(api, identifier, "REJETEE").status_code == 200
    assert conseiller.get(url).json()["contestable"] is False
    assert conseiller.post(f"{url}/contester", json=body).status_code == 409
    # Le motif est un texte libre : il ne doit pas entrer dans le journal (Q-01).
    entry = db.scalars(select(JournalAudit).where(JournalAudit.action == "DEMANDE_CONTESTEE")).one()
    assert entry.details == {"longueur_motif": len(body["motif"])}


# --- Simulation (F-12) -------------------------------------------------------------------


def test_cr10_simulation_matches_submission_and_writes_nothing(
    api: Api, clients: dict[str, int], db: Session
) -> None:
    conseiller = api("CONSEILLER")
    tables = (DemandeCredit, Evaluation, HistoriqueStatut, JournalAudit, Client)

    def counts() -> list[int | None]:
        return [db.scalar(select(func.count()).select_from(table)) for table in tables]

    body = {
        "revenu_mensuel": 650_000,
        "charges_mensuelles": 120_000,
        "incidents_paiement": 0,
        "montant": 2_000_000,
        "duree_mois": 24,
        "taux_annuel": 9.5,
    }
    before = counts()
    simulated = conseiller.post(f"{V1}/simulations", json=body)
    assert simulated.status_code == 200
    assert counts() == before
    identifier = create(conseiller, clients, "D001")
    submitted = conseiller.post(f"{V1}/demandes/{identifier}/soumettre").json()
    submitted.pop("statut")
    assert simulated.json() == submitted
    wrong = conseiller.post(f"{V1}/simulations", json=body | {"revenu_mensuel": 0, "montant": 0})
    assert rules(wrong) == ["revenuPositif", "chargesCoherentes", "demandeValide"]
