from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Request, Response

from app.api.deps import (
    CsrfHeader,
    CurrentUser,
    SessionDep,
    SettingsDep,
    check_csrf,
    errors,
    get_claims,
)
from app.api.schemas import Login, UtilisateurOut
from app.core.config import Settings
from app.core.errors import AppError, NonAuthentifieError, TropDeRequetesError
from app.core.metrics import LOGIN_FAILURES
from app.core.security import RateLimiter, TokenClaims, decode_token, hash_ip
from app.db.models import Role, Utilisateur
from app.services import auth as service

router = APIRouter(prefix="/auth", tags=["Authentification"])
REFRESH_PATH = "/api/v1/auth"


def to_out(user: Utilisateur) -> UtilisateurOut:
    return UtilisateurOut(
        id=user.id,
        email=user.email,
        nom=user.nom,
        role=Role(user.role),
        agence_code=user.agence.code if user.agence else None,
        agence_nom=user.agence.nom if user.agence else None,
        actif=user.actif,
        verrouille_jusqua=user.verrouille_jusqua,
    )


def _set_cookies(response: Response, tokens: service.Tokens, settings: Settings) -> None:
    access_age = settings.access_token_minutes * 60
    refresh_age = settings.refresh_token_days * 86400
    # Le cookie CSRF est lisible par le frontend, qui le renvoie dans X-CSRF-Token.
    for name, value, age, path, http_only in (
        ("access_token", tokens.access, access_age, "/", True),
        ("refresh_token", tokens.refresh, refresh_age, REFRESH_PATH, True),
        ("csrf_token", tokens.csrf, refresh_age, "/", False),
    ):
        response.set_cookie(
            name,
            value,
            max_age=age,
            path=path,
            httponly=http_only,
            secure=True,
            samesite="strict",
        )


@router.post("/login", summary="Connexion", responses=errors(401, 422, 423, 429))
def login(
    body: Login, request: Request, response: Response, session: SessionDep, settings: SettingsDep
) -> UtilisateurOut:
    ip = request.client.host if request.client else "inconnue"
    limiter: RateLimiter = request.app.state.login_limiter
    if not limiter.allow(ip):
        raise TropDeRequetesError("Trop de tentatives. Réessayez dans une minute.")
    try:
        user = service.login(
            session,
            email=body.email,
            password=body.mot_de_passe,
            ip_hash=hash_ip(ip, settings),
            settings=settings,
        )
    except AppError:
        LOGIN_FAILURES.inc()
        raise
    _set_cookies(response, service.issue_tokens(user, settings), settings)
    return to_out(user)


@router.post("/refresh", summary="Renouvellement du jeton", responses=errors(401, 403))
def refresh(
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    refresh_token: Annotated[str | None, Cookie()] = None,
    csrf: CsrfHeader = None,
) -> UtilisateurOut:
    claims = decode_token(refresh_token, "refresh", settings)
    if claims is None:
        raise NonAuthentifieError("Session absente ou expirée.")
    check_csrf(claims, csrf)
    user, tokens = service.rotate(session, claims, settings)
    _set_cookies(response, tokens, settings)
    return to_out(user)


@router.post("/logout", status_code=204, summary="Déconnexion", responses=errors(401, 403))
def logout(
    response: Response,
    user: CurrentUser,
    session: SessionDep,
    claims: Annotated[TokenClaims, Depends(get_claims)],
) -> None:
    service.logout(session, user, claims.sid)
    for name, path in (("access_token", "/"), ("refresh_token", REFRESH_PATH), ("csrf_token", "/")):
        response.delete_cookie(name, path=path, secure=True, samesite="strict")
