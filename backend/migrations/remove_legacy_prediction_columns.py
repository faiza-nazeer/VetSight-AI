
import sqlite3
import shutil
from pathlib import Path

DB = Path("vetsight.db")
BACKUP = Path("vetsight_before_cattle_removal.db")

if not BACKUP.exists():
    shutil.copy2(DB, BACKUP)

conn = sqlite3.connect(DB)

try:
    conn.execute("PRAGMA foreign_keys=OFF")
    conn.execute("BEGIN")

    conn.execute("""
        CREATE TABLE disease_predictions_new (
            id INTEGER PRIMARY KEY,
            farm_id INTEGER,
            image_id INTEGER UNIQUE,
            predicted_disease VARCHAR(100) NOT NULL,
            confidence FLOAT NOT NULL,
            prediction_status VARCHAR(50) NOT NULL DEFAULT 'completed',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            age_years FLOAT,
            gender VARCHAR(30),
            weight_kg FLOAT,
            FOREIGN KEY (farm_id) REFERENCES farms(id),
            FOREIGN KEY (image_id) REFERENCES cattle_images(id)
        )
    """)

    conn.execute("""
        INSERT INTO disease_predictions_new (
            id, farm_id, image_id, predicted_disease,
            confidence, prediction_status, created_at,
            age_years, gender, weight_kg
        )
        SELECT
            id, farm_id, image_id, predicted_disease,
            confidence, prediction_status, created_at,
            age_years, gender, weight_kg
        FROM disease_predictions
    """)

    old_count = conn.execute(
        "SELECT COUNT(*) FROM disease_predictions"
    ).fetchone()[0]

    new_count = conn.execute(
        "SELECT COUNT(*) FROM disease_predictions_new"
    ).fetchone()[0]

    if old_count != new_count:
        raise Exception("Record count mismatch!")

    conn.execute("DROP TABLE disease_predictions")
    conn.execute(
        "ALTER TABLE disease_predictions_new RENAME TO disease_predictions"
    )

    conn.execute("""
        CREATE INDEX ix_disease_predictions_farm_id
        ON disease_predictions(farm_id)
    """)

    conn.execute("""
        CREATE INDEX ix_disease_predictions_image_id
        ON disease_predictions(image_id)
    """)

    conn.execute("""
        CREATE INDEX ix_disease_predictions_id
        ON disease_predictions(id)
    """)

    conn.commit()

    print("Migration successful!")
    print("Preserved records:", new_count)

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
