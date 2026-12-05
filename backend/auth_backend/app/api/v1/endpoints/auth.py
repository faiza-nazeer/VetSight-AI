"""/auth endpoints: register, verify-otp, resend-otp, login, me, logout."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pymongo.errors import DuplicateKeyError

from app.db.mongodb import get_database
from app.dependencies.auth import get_current_user, get_token_payload
from app.schemas.auth import LoginIn, RegisterIn, ResendOtpIn, VerifyOtpIn
from app.services import auth_service
from app.utils.serializers import serialize_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register")
def register(data: RegisterIn):
    return auth_service.register_user(data)


@router.post("/verify-otp")
def verify_otp(data: VerifyOtpIn):
    return auth_service.verify_otp(data)


@router.post("/resend-otp")
def resend_otp(data: ResendOtpIn):
    return auth_service.resend_otp(data)


@router.post("/login")
def login(data: LoginIn):
    return auth_service.login(data)


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return serialize_user(user)


@router.post("/logout")
def logout(payload: dict = Depends(get_token_payload), user: dict = Depends(get_current_user)):
    """Revoke the current token so it cannot be used again (even before it expires)."""
    try:
        get_database().revokedTokens.insert_one(
            {
                "jti": payload["jti"],
                "userId": user["_id"],
                "expiresAt": datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
            }
        )
    except DuplicateKeyError:
        pass  # already revoked
    return {"ok": True}
