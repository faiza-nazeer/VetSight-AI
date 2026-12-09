"""
One-time script: copy the OLD SQLite data (vetsight.db) into MongoDB.

Run from the backend folder (venv active):

    python scripts/migrate_sqlite_to_mongo.py
    python scripts/migrate_sqlite_to_mongo.py --db vetsight.db --assign-unmatched-to farmer@example.com

Each old farm is given to the user whose login email == farm email.
Farms with no matching user are listed; use --assign-unmatched-to to give
them to one user. Safe to run again: already-copied farms are skipped.
"""

import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.db.mongo import ensure_indexes, get_db  # noqa: E402


def parse_dt(value):
    if not value:
        return datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=str(BACKEND_DIR / "vetsight.db"))
    parser.add_argument("--assign-unmatched-to", default=None,
                        help="login email of the user who gets farms with no matching email")
    args = parser.parse_args()

    if not Path(args.db).exists():
        sys.exit(f"SQLite file not found: {args.db}")

    sql = sqlite3.connect(args.db)
    sql.row_factory = sqlite3.Row
    db = get_db()

    users_by_email = {
        u["email"].lower(): str(u["_id"])
        for u in db.users.find({}, {"email": 1}) if u.get("email")
    }

    fallback_owner = None
    if args.assign_unmatched_to:
        fallback_owner = users_by_email.get(args.assign_unmatched_to.lower())
        if not fallback_owner:
            sys.exit("No user found with email: " + args.assign_unmatched_to)

    farm_map, cattle_map, image_map = {}, {}, {}
    unmatched = []

    # ---- farms
    for row in sql.execute("SELECT * FROM farms ORDER BY id"):
        existing = db.farms.find_one({"legacyId": row["id"]})
        if existing:
            farm_map[row["id"]] = existing["_id"]
            continue

        owner = users_by_email.get((row["email"] or "").lower()) or fallback_owner
        if not owner:
            unmatched.append((row["id"], row["farm_name"], row["email"]))

        farm_map[row["id"]] = db.farms.insert_one({
            "legacyId": row["id"],
            "ownerId": owner,
            "farm_name": row["farm_name"],
            "owner_name": row["owner_name"],
            "email": row["email"],
            "phone": row["phone"],
            "province": row["province"],
            "district": row["district"],
            "tehsil": row["tehsil"],
            "village": row["village"],
            "address": row["address"],
            "createdAt": parse_dt(row["created_at"]),
        }).inserted_id

    # ---- cattle
    for row in sql.execute("SELECT * FROM cattle ORDER BY id"):
        existing = db.cattle.find_one({"legacyId": row["id"]})
        if existing:
            cattle_map[row["id"]] = existing["_id"]
            continue
        if row["farm_id"] not in farm_map:
            continue
        cattle_map[row["id"]] = db.cattle.insert_one({
            "legacyId": row["id"],
            "farmId": farm_map[row["farm_id"]],
            "tag_number": row["tag_number"],
            "animal_type": row["animal_type"],
            "breed": row["breed"],
            "gender": row["gender"],
            "age_months": row["age_months"],
            "weight_kg": row["weight_kg"],
            "createdAt": parse_dt(row["created_at"]),
        }).inserted_id

    # ---- images
    for row in sql.execute("SELECT * FROM cattle_images ORDER BY id"):
        existing = db.cattle_images.find_one({"legacyId": row["id"]})
        if existing:
            image_map[row["id"]] = existing["_id"]
            continue
        if row["cattle_id"] not in cattle_map:
            continue
        cattle_doc = db.cattle.find_one({"_id": cattle_map[row["cattle_id"]]})
        image_map[row["id"]] = db.cattle_images.insert_one({
            "legacyId": row["id"],
            "cattleId": cattle_map[row["cattle_id"]],
            "farmId": cattle_doc["farmId"],
            "image_path": row["image_path"],
            "uploadedAt": parse_dt(row["uploaded_at"]),
        }).inserted_id

    # ---- predictions
    copied = 0
    for row in sql.execute("SELECT * FROM disease_predictions ORDER BY id"):
        if db.disease_predictions.find_one({"legacyId": row["id"]}):
            continue
        if row["image_id"] not in image_map:
            continue
        image_doc = db.cattle_images.find_one({"_id": image_map[row["image_id"]]})
        db.disease_predictions.insert_one({
            "legacyId": row["id"],
            "farmId": image_doc["farmId"],
            "cattleId": image_doc["cattleId"],
            "imageId": image_map[row["image_id"]],
            "predicted_disease": row["predicted_disease"],
            "confidence": row["confidence"],
            "age_years": row["age_years"],
            "gender": row["gender"],
            "weight_kg": row["weight_kg"],
            "prediction_status": row["prediction_status"],
            "createdAt": parse_dt(row["created_at"]),
        })
        copied += 1

    ensure_indexes()

    print(f"Farms: {len(farm_map)}  Cattle: {len(cattle_map)}  "
          f"Images: {len(image_map)}  New predictions copied: {copied}")

    if unmatched:
        print("\nThese farms have NO owner (no user with the same email):")
        for fid, name, email in unmatched:
            print(f"  old farm id {fid}: {name} <{email}>")
        print("Re-run with --assign-unmatched-to <user email> to give them to one user.")


if __name__ == "__main__":
    main()
