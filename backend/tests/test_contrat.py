"""Schemathesis : aucune réponse hors contrat, aucun code 500, pour chaque rôle utile."""

import os

import pytest
import schemathesis
import schemathesis.specs.openapi.checks  # enregistre les contrôles OpenAPI
from fastapi import FastAPI
from hypothesis import HealthCheck, Phase, given, settings
from schemathesis.checks import CHECKS

from app.core.security import RateLimiter
from tests.conftest import Api
from tests.helpers import create, submit

EXAMPLES = int(os.environ.get("SCHEMATHESIS_EXAMPLES", "15"))
# Contrôles sans objet ici : l'authentification passe par des cookies posés par le test, et les
# règles métier (409, 422) refusent légitimement des données conformes au schéma.
EXCLUDED = {"ignored_auth", "positive_data_acceptance", "missing_required_header"}


@pytest.mark.parametrize("role", ["CONSEILLER", "ANALYSTE", "RESPONSABLE", "ADMIN", "AUDITEUR"])
def test_contract(app: FastAPI, api: Api, clients: dict[str, int], role: str) -> None:
    app.state.login_limiter = RateLimiter(10**6)
    conseiller = api("CONSEILLER")
    create(conseiller, clients, "D001")
    for reference in ("D002", "D005"):
        submit(conseiller, clients, reference)
    client = api(role)
    headers = {
        "Cookie": f"access_token={client.cookies['access_token']}",
        "X-CSRF-Token": client.headers["X-CSRF-Token"],
    }
    schema = schemathesis.openapi.from_asgi("/openapi.json", app)
    checks = [check for check in CHECKS.get_all() if check.__name__ not in EXCLUDED]
    # Les contrôles OpenAPI ne sont enregistrés qu'à leur import : sans eux, rien n'est vérifié.
    assert {"status_code_conformance", "response_schema_conformance"} <= {
        check.__name__ for check in checks
    }

    for result in schema.get_all_operations():
        operation = result.ok()
        # La connexion elle-même n'utilise pas la session du test.
        if operation.path.endswith("/logout"):
            continue

        run = settings(
            max_examples=EXAMPLES,
            deadline=None,
            database=None,
            phases=[Phase.explicit, Phase.generate],
            suppress_health_check=list(HealthCheck),
        )

        @run
        @given(operation.as_strategy())
        def check(case: schemathesis.Case) -> None:
            case.call_and_validate(headers=headers, checks=checks)

        check()
