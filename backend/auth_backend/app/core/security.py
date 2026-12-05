"""Password hashing and JWT helpers."""

import uuid
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

# Argon2 is the recommended algorithm in pwdlib.
_password_hasher = PasswordHash.recommended()

# A real hash that is verified when the email does not exist, so a login for an
# unknown email takes about as long as a login for a known email.
_DUMMY_HASH = _password_hasher.hash("vetsight-dummy-password")


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        return _password_hasher.verify(password, password_hash or _DUMMY_HASH)
    except Exception:
        return False


def verify_password_dummy(password: str) -> None:
    """Spend the same time as a real check (used when the user does not exist)."""
    verify_password(password, _DUMMY_HASH)


def create_access_token(user_id: str, role: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "role": role,
        "jti": uuid.uuid4().hex,  # unique token id, used for logout (revocation)
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict:
    """Return the token payload, or raise jwt.InvalidTokenError (expired, bad signature, ...)."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
        options={"require": ["exp", "sub", "jti"]},
    )
