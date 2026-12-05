"""FastAPI dependencies: who is the current user, and which roles are allowed."""

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import api_error
from app.core.security import decode_access_token
from app.db.mongodb import get_database

# auto_error=False so we can return our own {code, message} error.
bearer_scheme = HTTPBearer(auto_error=False)

_STATUS_ERRORS = {
    "pending": ("account_pending", "Your account is waiting for admin approval."),
    "blocked": ("account_blocked", "This account is blocked. Please contact the admin."),
    "rejected": ("account_rejected", "This account request was rejected."),
}


def get_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise api_error(401, "not_authenticated", "Please log in first.")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise api_error(401, "invalid_token", "Your session is invalid or expired. Please log in again.")

    # Token was revoked by logout?
    if get_database().revokedTokens.find_one({"jti": payload["jti"]}, {"_id": 1}):
        raise api_error(401, "invalid_token", "You have been logged out. Please log in again.")
    return payload


def get_current_user(payload: dict = Depends(get_token_payload)) -> dict:
    try:
        user_id = ObjectId(payload["sub"])
    except (InvalidId, TypeError):
        raise api_error(401, "invalid_token", "Your session is invalid. Please log in again.")

    user = get_database().users.find_one({"_id": user_id})
    if user is None:
        raise api_error(401, "invalid_token", "This account no longer exists.")

    # A blocked/rejected/pending user with an old token is rejected with 401 so the frontend logs them out.
    if user["status"] != "active":
        code, message = _STATUS_ERRORS.get(user["status"], ("account_blocked", "This account cannot be used."))
        raise api_error(401, code, message)
    return user


def require_roles(*roles: str):
    """Use as: Depends(require_roles("vet")) or Depends(require_roles("farmer", "vet"))."""

    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in roles:
            raise api_error(403, "forbidden", "You do not have permission to do this.")
        return user

    return checker
