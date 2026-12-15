"""Dépendances communes : session, utilisateur courant, rôles, CSRF, pagination."""

import hmac
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Cookie, Depends, Header, Query, Request
from sqlalchemy.orm import Session

from app.api.schemas import Erreur
from app.core.config import Settings, get_settings
from app.core.errors import AccesRefuseError
from app.core.security import TokenClaims, decode_token
from app.db.models import Role, Utilisateur
from app.db.session import get_session
from app.domain.regles import ENTIER_MAX
from app.services.acces import refuse
from app.services.auth import load_user

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
CsrfHeader = Annotated[str | None, Header(alias="X-CSRF-Token")]
PageNumber = Annotated[int, Query(ge=1, le=ENTIER_MAX)]
PageSize = Annotated[int, Query(ge=1, le=100)]

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def check_csrf(claims: TokenClaims, header: str | None) -> None:
    """Le jeton attendu est signé dans le JWT : un cookie forgé ne suffit pas."""
    if header is None or not hmac.compare_digest(header.encode(), claims.csrf.encode()):
        raise AccesRefuseError("Jeton CSRF absent ou invalide.")


def get_claims(
    settings: SettingsDep, access_token: Annotated[str | None, Cookie()] = None
) -> TokenClaims | None:
    return decode_token(access_token, "access", settings)


def get_current_user(
    request: Request,
    session: SessionDep,
    claims: Annotated[TokenClaims | None, Depends(get_claims)],
    csrf: CsrfHeader = None,
) -> Utilisateur:
    user = load_user(session, claims)
    if claims and request.method not in SAFE_METHODS:
        check_csrf(claims, csrf)
    return user


CurrentUser = Annotated[Utilisateur, Depends(get_current_user)]


def require(*roles: Role) -> Callable[..., Utilisateur]:
    """Refuse (403) et journalise tout rôle absent de la liste."""

    def dependency(request: Request, user: CurrentUser, session: SessionDep) -> Utilisateur:
        if user.role not in roles:
            route = request.scope["route"].path
            refuse(
                session,
                user,
                "role",
                "Votre rôle ne permet pas cette action.",
                endpoint=f"{request.method} {route}",
            )
        return user

    return dependency


def errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    """Réponses d'erreur documentées dans OpenAPI."""
    labels = {
        401: "Non authentifié",
        403: "Accès refusé",
        404: "Introuvable",
        409: "Conflit",
        422: "Données invalides",
        423: "Compte verrouillé",
        429: "Trop de requêtes",
        503: "Service indisponible",
    }
    return {code: {"model": Erreur, "description": labels[code]} for code in codes}
