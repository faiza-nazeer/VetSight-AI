"""
Delete ONLY the farm data, so you can start fresh with the new backend:

  - MongoDB: farms, cattle, cattle_images, disease_predictions
  - uploaded image files in backend/uploads/cattle/
  - the id counters of those collections (so new ids start from 1 again,
    if your project uses a counters/sequence collection)
  - (optional, --sqlite) the old unused SQLite file vetsight.db

NOT touched: users, OTPs, logins/tokens and every other collection,
so accounts keep working and all other pages keep showing normally.

Run from the backend folder (venv active, stop both servers first):

    python scripts/reset_farm_data.py            # shows counts, asks for YES
    python scripts/reset_farm_data.py --yes      # no question asked
    python scripts/reset_farm_data.py --yes --sqlite
    python scripts/reset_farm_data.py --yes --all-counters   # reset EVERY counter
"""

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.db.mongo import ensure_indexes, get_db  # noqa: E402

COLLECTIONS = ["farms", "cattle", "cattle_images", "disease_predictions"]
UPLOAD_DIR = BACKEND_DIR / "uploads" / "cattle"
SQLITE_FILE = BACKEND_DIR / "vetsight.db"

# A collection whose name contains one of these is treated as an id counter.
COUNTER_COLLECTION_HINTS = ("counter", "sequence", "seq")
# Only counter entries mentioning one of these words are reset (unless --all-counters).
FARM_DATA_WORDS = ("farm", "cattle", "image", "detection", "prediction", "record")


def find_counter_entries(db, all_counters):
    """[(collection, document)] of the id counters that will be reset."""
    found = []

    for name in db.list_collection_names():
        if not any(h in name.lower() for h in COUNTER_COLLECTION_HINTS):
            continue

        for doc in db[name].find({}):
            text = " ".join(
                str(v) for k, v in doc.items() if k == "_id" or isinstance(v, str)
            ).lower()

            if all_counters or any(w in text for w in FARM_DATA_WORDS):
                found.append((name, doc))

    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    parser.add_argument("--all-counters", action="store_true",
                        help="reset every id counter, not only the farm-related ones")
    parser.add_argument("--sqlite", action="store_true", help="also delete the old vetsight.db")
    args = parser.parse_args()

    db = get_db()

    files = [p for p in UPLOAD_DIR.rglob("*") if p.is_file()] if UPLOAD_DIR.exists() else []

    print(f"Database: {settings.DATABASE_NAME}\n")
    print("Will be DELETED:")
    for name in COLLECTIONS:
        print(f"  {name:<22} {db[name].count_documents({})} documents")
    print(f"  uploaded image files   {len(files)} files ({UPLOAD_DIR})")

    counters = find_counter_entries(db, args.all_counters)
    for name, doc in counters:
        print(f"  id counter             {name}: {dict(doc)}")
    if not counters:
        print("  id counter             (none found)")
    if args.sqlite:
        print(f"  old SQLite file        {SQLITE_FILE} ({'found' if SQLITE_FILE.exists() else 'not found'})")
    others = sorted(
        n for n in db.list_collection_names()
        if n not in COLLECTIONS and n not in {c for c, _ in counters}
    )
    print("\nWill NOT be touched:", ", ".join(others) or "-", "\n")

    if not args.yes:
        if input("Type YES to delete this data permanently: ").strip() != "YES":
            print("Cancelled. Nothing was deleted.")
            return

    for name in COLLECTIONS:
        db[name].delete_many({})

    for name, doc in counters:
        db[name].delete_one({"_id": doc["_id"]})

    removed = 0
    for path in files:
        try:
            path.unlink()
            removed += 1
        except OSError as error:
            print("Could not delete", path, error)

    if args.sqlite and SQLITE_FILE.exists():
        try:
            SQLITE_FILE.unlink()
            print("Old SQLite file deleted.")
        except OSError as error:
            print("Could not delete vetsight.db (is a server still running?)", error)

    ensure_indexes()

    print(f"\nDone. Collections emptied, {removed} image files deleted.")
    print("Users are untouched - log in and register new farms as usual.")


if __name__ == "__main__":
    main()