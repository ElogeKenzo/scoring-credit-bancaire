"""Hachage Argon2id, jetons JWT, empreinte d'adresse IP, limitation de débit."""

import hashlib
import hmac
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings

ALGORITHM = "HS256"
TokenType = Literal["access", "refresh"]

# Argon2id, paramètres OWASP à un seul fil : les connexions simultanées ne saturent pas 2 vCPU.
_hasher = PasswordHasher(time_cost=1, memory_cost=47_104, parallelism=1)
# Vérifié quand l'e-mail est inconnu, pour que la durée de réponse ne le révèle pas.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        _hasher.verify(password_hash or _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return password_hash is not None


def password_fingerprint(password_hash: str) -> str:
    """Inclus dans les jetons : réinitialiser le mot de passe invalide les sessions ouvertes."""
    return hashlib.sha256(password_hash.encode()).hexdigest()[:16]


def hash_ip(ip: str, settings: Settings) -> str:
    key = settings.secret_key.get_secret_value().encode()
    return hmac.new(key, ip.encode(), hashlib.sha256).hexdigest()[:32]


@dataclass(frozen=True, slots=True)
class TokenClaims:
    user_id: int
    jti: str
    sid: str
    csrf: str
    pwd: str


def create_token(
    token_type: TokenType,
    *,
    user_id: int,
    sid: str,
    csrf: str,
    password_hash: str,
    settings: Settings,
) -> str:
    now = datetime.now(UTC)
    lifetime = (
        timedelta(minutes=settings.access_token_minutes)
        if token_type == "access"  # noqa: S105
        else timedelta(days=settings.refresh_token_days)
    )
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "jti": secrets.token_urlsafe(16),
        "sid": sid,
        "csrf": csrf,
        "pwd": password_fingerprint(password_hash),
        "iat": now,
        "exp": now + lifetime,
    }
    return jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm=ALGORITHM)


def decode_token(token: str | None, expected: TokenType, settings: Settings) -> TokenClaims | None:
    if not token:
        return None
    try:
        data = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "type", "jti", "sid", "csrf", "pwd", "exp"]},
        )
    except jwt.InvalidTokenError:
        return None
    if data["type"] != expected:
        return None
    return TokenClaims(
        user_id=int(data["sub"]),
        jti=data["jti"],
        sid=data["sid"],
        csrf=data["csrf"],
        pwd=data["pwd"],
    )


class RateLimiter:
    """Fenêtre glissante d'une minute, en mémoire (un seul processus d'API, section 3.14)."""

    def __init__(self, limit: int, window_seconds: float = 60) -> None:
        self._limit = limit
        self._window = window_seconds
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            oldest = now - self._window
            self._hits = {k: h for k, h in self._hits.items() if h[-1] > oldest}
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= oldest:
                hits.popleft()
            allowed = len(hits) < self._limit
            if allowed:
                hits.append(now)
            return allowed
