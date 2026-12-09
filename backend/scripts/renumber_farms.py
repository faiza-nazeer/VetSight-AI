"""
One-time script: give your EXISTING farms, images AND detections simple ids 1, 2, 3 ...
(oldest first), and fix old image paths that contain backslashes.

Run from the backend folder (venv active):

    python scripts/renumber_farms.py --dry-run     # only shows what will change
    python scripts/renumber_farms.py               # does it

Cattle, images and disease predictions are moved to the new ids too.
Safe to run again: farms that already have a number are skipped.
"""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db.mongo import (  # noqa: E402
    get_db,
    next_farm_id,
    next_image_id,
    next_prediction_id,
    sync_farm_counter,
    sync_image_counter,
    sync_prediction_counter,
)


def _sort_key(farm):
    created = farm.get("createdAt") or datetime.min.replace(tzinfo=timezone.utc)
    return (created, str(farm["_id"]))


def renumber(db, dry_run=False):
    # Make sure new numbers start after any farm that is already numbered
    sync_farm_counter(db)

    old_farms = [
        f for f in db.farms.find({})
        if isinstance(f["_id"], bool) or not isinstance(f["_id"], (int, float))
    ]
    old_farms.sort(key=_sort_key)

    moved = []

    for farm in old_farms:
        old_id = farm["_id"]
        new_id = "(next number)" if dry_run else next_farm_id(db)

        print(f"  {old_id}  ->  {new_id}   {farm.get('farm_name')}")

        if dry_run:
            continue

        new_doc = {**farm, "_id": new_id}
        db.farms.insert_one(new_doc)

        db.cattle.update_many({"farmId": old_id}, {"$set": {"farmId": new_id}})
        db.cattle_images.update_many({"farmId": old_id}, {"$set": {"farmId": new_id}})
        db.disease_predictions.update_many({"farmId": old_id}, {"$set": {"farmId": new_id}})

        db.farms.delete_one({"_id": old_id})
        moved.append((old_id, new_id))

    return moved


def renumber_images(db, dry_run=False):
    sync_image_counter(db)

    old_images = [
        i for i in db.cattle_images.find({})
        if isinstance(i["_id"], bool) or not isinstance(i["_id"], (int, float))
    ]
    old_images.sort(
        key=lambda i: (
            i.get("uploadedAt") or datetime.min.replace(tzinfo=timezone.utc),
            str(i["_id"]),
        )
    )

    for image in old_images:
        old_id = image["_id"]
        new_id = "(next number)" if dry_run else next_image_id(db)

        print(f"  image {old_id}  ->  {new_id}")

        if dry_run:
            continue

        db.cattle_images.insert_one({**image, "_id": new_id})
        db.disease_predictions.update_many({"imageId": old_id}, {"$set": {"imageId": new_id}})
        db.cattle_images.delete_one({"_id": old_id})

    # old records saved "uploads\\cattle\\x.jpg" on Windows -> make it "uploads/cattle/x.jpg"
    if not dry_run:
        for image in db.cattle_images.find({"image_path": {"$regex": "\\\\"}}):
            db.cattle_images.update_one(
                {"_id": image["_id"]},
                {"$set": {"image_path": image["image_path"].replace("\\", "/")}},
            )

    return len(old_images)


def renumber_predictions(db, dry_run=False):
    sync_prediction_counter(db)

    old = [
        p for p in db.disease_predictions.find({})
        if isinstance(p["_id"], bool) or not isinstance(p["_id"], (int, float))
    ]
    old.sort(
        key=lambda p: (
            p.get("createdAt") or datetime.min.replace(tzinfo=timezone.utc),
            str(p["_id"]),
        )
    )

    for prediction in old:
        new_id = "(next number)" if dry_run else next_prediction_id(db)
        print(f"  detection {prediction['_id']}  ->  {new_id}")

        if dry_run:
            continue

        db.disease_predictions.insert_one({**prediction, "_id": new_id})
        db.disease_predictions.delete_one({"_id": prediction["_id"]})

    return len(old)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    db = get_db()
    print("Farms to renumber:")
    moved = renumber(db, dry_run=args.dry_run)

    print("Images to renumber:")
    images = renumber_images(db, dry_run=args.dry_run)

    print("Detections to renumber:")
    detections = renumber_predictions(db, dry_run=args.dry_run)

    if args.dry_run:
        print("\nDry run only - nothing was changed.")
    else:
        print(f"\nDone. {len(moved)} farm(s) {images} image(s) and {detections} detection(s) renumbered.")


if __name__ == "__main__":
    main()