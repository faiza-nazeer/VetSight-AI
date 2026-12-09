"""
Authentication / ownership helpers for the VetSight (cattle) backend.

The login token is created by auth_backend. Here we verify it (same
SECRET_KEY + ALGORITHM), make sure it was not revoked by logout and that
the user is still "active". Every farm stores ownerId = the user's id, so
each farmer only sees his own farms, cattle, images and health records.
"""

from dataclasses import dataclass

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.db.mongo import get_db

bearer_scheme = HTTPBearer(auto_error=False)

# Roles that may see ALL farms/records. Add "vet" here if vets must see
# every farmer's data too.
PRIVILEGED_ROLES = {"admin"}


@dataclass(frozen=True)
class CurrentUser:
    id: str
    role: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db=Depends(get_db),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Please log in first.")

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub", "jti"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Your session is invalid or expired. Please log in again.",
        )

    # Token revoked by logout?
    if db.revokedTokens.find_one({"jti": payload["jti"]}, {"_id": 1}):
        raise HTTPException(
            status_code=401,
            detail="You have been logged out. Please log in again.",
        )

    try:
        user_oid = ObjectId(payload["sub"])
    except (InvalidId, TypeError):
        raise HTTPException(status_code=401, detail="Invalid session.")

    user = db.users.find_one({"_id": user_oid})

    if user is None or user.get("status") != "active":
        raise HTTPException(
            status_code=401,
            detail="This account cannot be used. Please log in again.",
        )

    return CurrentUser(id=str(user["_id"]), role=str(user.get("role", "")))


def to_object_id(value, not_found_detail: str = "Not found") -> ObjectId:
    """Convert an id string to ObjectId; a bad id is simply 'not found'."""
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        raise HTTPException(status_code=404, detail=not_found_detail)


def to_int_id(value, not_found_detail: str = "Not found") -> int:
    """Simple numeric ids (1, 2, 3 ...). Accepts 5, "5" or " 5 "."""
    if isinstance(value, bool):
        raise HTTPException(status_code=404, detail=not_found_detail)

    try:
        number = int(str(value).strip())
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail=not_found_detail)

    if number < 1:
        raise HTTPException(status_code=404, detail=not_found_detail)

    return number


def to_farm_id(value, not_found_detail: str = "Farm not found") -> int:
    return to_int_id(value, not_found_detail)


def to_image_id(value, not_found_detail: str = "Cattle image not found") -> int:
    return to_int_id(value, not_found_detail)


def farm_filter(user: CurrentUser) -> dict:
    """Mongo filter selecting the farms this user may access."""
    if user.role in PRIVILEGED_ROLES:
        return {}
    return {"ownerId": user.id}


def my_farm_ids(db, user: CurrentUser) -> list:
    """ObjectIds of all farms this user may access."""
    return [f["_id"] for f in db.farms.find(farm_filter(user), {"_id": 1})]


def get_owned_farm_or_404(db, farm_id, user: CurrentUser) -> dict:
    """Return the farm only if it belongs to the user, otherwise 404.

    404 (not 403) on purpose, so other people's farm ids are not revealed.
    """
    farm = db.farms.find_one(
        {"_id": to_farm_id(farm_id), **farm_filter(user)}
    )

    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")

    return farm