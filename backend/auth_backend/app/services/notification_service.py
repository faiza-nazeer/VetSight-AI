"""Small helper to create notification documents (the full notifications module comes later)."""

import logging
from datetime import datetime, timezone

from bson import ObjectId

from app.db.mongodb import get_database

logger = logging.getLogger("vetsight.notifications")


def create_notification(user_id: ObjectId, type_: str, message: str) -> None:
    get_database().notifications.insert_one(
        {
            "userId": user_id,
            "type": type_,
            "message": message,
            "isRead": False,
            "createdAt": datetime.now(timezone.utc),
        }
    )


def notify_admins_new_signup(name: str, role: str, needs_approval: bool) -> None:
    """Tell every admin that someone registered. Failures are logged, never raised."""
    try:
        suffix = " and is waiting for approval." if needs_approval else "."
        message = f"{name} registered as {role}{suffix}"
        for admin in get_database().users.find({"role": "admin", "status": "active"}, {"_id": 1}):
            create_notification(admin["_id"], "newRequest", message)
    except Exception as exc:
        logger.warning("Could not notify admins: %s", exc)
