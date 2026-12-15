"""Volume du CDC (3.14) : 5 agences, 60 comptes, 20 000 clients, 40 000 demandes fictives.

Usage : SCORING_DATABASE_URL=postgresql+psycopg://… python -m perf.donnees (base vide et migrée).
Les évaluations passent par le moteur de scoring réel.
"""

import random
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import insert, select, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.core.temps import today
from app.db.models import (
    Agence,
    Client,
    DemandeCredit,
    Evaluation,
    HistoriqueStatut,
    ParametreScoring,
    Utilisateur,
)
from app.db.session import build_engine
from app.domain.regles import compute_age
from app.domain.scoring import ScoringInput, evaluate
from app.services.demandes import to_parameters

PASSWORD = "Charge-Locale-2026!"  # compte fictif d'une base jetable
CLIENTS = 20_000
DEMANDES = 40_000
ROLES = ["CONSEILLER"] * 6 + ["ANALYSTE"] * 4 + ["RESPONSABLE"] * 2
STATUTS = {"ACCEPTEE": "APPROUVEE", "A_ETUDIER": "EN_ETUDE", "REFUSEE": "REJETEE"}


def main() -> None:
    rng = random.Random(2026)
    engine = build_engine(get_settings().database_url)
    now = datetime.now(UTC)
    with engine.begin() as db:
        db.execute(insert(Agence), [{"code": f"AG{i:03}", "nom": f"Agence {i}"} for i in range(5)])
        agences = list(db.scalars(select(Agence.id).order_by(Agence.id)))
        hashed = hash_password(PASSWORD)
        db.execute(
            insert(Utilisateur),
            [
                {
                    "agence_id": agence,
                    "email": f"{role.lower()}{i}.{n}@example.com",
                    "nom": f"Compte {i}-{n}",
                    "role": role,
                    "mot_de_passe_hash": hashed,
                }
                for i, agence in enumerate(agences)
                for n, role in enumerate(ROLES)
            ],
        )
        createurs = dict(
            db.execute(
                select(Utilisateur.agence_id, Utilisateur.id).where(
                    Utilisateur.role == "CONSEILLER"
                )
            ).all()
        )
        clients = []
        for n in range(CLIENTS):
            revenu = rng.randrange(80_000, 2_000_000, 1_000)
            clients.append(
                {
                    "agence_id": agences[n % 5],
                    "identifiant": f"P{n:05}",
                    "nom": f"Client Fictif {n:05}",
                    "date_naissance": date(1955 + n % 50, 1 + n % 12, 1 + n % 28),
                    "revenu_mensuel": revenu,
                    "charges_mensuelles": rng.randrange(0, revenu // 2),
                    "incidents_paiement": rng.choice([0, 0, 0, 1, 2]),
                }
            )
        clients = [c for c in clients if 18 <= compute_age(c["date_naissance"], today()) <= 75]
        db.execute(insert(Client), clients)
        parametre = db.execute(select(ParametreScoring)).one()
        rows = db.execute(
            select(
                Client.id,
                Client.agence_id,
                Client.revenu_mensuel,
                Client.charges_mensuelles,
                Client.incidents_paiement,
            )
        ).all()
        demandes, resultats = [], []
        for n in range(DEMANDES):
            client = rng.choice(rows)
            data = ScoringInput(
                revenu_mensuel=client.revenu_mensuel,
                charges_mensuelles=client.charges_mensuelles,
                incidents_paiement=client.incidents_paiement,
                montant=rng.randrange(200_000, 20_000_000, 10_000),
                duree_mois=rng.randrange(6, 240),
                taux_annuel=rng.choice([0.0, 6.5, 8.0, 9.5, 12.0]),
            )
            result = evaluate(data, to_parameters(parametre))
            created = now - timedelta(minutes=rng.randrange(60, 500_000))
            statut = STATUTS[result.decision_auto]
            demandes.append(
                {
                    "agence_id": client.agence_id,
                    "client_id": client.id,
                    "cree_par": createurs[client.agence_id],
                    "reference": f"P{n:06}",
                    "type_credit": rng.choice(["CONSOMMATION", "IMMOBILIER", "AUTO"]),
                    "montant": data.montant,
                    "duree_mois": data.duree_mois,
                    "taux_annuel": data.taux_annuel,
                    "statut": statut,
                    "cree_le": created,
                    "soumise_le": created + timedelta(minutes=5),
                    "cloturee_le": None if statut == "EN_ETUDE" else created + timedelta(minutes=5),
                }
            )
            resultats.append((data, result))
        db.execute(insert(DemandeCredit), demandes)
        ids = list(db.scalars(select(DemandeCredit.id).order_by(DemandeCredit.reference)))
        db.execute(
            insert(Evaluation),
            [
                {
                    "demande_id": identifier,
                    "parametre_id": parametre.id,
                    "ratio_endettement_pct": result.ratio_endettement_pct,
                    "score": result.score,
                    "mensualite": result.mensualite,
                    "taux_effort_pct": result.taux_effort_pct,
                    "decision_auto": result.decision_auto,
                    "entrees": {"montant": data.montant, "duree_mois": data.duree_mois},
                    "motifs": list(result.motifs),
                }
                for identifier, (data, result) in zip(ids, resultats, strict=True)
            ],
        )
        db.execute(
            insert(HistoriqueStatut),
            [{"demande_id": i, "ancien_statut": None, "nouveau_statut": "BROUILLON"} for i in ids],
        )
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as db:
        db.execute(text("ANALYZE"))
    print(f"{len(clients)} clients, {len(demandes)} demandes.")


if __name__ == "__main__":
    main()
