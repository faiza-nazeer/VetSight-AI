"""Application settings, loaded once from environment variables / the .env file."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Project root = the folder that contains the "app" folder and the .env file.
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _get_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name, "").strip()
    return int(value) if value else default


@dataclass(frozen=True)
class Settings:
    # MongoDB Atlas
    mongodb_uri: str
    database_name: str

    # JWT
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int

    # CORS: list of frontend origins that may call this API
    cors_origins: list[str]

    # OTP
    otp_expire_seconds: int
    otp_max_attempts: int
    otp_resend_cooldown_seconds: int
    # Development only: when true, the OTP is also returned in the API response
    # (the frontend shows it on screen) and printed in the terminal.
    dev_show_otp: bool

    # SMTP (used to email the OTP). Leave SMTP_HOST empty to skip real emails.
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_from: str


@lru_cache
def get_settings() -> Settings:
    mongodb_uri = os.getenv("MONGODB_URI", "").strip()
    if not mongodb_uri:
        raise RuntimeError("MONGODB_URI is missing. Add it to your .env file.")

    secret_key = os.getenv("SECRET_KEY", "").strip()
    if len(secret_key) < 32:
        raise RuntimeError(
            "SECRET_KEY is missing or too short (use at least 32 characters). "
            'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )

    origins_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    cors_origins = [o.strip().rstrip("/") for o in origins_raw.split(",") if o.strip()]

    smtp_user = os.getenv("SMTP_USER", "").strip()

    return Settings(
        mongodb_uri=mongodb_uri,
        database_name=os.getenv("DATABASE_NAME", "vetsight_ai").strip() or "vetsight_ai",
        secret_key=secret_key,
        algorithm=os.getenv("ALGORITHM", "HS256").strip() or "HS256",
        access_token_expire_minutes=_get_int("ACCESS_TOKEN_EXPIRE_MINUTES", 60),
        cors_origins=cors_origins,
        otp_expire_seconds=_get_int("OTP_EXPIRE_SECONDS", 300),
        otp_max_attempts=_get_int("OTP_MAX_ATTEMPTS", 5),
        otp_resend_cooldown_seconds=_get_int("OTP_RESEND_COOLDOWN_SECONDS", 30),
        dev_show_otp=_get_bool("DEV_SHOW_OTP", False),
        smtp_host=os.getenv("SMTP_HOST", "").strip(),
        smtp_port=_get_int("SMTP_PORT", 587),
        smtp_user=smtp_user,
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        smtp_from=os.getenv("SMTP_FROM", "").strip() or smtp_user,
    )
