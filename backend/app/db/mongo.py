"""MongoDB connection (same Atlas database that auth_backend uses)."""

import certifi
from pymongo import ASCENDING, MongoClient, ReturnDocument

from app.core.config import settings

_client = None


def get_client() -> MongoClient:
    global _client

    if _client is None:
        if not settings.MONGODB_URI:
            raise RuntimeError(
                "MONGODB_URI is missing. Put it in auth_backend/.env "
                "(or backend/.env)."
            )

        # tz_aware=True -> datetimes come back as UTC with timezone info,
        # so the frontend shows the correct local time.
        _client = MongoClient(
            settings.MONGODB_URI,
            tlsCAFile=certifi.where(),
            tz_aware=True,
        )

    return _client


def get_db():
    """FastAPI dependency: returns the database object."""
    return get_client()[settings.DATABASE_NAME]


def _next_number(db, counter_name: str) -> int:
    """Atomic counter: 1, 2, 3 ... Numbers are never re-used after a delete."""
    counter = db.counters.find_one_and_update(
        {"_id": counter_name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )

    return counter["seq"]


def _sync_counter(db, counter_name: str, collection_name: str) -> None:
    """Make sure the counter is never behind the highest existing numeric id."""
    highest = 0

    for doc in db[collection_name].find({"_id": {"$type": "number"}}, {"_id": 1}):
        highest = max(highest, int(doc["_id"]))

    db.counters.update_one(
        {"_id": counter_name},
        {"$max": {"seq": highest}},
        upsert=True,
    )


def next_farm_id(db) -> int:
    return _next_number(db, "farms")


def next_image_id(db) -> int:
    return _next_number(db, "cattle_images")


def next_prediction_id(db) -> int:
    return _next_number(db, "disease_predictions")


def sync_prediction_counter(db) -> None:
    _sync_counter(db, "disease_predictions", "disease_predictions")


def sync_farm_counter(db) -> None:
    _sync_counter(db, "farms", "farms")


def sync_image_counter(db) -> None:
    _sync_counter(db, "cattle_images", "cattle_images")


def ensure_indexes() -> None:
    db = get_db()

    sync_farm_counter(db)
    sync_image_counter(db)
    sync_prediction_counter(db)

    db.farms.create_index([("ownerId", ASCENDING)])
    db.cattle.create_index([("farmId", ASCENDING)])
    db.cattle_images.create_index([("cattleId", ASCENDING)])
    db.disease_predictions.create_index([("farmId", ASCENDING)])
    db.disease_predictions.create_index([("imageId", ASCENDING)])


def close_client() -> None:
    global _client

    if _client is not None:
        _client.close()
        _client = None