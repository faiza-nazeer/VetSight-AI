
"""Shape of a document in the users collection."""

from datetime import datetime, timezone

from app.utils.districts import build_location

ROLES = ("farmer", "vet", "admin")
STATUSES = ("active", "pending", "blocked", "rejected")


def new_user_document(
    *,
    role: str,
    name: str,
    email: str,
    phone: str,
    password_hash: str,
    region: str,
    status: str,
    qualification: str | None = None,
) -> dict:
    doc = {
        "role": role,
        "name": name,
        "email": email,
        "phone": phone,
        "passwordHash": password_hash,
        "status": status,
        "location": build_location(region),
        "createdAt": datetime.now(timezone.utc),
    }

    if role == "vet":
        # Vet-only fields.
        doc["qualification"] = qualification or ""
        doc["specialty"] = ""
        doc["clinicAddress"] = ""
        doc["availableSlots"] = []

    return doc
