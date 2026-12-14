"""Application FastAPI : assemblage, en-têtes, journalisation et format d'erreur unique."""

import re
import time
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException

from app.api.routers import auth, clients, demandes, pilotage, utilisateurs
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging, correlation_id, get_logger
from app.core.metrics import LATENCY, REQUESTS
from app.core.security import RateLimiter
from app.domain.etats import TransitionInterditeError
from app.domain.regles import ReglesNonRespecteesError

logger = get_logger("http")
_CORRELATION = re.compile(r"^[A-Za-z0-9-]{8,64}$")
_DOCS_PATHS = ("/docs", "/openapi.json")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Cache-Control": "no-store",
}

_HTTP_ERRORS = {
    400: ("REQUETE_INVALIDE", "Requête invalide."),
    404: ("INTROUVABLE", "Ressource introuvable."),
    405: ("METHODE_INTERDITE", "Méthode non autorisée."),
}

_MESSAGES = {
    "missing": "Champ obligatoire.",
    "extra_forbidden": "Champ inconnu.",
    "string_too_short": "Texte trop court ({min_length} caractères au minimum).",
    "string_too_long": "Texte trop long ({max_length} caractères au maximum).",
    "greater_than_equal": "La valeur doit être supérieure ou égale à {ge}.",
    "less_than_equal": "La valeur doit être inférieure ou égale à {le}.",
    "int_type": "Nombre entier attendu.",
    "int_parsing": "Nombre entier attendu.",
    "float_type": "Nombre attendu.",
    "enum": "Valeur non autorisée.",
    "literal_error": "Valeur non autorisée.",
    "json_invalid": "JSON invalide.",
}


def _error(
    status: int, code: str, message: str, details: list[dict[str, Any]] | None = None
) -> JSONResponse:
    return JSONResponse({"code": code, "message": message, "details": details or []}, status)


def _validation_detail(error: Any) -> dict[str, str]:
    kind = str(error["type"])
    if kind.startswith("date"):
        message = "Date invalide."
    else:
        message = _MESSAGES.get(kind, "Valeur invalide.").format(**error.get("ctx", {}))
    location = [str(part) for part in error["loc"] if part not in ("body", "query", "path")]
    return {"champ": ".".join(location), "message": message}


def _register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return _error(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(ReglesNonRespecteesError)
    def handle_rules(_request: Request, exc: ReglesNonRespecteesError) -> JSONResponse:
        details = [violation.as_dict() for violation in exc.violations]
        return _error(422, "REGLES_NON_RESPECTEES", str(exc), details)

    @app.exception_handler(TransitionInterditeError)
    def handle_transition(_request: Request, exc: TransitionInterditeError) -> JSONResponse:
        return _error(409, "TRANSITION_INTERDITE", str(exc))

    @app.exception_handler(StaleDataError)
    def handle_stale(_request: Request, _exc: StaleDataError) -> JSONResponse:
        return _error(409, "CONFLIT", "La demande a été modifiée entre-temps. Rechargez-la.")

    @app.exception_handler(RequestValidationError)
    def handle_validation(_request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [_validation_detail(error) for error in exc.errors()]
        return _error(422, "DONNEES_INVALIDES", "Certaines données sont invalides.", details)

    @app.exception_handler(HTTPException)
    def handle_http(_request: Request, exc: HTTPException) -> JSONResponse:
        code, message = _HTTP_ERRORS.get(exc.status_code, ("ERREUR", "Requête refusée."))
        response = _error(exc.status_code, code, message)
        response.headers.update(exc.headers or {})
        return response


def _register_middleware(app: FastAPI, settings: Settings) -> None:
    @app.middleware("http")
    async def observe(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        received = request.headers.get("X-Correlation-ID", "")
        request_id = received if _CORRELATION.match(received) else str(uuid.uuid4())
        token = correlation_id.set(request_id)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # Aucune trace technique ne sort de l'API : elle reste dans les journaux.
            logger.exception("erreur non gérée")
            response = _error(500, "ERREUR_INTERNE", "Une erreur interne est survenue.")
        duration = time.perf_counter() - start
        route = getattr(request.scope.get("route"), "path", "inconnue")
        REQUESTS.labels(request.method, route, response.status_code).inc()
        LATENCY.labels(request.method, route).observe(duration)
        # La chaîne de requête n'est pas journalisée : elle peut contenir un nom.
        champs = {
            "methode": request.method,
            "route": route,
            "statut": response.status_code,
            "duree_ms": round(duration * 1000, 1),
        }
        logger.info("requête", extra={"champs": champs})
        correlation_id.reset(token)
        response.headers["X-Correlation-ID"] = request_id
        for name, value in SECURITY_HEADERS.items():
            if name == "Content-Security-Policy" and request.url.path in _DOCS_PATHS:
                continue
            response.headers.setdefault(name, value)
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Correlation-ID"],
    )


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    docs = settings.environment in ("development", "test")
    app = FastAPI(
        title="API Scoring de crédit bancaire",
        version="1.0.0",
        description="Montants en XAF (entiers).",
        docs_url="/docs" if docs else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs else None,
    )
    app.state.login_limiter = RateLimiter(settings.login_rate_per_minute)
    _register_error_handlers(app)
    _register_middleware(app, settings)
    for module in (auth, utilisateurs, clients, demandes, pilotage):
        app.include_router(module.router, prefix="/api/v1")

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app
