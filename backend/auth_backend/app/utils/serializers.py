
"""Convert MongoDB documents into public API JSON responses."""

from datetime import datetime, timezone


def to_iso(value: datetime | None) -> str | None:
    """Convert datetime to an ISO-8601 UTC string."""

    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return (
        value.astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def serialize_user(doc: dict) -> dict:
    """Public user object. Never expose passwordHash."""

    user = {
        "_id": str(doc["_id"]),
        "role": doc["role"],
        "name": doc.get("name", ""),
        "email": doc["email"],
        "phone": doc.get("phone", ""),
        "status": doc["status"],
        "createdAt": to_iso(doc.get("createdAt")),
        "location": doc.get("location"),
    }

    if doc["role"] == "vet":
        user["qualification"] = doc.get("qualification", "")
        user["specialty"] = doc.get("specialty", "")
        user["clinicAddress"] = doc.get("clinicAddress", "")
        user["availableSlots"] = [
            to_iso(s)
            for s in doc.get("availableSlots", [])
        ]

    return user
