"""Create the first admin account.

Run from the backend root folder (with the venv active):
    python -m scripts.create_admin
"""

import re
from getpass import getpass

from app.core.security import hash_password
from app.db.mongodb import close_mongodb_connection, connect_to_mongodb, get_database
from app.models.user import new_user_document
from app.utils.districts import DEFAULT_REGION

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def main() -> None:
    print("=== Create VetSight AI admin account ===")
    name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    if not name or not EMAIL_RE.match(email):
        print("Error: a name and a valid email are required.")
        return

    password = getpass("Password (min 8 characters, hidden while typing): ")
    if len(password) < 8:
        print("Error: the password must be at least 8 characters.")
        return
    if password != getpass("Repeat password: "):
        print("Error: the two passwords do not match.")
        return

    connect_to_mongodb()
    try:
        db = get_database()
        if db.users.find_one({"email": email}, {"_id": 1}):
            print(f"Error: a user with the email {email} already exists.")
            return
        admin = new_user_document(
            role="admin",
            name=name,
            email=email,
            phone="",
            password_hash=hash_password(password),
            region=DEFAULT_REGION,
            status="active",
        )
        db.users.insert_one(admin)
        print(f"Done. Admin account created for {email}. You can log in now.")
    finally:
        close_mongodb_connection()


if __name__ == "__main__":
    main()
