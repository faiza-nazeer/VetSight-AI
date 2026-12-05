
"""Business logic for registration, OTP verification and login."""

from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError

from app.core.config import get_settings
from app.core.errors import api_error
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_password_dummy,
)
from app.db.mongodb import get_database
from app.models.user import new_user_document
from app.schemas.auth import LoginIn, RegisterIn, ResendOtpIn, VerifyOtpIn
from app.services.notification_service import notify_admins_new_signup
from app.utils.email_sender import EmailDeliveryError, send_otp_email
from app.utils.otp import generate_otp, hash_otp, verify_otp_hash
from app.utils.serializers import serialize_user


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _send_code(email: str, otp: str) -> None:
    """Email the code. If sending fails, the pending signup is removed."""
    settings = get_settings()
    try:
        send_otp_email(email, otp, settings.otp_expire_seconds // 60)
    except EmailDeliveryError:
        get_database().pendingRegistrations.delete_one({"email": email})
        raise api_error(
            503,
            "email_failed",
            "Could not send the verification email. Please try again later.",
        )


def _otp_response(email: str, otp: str) -> dict:
    settings = get_settings()
    response = {
        "email": email,
        "expiresInSeconds": settings.otp_expire_seconds,
    }

    if settings.dev_show_otp:
        response["demoOtp"] = otp  # Development only.

    return response


def register_user(data: RegisterIn) -> dict:
    """Step 1: store pending signup and send OTP. No user is created yet."""

    settings = get_settings()
    db = get_database()

    if db.users.find_one({"email": data.email}, {"_id": 1}):
        raise api_error(
            409,
            "email_exists",
            "An account with this email already exists.",
        )

    otp = generate_otp()
    now = _now()

    pending = {
        "email": data.email,
        "role": data.role,
        "firstName": data.firstName,
        "lastName": data.lastName,
        "phone": data.phone or "",
        "region": data.region,

        # NEW: Store qualification until OTP is verified.
        "qualification": data.qualification,

        "passwordHash": hash_password(data.password),
        "otpHash": hash_otp(data.email, otp),
        "otpExpiresAt": now + timedelta(
            seconds=settings.otp_expire_seconds
        ),
        "attempts": 0,
        "lastSentAt": now,
        "createdAt": now,
    }

    # A new signup with the same email replaces the older pending signup.
    db.pendingRegistrations.replace_one(
        {"email": data.email},
        pending,
        upsert=True,
    )

    _send_code(data.email, otp)

    return _otp_response(data.email, otp)


def resend_otp(data: ResendOtpIn) -> dict:
    settings = get_settings()
    db = get_database()

    pending = db.pendingRegistrations.find_one(
        {"email": data.email}
    )

    if not pending:
        raise api_error(
            404,
            "not_found",
            "No pending registration found for this email.",
        )

    now = _now()

    wait = (
        settings.otp_resend_cooldown_seconds
        - (now - _as_utc(pending["lastSentAt"])).total_seconds()
    )

    if wait > 0:
        raise api_error(
            429,
            "too_many_requests",
            f"Please wait {int(wait) + 1} seconds before requesting a new code.",
        )

    otp = generate_otp()

    db.pendingRegistrations.update_one(
        {"email": data.email},
        {
            "$set": {
                "otpHash": hash_otp(data.email, otp),
                "otpExpiresAt": now + timedelta(
                    seconds=settings.otp_expire_seconds
                ),
                "attempts": 0,
                "lastSentAt": now,
            }
        },
    )

    _send_code(data.email, otp)

    return _otp_response(data.email, otp)


def verify_otp(data: VerifyOtpIn) -> dict:
    """Step 2: verify OTP and create the actual user."""

    settings = get_settings()
    db = get_database()

    pending = db.pendingRegistrations.find_one(
        {"email": data.email}
    )

    if not pending:
        raise api_error(
            404,
            "not_found",
            "No pending registration found for this email.",
        )

    if _now() > _as_utc(pending["otpExpiresAt"]):
        raise api_error(
            400,
            "otp_expired",
            "The code has expired. Request a new one.",
        )

    if pending.get("attempts", 0) >= settings.otp_max_attempts:
        raise api_error(
            400,
            "otp_invalid",
            "Too many wrong attempts. Request a new code.",
        )

    if not verify_otp_hash(
        data.email,
        data.otp,
        pending["otpHash"],
    ):
        db.pendingRegistrations.update_one(
            {"email": data.email},
            {"$inc": {"attempts": 1}},
        )

        raise api_error(
            400,
            "otp_invalid",
            "That code is not correct. Try again.",
        )

    # Farmers become active immediately.
    # Vets wait for admin approval.
    status = (
        "active"
        if pending["role"] == "farmer"
        else "pending"
    )

    user = new_user_document(
        role=pending["role"],
        name=f"{pending['firstName']} {pending['lastName']}".strip(),
        email=pending["email"],
        phone=pending.get("phone", ""),
        password_hash=pending["passwordHash"],
        region=pending["region"],
        status=status,

        # NEW: Pass qualification into the actual user document.
        qualification=pending.get("qualification"),
    )

    try:
        db.users.insert_one(user)
    except DuplicateKeyError:
        db.pendingRegistrations.delete_one(
            {"email": data.email}
        )

        raise api_error(
            409,
            "email_exists",
            "An account with this email already exists.",
        )

    db.pendingRegistrations.delete_one(
        {"email": data.email}
    )

    notify_admins_new_signup(
        user["name"],
        user["role"],
        needs_approval=(status == "pending"),
    )

    if status == "pending":
        return {"pendingApproval": True}

    return {
        "token": create_access_token(
            str(user["_id"]),
            user["role"],
        ),
        "user": serialize_user(user),
    }


def login(data: LoginIn) -> dict:
    db = get_database()

    user = db.users.find_one({"email": data.email})

    # Similar timing and error for unknown email and wrong password.
    if user is None:
        verify_password_dummy(data.password)
        raise api_error(
            401,
            "invalid_credentials",
            "Incorrect email or password.",
        )

    if not verify_password(
        data.password,
        user.get("passwordHash"),
    ):
        raise api_error(
            401,
            "invalid_credentials",
            "Incorrect email or password.",
        )

    status = user["status"]

    if status == "pending":
        raise api_error(
            403,
            "account_pending",
            "Your account is waiting for admin approval.",
        )

    if status == "blocked":
        raise api_error(
            403,
            "account_blocked",
            "This account is blocked. Please contact the admin.",
        )

    if status == "rejected":
        raise api_error(
            403,
            "account_rejected",
            "This account request was rejected.",
        )

    return {
        "token": create_access_token(
            str(user["_id"]),
            user["role"],
        ),
        "user": serialize_user(user),
    }
