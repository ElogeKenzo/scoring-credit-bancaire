"""Connexion, renouvellement et révocation des jetons, gestion des comptes."""

import secrets
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import (
    CompteVerrouilleError,
    ConflitError,
    DonneesInvalidesError,
    IntrouvableError,
    NonAuthentifieError,
)
from app.core.security import (
    TokenClaims,
    create_token,
    hash_password,
    password_fingerprint,
    verify_password,
)
from app.db import repositories as repo
from app.db.models import Role, Utilisateur, utcnow
from app.services.audit import Action, record

ROLES_SANS_AGENCE = frozenset({Role.ADMIN, Role.AUDITEUR})


@dataclass(frozen=True, slots=True)
class Tokens:
    access: str
    refresh: str
    csrf: str


def issue_tokens(user: Utilisateur, settings: Settings, sid: str | None = None) -> Tokens:
    sid = sid or secrets.token_urlsafe(16)
    csrf = secrets.token_urlsafe(32)

    def make(token_type: str) -> str:
        return create_token(
            "access" if token_type == "access" else "refresh",  # noqa: S105
            user_id=user.id,
            sid=sid,
            csrf=csrf,
            password_hash=user.mot_de_passe_hash,
            settings=settings,
        )

    return Tokens(access=make("access"), refresh=make("refresh"), csrf=csrf)


def login(
    session: Session, *, email: str, password: str, ip_hash: str, settings: Settings
) -> Utilisateur:
    """Séquence de la figure 3 : verrou, vérification, compteur, audit."""
    user = repo.get_utilisateur_by_email(session, email)
    now = utcnow()
    if user and user.verrouille_jusqua:
        if user.verrouille_jusqua > now:
            record(session, Action.LOGIN_KO, "utilisateur", user.id, ip=ip_hash, motif="verrouille")
            session.commit()
            raise CompteVerrouilleError("Compte verrouillé. Réessayez dans quelques minutes.")
        user.verrouille_jusqua = None
        user.tentatives_echec = 0
        session.flush()

    password_ok = verify_password(user.mot_de_passe_hash if user else None, password)
    if user is None or not password_ok or not user.actif:
        record(session, Action.LOGIN_KO, "utilisateur", user.id if user else None, ip=ip_hash)
        failures = repo.increment_login_failures(session, user) if user else 0
        if user and failures >= settings.max_login_failures:
            user.verrouille_jusqua = now + timedelta(minutes=settings.lock_minutes)
            record(session, Action.COMPTE_VERROUILLE, "utilisateur", user.id, ip=ip_hash)
        session.commit()
        raise NonAuthentifieError("E-mail ou mot de passe incorrect.")

    user.tentatives_echec = 0
    record(session, Action.LOGIN_OK, "utilisateur", user.id, acteur_id=user.id, ip=ip_hash)
    session.commit()
    return user


def load_user(session: Session, claims: TokenClaims | None) -> Utilisateur:
    user = repo.get_utilisateur(session, claims.user_id) if claims else None
    if (
        claims is None
        or user is None
        or not user.actif
        or password_fingerprint(user.mot_de_passe_hash) != claims.pwd
    ):
        raise NonAuthentifieError("Session absente ou expirée.")
    return user


def rotate(session: Session, claims: TokenClaims, settings: Settings) -> tuple[Utilisateur, Tokens]:
    """Un jeton de renouvellement ne sert qu'une fois et meurt avec la déconnexion (D-07)."""
    user = load_user(session, claims)
    since = utcnow() - timedelta(days=settings.refresh_token_days)
    used = repo.audit_detail_exists(
        session, action=Action.JETON_RENOUVELE, key="jti", value=claims.jti, since=since
    )
    revoked = repo.audit_detail_exists(
        session, action=Action.JETON_REVOQUE, key="sid", value=claims.sid, since=since
    )
    if used or revoked:
        raise NonAuthentifieError("Session absente ou expirée.")
    record(
        session, Action.JETON_RENOUVELE, "utilisateur", user.id, acteur_id=user.id, jti=claims.jti
    )
    session.commit()
    return user, issue_tokens(user, settings, claims.sid)


def logout(session: Session, user: Utilisateur, sid: str) -> None:
    record(session, Action.JETON_REVOQUE, "utilisateur", user.id, acteur_id=user.id, sid=sid)
    session.commit()


def _resolve_agence(session: Session, role: Role, code: str | None) -> int | None:
    if code is None:
        if role in ROLES_SANS_AGENCE:
            return None
        raise DonneesInvalidesError(
            "Agence obligatoire pour ce rôle.",
            [{"champ": "agence_code", "message": "Agence obligatoire pour ce rôle."}],
        )
    agence = repo.get_agence_by_code(session, code)
    if agence is None:
        raise DonneesInvalidesError(
            "Agence inconnue.", [{"champ": "agence_code", "message": "Agence inconnue."}]
        )
    return agence.id


def create_utilisateur(
    session: Session,
    *,
    email: str,
    nom: str,
    role: Role,
    agence_code: str | None,
    password: str,
    acteur_id: int | None,
) -> Utilisateur:
    if repo.get_utilisateur_by_email(session, email):
        raise ConflitError("Un compte existe déjà avec cet e-mail.")
    user = Utilisateur(
        email=email.strip().lower(),
        nom=nom,
        role=role,
        agence_id=_resolve_agence(session, role, agence_code),
        mot_de_passe_hash=hash_password(password),
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError as exc:
        session.rollback()
        raise ConflitError("Un compte existe déjà avec cet e-mail.") from exc
    record(session, Action.UTILISATEUR_CREE, "utilisateur", user.id, acteur_id=acteur_id, role=role)
    session.commit()
    session.refresh(user)
    return user


def update_utilisateur(
    session: Session,
    user_id: int,
    *,
    actif: bool | None,
    password: str | None,
    acteur: Utilisateur,
) -> Utilisateur:
    """Désactivation, réactivation ou réinitialisation du mot de passe (F-03)."""
    user = repo.get_utilisateur(session, user_id)
    if user is None:
        raise IntrouvableError("Compte introuvable.")
    if actif is False and user.id == acteur.id:
        raise ConflitError("Vous ne pouvez pas désactiver votre propre compte.")
    changes = []
    if actif is not None:
        user.actif = actif
        changes.append("actif")
    if password is not None:
        user.mot_de_passe_hash = hash_password(password)
        user.tentatives_echec = 0
        user.verrouille_jusqua = None
        changes.append("mot_de_passe")
    record(
        session,
        Action.UTILISATEUR_MODIFIE,
        "utilisateur",
        user.id,
        acteur_id=acteur.id,
        champs=changes,
        actif=user.actif,
    )
    session.commit()
    return user
