"""OTP (one-time code) helpers. Only a keyed hash of the code is stored in the database."""

import hashlib
import hmac
import secrets

from app.core.config import get_settings


def generate_otp() -> str:
    """Random 6-digit code, for example '048213'."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(email: str, otp: str) -> str:
    key = get_settings().secret_key.encode("utf-8")
    message = f"{email}:{otp}".encode("utf-8")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def verify_otp_hash(email: str, otp: str, stored_hash: str) -> bool:
    # compare_digest avoids timing differences between right and wrong codes
    return hmac.compare_digest(hash_otp(email, otp), stored_hash)
