"""Admin actions on user accounts (approve / block / reject / delete)."""

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument

from app.core.errors import api_error
from app.db.mongodb import get_database
from app.utils.serializers import serialize_user


def _to_object_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise api_error(404, "not_found", "User not found.")


def _get_target(admin: dict, user_id: str) -> dict:
    """Load the user an admin wants to change. Admins cannot change themselves or other admins."""
    target = get_database().users.find_one({"_id": _to_object_id(user_id)})
    if target is None:
        raise api_error(404, "not_found", "User not found.")
    if target["_id"] == admin["_id"]:
        raise api_error(400, "invalid_input", "You cannot change your own account.")
    if target["role"] == "admin":
        raise api_error(400, "invalid_input", "Admin accounts cannot be changed here.")
    return target


def list_users() -> list[dict]:
    docs = get_database().users.find({}).sort("createdAt", -1)
    return [serialize_user(d) for d in docs]


def set_user_status(admin: dict, user_id: str, status: str) -> dict:
    target = _get_target(admin, user_id)
    updated = get_database().users.find_one_and_update(
        {"_id": target["_id"]},
        {"$set": {"status": status}},
        return_document=ReturnDocument.AFTER,
    )
    return serialize_user(updated)


def delete_user(admin: dict, user_id: str) -> dict:
    target = _get_target(admin, user_id)
    db = get_database()
    db.users.delete_one({"_id": target["_id"]})
    db.notifications.delete_many({"userId": target["_id"]})
    # Later modules (farms, animals, appointments...) should also clean up their data here.
    return {"ok": True}
