
"""Profile updates for the logged-in user."""

import math
from datetime import datetime, timezone

from pymongo import ReturnDocument

from app.db.mongodb import get_database
from app.schemas.user import AvailabilityIn, UpdateProfileIn
from app.utils.districts import DISTRICT_COORDS, build_location
from app.utils.serializers import serialize_user, to_iso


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


def _distance_km(a: tuple, b: tuple) -> float:
    """Straight-line distance between two (lat, lng) points (haversine)."""

    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )

    return 6371 * 2 * math.asin(math.sqrt(h))


def list_vets(region: str | None = None) -> list[dict]:
    """Approved vets for the farmer's booking screen.

    Only active (admin-approved) vets are returned, with their FUTURE slots,
    nearest first. The vet's email is not exposed.
    """

    now = datetime.now(timezone.utc)
    origin = DISTRICT_COORDS.get(region) if region else None

    vets = []

    for doc in get_database().users.find({"role": "vet", "status": "active"}):
        vet = serialize_user(doc)
        vet.pop("email", None)

        future = []

        for slot in doc.get("availableSlots", []):
            if slot.tzinfo is None:
                slot = slot.replace(tzinfo=timezone.utc)

            if slot > now:
                future.append(slot)

        vet["availableSlots"] = [to_iso(slot) for slot in sorted(future)]

        vet_region = (doc.get("location") or {}).get("region")
        vet_coords = DISTRICT_COORDS.get(vet_region)

        vet["distanceKm"] = (
            round(_distance_km(origin, vet_coords))
            if origin and vet_coords
            else None
        )

        vets.append(vet)

    vets.sort(key=lambda v: v["distanceKm"] if v["distanceKm"] is not None else 10**9)

    return vets
