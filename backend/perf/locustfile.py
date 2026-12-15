"""Charge du CDC : 50 utilisateurs simultanés, p95 < 500 ms (API) et < 2 s (écrans).

locust -f perf/locustfile.py --headless -u 50 -r 5 -t 3m --host http://127.0.0.1:8020
"""

import itertools
import os
import random
import uuid
from typing import Any

from locust import HttpUser, between, events, task

from perf.donnees import PASSWORD

V1 = "/api/v1"
WEB = os.environ.get("WEB_URL", "http://localhost:3020")
_numbers = itertools.count()


class Agent(HttpUser):
    abstract = True
    wait_time = between(1, 3)
    role = ""
    per_agence = range(0)

    def on_start(self) -> None:
        n = next(_numbers)
        account = f"{self.role}{n % 5}.{self.per_agence[n // 5 % len(self.per_agence)]}"
        body = {"email": f"{account}@example.com", "mot_de_passe": PASSWORD}
        response = self.client.post(f"{V1}/auth/login", json=body)
        response.raise_for_status()
        # Cookies « Secure » : renvoyés à la main, la mesure se faisant ici sans TLS.
        self.client.headers.update(
            {
                "Cookie": "; ".join(f"{c.name}={c.value}" for c in response.cookies),
                "X-CSRF-Token": response.cookies["csrf_token"],
            }
        )

    def api(self, path: str, name: str) -> Any:
        return self.client.get(V1 + path, name=f"API GET {name}").json()

    def screen(self, path: str) -> None:
        self.client.get(WEB + path, name=f"ÉCRAN {path}")


class Conseiller(Agent):
    weight = 6
    role = "conseiller"
    per_agence = range(6)

    @task(4)
    def search(self) -> None:
        self.screen("/clients")
        self.api(f"/clients?q=Fictif {random.randrange(200):03}", "/clients?q=")

    @task(3)
    def portfolio(self) -> None:
        self.screen("/demandes")
        self.api(f"/demandes?page={random.randrange(1, 50)}", "/demandes")

    @task(3)
    def submit(self) -> None:
        client = random.choice(self.api("/clients", "/clients")["elements"])
        body = {
            "client_id": client["id"],
            "reference": f"L{uuid.uuid4().hex[:16]}",
            "type_credit": "AUTO",
            "montant": random.randrange(500_000, 9_000_000),
            "duree_mois": random.randrange(6, 120),
            "taux_annuel": 9.5,
        }
        name = "API POST /demandes"
        identifier = self.client.post(f"{V1}/demandes", json=body, name=name).json()["id"]
        path = f"{V1}/demandes/{identifier}/soumettre"
        self.client.post(path, name="API POST /demandes/{id}/soumettre")
        self.api(f"/demandes/{identifier}", "/demandes/{id}")

    @task(2)
    def simulate(self) -> None:
        body = {
            "revenu_mensuel": 650_000,
            "charges_mensuelles": 120_000,
            "incidents_paiement": 0,
            "montant": 2_000_000,
            "duree_mois": 360,
            "taux_annuel": 9.5,
        }
        self.client.post(f"{V1}/simulations", json=body, name="API POST /simulations")


class Analyste(Agent):
    weight = 3
    role = "analyste"
    per_agence = range(6, 10)

    @task
    def review(self) -> None:
        page = random.randrange(1, 40)
        dossiers = self.api(f"/demandes?statut=EN_ETUDE&page={page}", "/demandes?statut=")
        if not dossiers["elements"]:
            return
        identifier = random.choice(dossiers["elements"])["id"]
        self.api(f"/demandes/{identifier}", "/demandes/{id}")
        self.api(f"/demandes/{identifier}/evaluations", "/demandes/{id}/evaluations")
        body = {"decision": random.choice(["APPROUVEE", "REJETEE"]), "motif": "Dossier examiné"}
        path = f"{V1}/demandes/{identifier}/decision"
        with self.client.post(
            path, json=body, name="API POST /demandes/{id}/decision", catch_response=True
        ) as response:
            # 409 : un autre analyste a décidé entre-temps, ce que le CDC impose de refuser.
            if response.status_code == 409:
                response.success()


class Responsable(Agent):
    weight = 1
    role = "responsable"
    per_agence = range(10, 12)

    @task
    def dashboard(self) -> None:
        self.screen("/tableau-de-bord")
        self.api("/tableau-de-bord", "/tableau-de-bord")


@events.quitting.add_listener
def check(environment: Any, **_kwargs: Any) -> None:
    """Code de sortie 1 si un seuil du CDC est dépassé ou si une requête échoue."""
    failed = environment.stats.total.num_failures > 0
    for entry in environment.stats.entries.values():
        limit = 2_000 if entry.name.startswith("ÉCRAN") else 500
        p95 = entry.get_response_time_percentile(0.95) or 0
        if p95 > limit:
            failed = True
            print(f"SEUIL DÉPASSÉ : {entry.name} p95 = {p95} ms (maximum {limit} ms)")
    environment.process_exit_code = int(failed)
