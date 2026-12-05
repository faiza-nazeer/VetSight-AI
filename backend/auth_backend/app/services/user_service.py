
"""Profile updates for the logged-in user."""

from datetime import timezone

from pymongo import ReturnDocument

from app.db.mongodb import get_database
from app.schemas.user import AvailabilityIn, UpdateProfileIn
from app.utils.districts import build_location
from app.utils.serializers import serialize_user


def update_profile(user: dict, data: UpdateProfileIn) -> dict:
    changes: dict = {}

    if data.name is not None:
        changes["name"] = data.name

    if data.phone is not None:
        changes["phone"] = data.phone

    if data.region is not None:
        changes["location"] = build_location(data.region)

    # Qualification, specialty and clinic address belong only to vets.
    if user["role"] == "vet":

        if data.qualification is not None:
            changes["qualification"] = data.qualification

        if data.specialty is not None:
            changes["specialty"] = data.specialty.strip()

        if data.clinicAddress is not None:
            changes["clinicAddress"] = data.clinicAddress.strip()

    if not changes:
        return serialize_user(user)

    updated = get_database().users.find_one_and_update(
        {"_id": user["_id"]},
        {"$set": changes},
        return_document=ReturnDocument.AFTER,
    )

    return serialize_user(updated)


def set_availability(user: dict, data: AvailabilityIn) -> dict:
    """Replace vet availability slots, stored in UTC."""

    slots = set()

    for slot in data.availableSlots:

        if slot.tzinfo is None:
            slot = slot.replace(tzinfo=timezone.utc)

        slots.add(slot.astimezone(timezone.utc))

    updated = get_database().users.find_one_and_update(
        {"_id": user["_id"]},
        {"$set": {"availableSlots": sorted(slots)}},
        return_document=ReturnDocument.AFTER,
    )

    return serialize_user(updated)
