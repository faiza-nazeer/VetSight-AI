"""Appointments and digital prescriptions (stored in MongoDB)."""

import re
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId

from app.core.errors import api_error
from app.db.mongodb import get_database
from app.schemas.appointment import (
    AppointmentIn,
    AppointmentUpdateIn,
    PrescriptionIn,
)
from app.utils.serializers import to_iso

OPEN_STATUSES = ["requested", "confirmed", "rescheduled"]


# -------------------------------------------------------------
# small helpers
# -------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_ms(value: datetime) -> datetime:
    """UTC datetime cut to milliseconds (MongoDB stores milliseconds)."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    value = value.astimezone(timezone.utc)

    return value.replace(microsecond=(value.microsecond // 1000) * 1000)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _not_found():
    return api_error(404, "not_found", "We could not find that record.")


def _oid(value) -> ObjectId:
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        raise _not_found()


def _flex_ids(value) -> list:
    """Farm / prediction ids may be strings, numbers or ObjectIds."""

    text = str(value)
    candidates = [text]

    if text.isdigit():
        candidates.append(int(text))

    if ObjectId.is_valid(text):
        candidates.append(ObjectId(text))

    return candidates


def _find_flex(collection, value):
    return collection.find_one({"_id": {"$in": _flex_ids(value)}})


def _decode_cattle_count(village) -> int:
    hit = re.search(r"f=(\d+);m=(\d+)", str(village or ""))
    return int(hit.group(1)) + int(hit.group(2)) if hit else 0


# -------------------------------------------------------------
# response shape (what the frontend expects)
# -------------------------------------------------------------

def _view(db, a: dict, cache: dict) -> dict:
    def cached(kind, key, loader):
        k = (kind, str(key))
        if k not in cache:
            cache[k] = loader()
        return cache[k]

    farm = cached(
        "farm", a["farmId"], lambda: _find_flex(db.farms, a["farmId"])
    ) or {}

    doctor = cached(
        "user", a["doctorId"],
        lambda: db.users.find_one({"_id": _oid(a["doctorId"])})
    ) or {}

    farmer = cached(
        "user", a["userId"],
        lambda: db.users.find_one({"_id": _oid(a["userId"])})
    ) or {}

    record = None
    if a.get("healthRecordId"):
        record = cached(
            "record", a["healthRecordId"],
            lambda: _find_flex(db.disease_predictions, a["healthRecordId"])
        )

    return {
        "_id": str(a["_id"]),
        "userId": a["userId"],
        "farmId": a["farmId"],
        "doctorId": a["doctorId"],
        "healthRecordId": a.get("healthRecordId"),
        "appointmentType": a["appointmentType"],
        "scheduledAt": to_iso(a["scheduledAt"]),
        "status": a["status"],
        "consultationNotes": a.get("consultationNotes", ""),
        "cancelReason": a.get("cancelReason", ""),
        "cancelledBy": a.get("cancelledBy"),
        "createdAt": to_iso(a.get("createdAt")),

        "imageId": str(record["imageId"]) if record and record.get("imageId") is not None else None,
        "farmerName": farmer.get("name", ""),
        "doctorName": doctor.get("name", ""),
        "doctorSpecialty": doctor.get("specialty", ""),
        "clinicAddress": doctor.get("clinicAddress", ""),
        "farmRegion": farm.get("district", ""),
        "farmAddress": farm.get("address") or "",
        "cattleCount": _decode_cattle_count(farm.get("village")),
        "animal": (
            {
                "ageYears": record.get("age_years"),
                "gender": str(record.get("gender") or "").lower(),
                "weightKg": record.get("weight_kg"),
            }
            if record and record.get("gender")
            else None
        ),
        "diagnosis": (
            {
                "disease": record.get("predicted_disease"),
                "confidence": record.get("confidence"),
                "imageUrl": "",
                "modelVersion": "",
            }
            if record
            else None
        ),
        "hasPrescription": db.prescriptions.find_one(
            {"appointmentId": str(a["_id"])}, {"_id": 1}
        ) is not None,
    }


# -------------------------------------------------------------
# list / create
# -------------------------------------------------------------

def list_appointments(user: dict) -> list[dict]:
    db = get_database()

    if user["role"] == "farmer":
        query = {"userId": str(user["_id"])}
    elif user["role"] == "vet":
        query = {"doctorId": str(user["_id"])}
    else:
        query = {}

    cache: dict = {}
    rows = db.appointments.find(query).sort("scheduledAt", -1)

    return [_view(db, a, cache) for a in rows]


def create_appointment(user: dict, data: AppointmentIn) -> dict:
    db = get_database()

    if user["role"] != "farmer":
        raise api_error(403, "forbidden", "Only farmers can book appointments.")

    vet = db.users.find_one(
        {"_id": _oid(data.doctorId), "role": "vet", "status": "active"}
    )
    if not vet:
        raise _not_found()

    # The farm must belong to the logged-in farmer.
    farm = _find_flex(db.farms, data.farmId)
    if not farm or str(farm.get("ownerId")) != str(user["_id"]):
        raise _not_found()

    if data.appointmentType == "farm-visit" and not str(farm.get("address") or "").strip():
        raise api_error(
            400, "farm_address_required",
            "Add the farm address before requesting a farm visit.",
        )

    record_id = None
    if data.healthRecordId:
        record = _find_flex(db.disease_predictions, data.healthRecordId)
        if not record or str(record.get("farmId")) != str(farm["_id"]):
            raise _not_found()
        record_id = str(record["_id"])

    when = _utc_ms(data.scheduledAt)

    if when <= _now():
        raise api_error(409, "slot_unavailable", "That time is no longer available. Choose another.")

    # Take the slot atomically so two farmers cannot book the same time.
    claimed = db.users.find_one_and_update(
        {"_id": vet["_id"], "availableSlots": when},
        {"$pull": {"availableSlots": when}},
    )
    if claimed is None:
        raise api_error(409, "slot_unavailable", "That time is no longer available. Choose another.")

    doc = {
        "userId": str(user["_id"]),
        "farmId": str(farm["_id"]),
        "doctorId": str(vet["_id"]),
        "healthRecordId": record_id,
        "appointmentType": data.appointmentType,
        "scheduledAt": when,
        "status": "requested",
        "consultationNotes": "",
        "cancelReason": "",
        "cancelledBy": None,
        "createdAt": _now(),
    }

    try:
        doc["_id"] = db.appointments.insert_one(doc).inserted_id
    except Exception:
        db.users.update_one({"_id": vet["_id"]}, {"$addToSet": {"availableSlots": when}})
        raise

    return _view(db, doc, {})


# -------------------------------------------------------------
# update (confirm / reschedule / complete / cancel / accept-reschedule)
# -------------------------------------------------------------

def _free_slot(db, vet_id: str, when: datetime) -> None:
    """Give a future slot back to the vet."""

    when = _utc_ms(when)

    if when > _now():
        db.users.update_one(
            {"_id": _oid(vet_id)}, {"$addToSet": {"availableSlots": when}}
        )


def _bad_state():
    return api_error(400, "invalid_input", "This action is not possible for the appointment's current status.")


def update_appointment(user: dict, appointment_id: str, data: AppointmentUpdateIn) -> dict:
    db = get_database()

    a = db.appointments.find_one({"_id": _oid(appointment_id)})
    if not a:
        raise _not_found()

    is_farmer = user["role"] == "farmer" and a["userId"] == str(user["_id"])
    is_vet = user["role"] == "vet" and a["doctorId"] == str(user["_id"])

    if not (is_farmer or is_vet):
        raise _not_found()   # someone else's appointment

    action = data.action
    changes: dict = {}

    if action == "confirm":
        if not is_vet or a["status"] != "requested":
            raise _bad_state()
        changes["status"] = "confirmed"

    elif action == "reschedule":
        if not is_vet or a["status"] not in OPEN_STATUSES or data.scheduledAt is None:
            raise _bad_state()

        new_time = _utc_ms(data.scheduledAt)
        if new_time <= _now():
            raise api_error(409, "slot_unavailable", "That time is no longer available. Choose another.")

        _free_slot(db, a["doctorId"], a["scheduledAt"])
        db.users.update_one(
            {"_id": _oid(a["doctorId"])}, {"$pull": {"availableSlots": new_time}}
        )
        changes.update(scheduledAt=new_time, status="rescheduled")

    elif action == "complete":
        if not is_vet or a["status"] not in ("confirmed", "rescheduled"):
            raise _bad_state()
        changes["status"] = "completed"
        if data.notes is not None:
            changes["consultationNotes"] = data.notes.strip()

    elif action == "cancel":
        if a["status"] not in OPEN_STATUSES:
            raise _bad_state()
        _free_slot(db, a["doctorId"], a["scheduledAt"])
        changes.update(
            status="cancelled",
            cancelReason=(data.reason or "").strip(),
            cancelledBy=user["role"],
        )

    elif action == "accept-reschedule":
        if not is_farmer or a["status"] != "rescheduled":
            raise _bad_state()
        changes["status"] = "confirmed"

    db.appointments.update_one({"_id": a["_id"]}, {"$set": changes})

    return _view(db, db.appointments.find_one({"_id": a["_id"]}), {})


# -------------------------------------------------------------
# prescriptions
# -------------------------------------------------------------

def save_prescription(user: dict, appointment_id: str, data: PrescriptionIn) -> dict:
    db = get_database()

    a = db.appointments.find_one({"_id": _oid(appointment_id)})

    if (
        not a
        or user["role"] != "vet"
        or a["doctorId"] != str(user["_id"])
    ):
        raise _not_found()

    if a["status"] == "cancelled":
        raise _bad_state()

    rx = {
        "appointmentId": str(a["_id"]),
        "farmId": a["farmId"],
        "userId": a["userId"],
        "doctorId": a["doctorId"],
        "medicine": [m.model_dump() for m in data.medicine],
        "notes": data.notes.strip(),
        "createdAt": _now(),
    }
    rx["_id"] = db.prescriptions.insert_one(rx).inserted_id

    return _rx_view(rx, user.get("name", ""))


def _rx_view(rx: dict, doctor_name: str) -> dict:
    return {
        "_id": str(rx["_id"]),
        "appointmentId": rx["appointmentId"],
        "farmId": rx["farmId"],
        "userId": rx["userId"],
        "doctorId": rx["doctorId"],
        "medicine": rx["medicine"],
        "notes": rx.get("notes", ""),
        "createdAt": to_iso(rx.get("createdAt")),
        "doctorName": doctor_name,
    }


def list_prescriptions(user: dict) -> list[dict]:
    db = get_database()

    if user["role"] == "farmer":
        query = {"userId": str(user["_id"])}
    elif user["role"] == "vet":
        query = {"doctorId": str(user["_id"])}
    else:
        query = {}

    names: dict = {}
    result = []

    for rx in db.prescriptions.find(query).sort("createdAt", -1):
        if rx["doctorId"] not in names:
            doc = db.users.find_one({"_id": _oid(rx["doctorId"])}) or {}
            names[rx["doctorId"]] = doc.get("name", "")
        result.append(_rx_view(rx, names[rx["doctorId"]]))

    return result
