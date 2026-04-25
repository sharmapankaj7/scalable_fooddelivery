"""Seed customer.db from OFD CSVs (customers, addresses)."""
import csv
import os
import sys
from datetime import datetime
from pathlib import Path

# allow running as `python -m seed.seed` from service root
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import SessionLocal, init_db, engine  # noqa: E402
from app import models  # noqa: E402

DATASET_DIR = Path(
    os.getenv(
        "OFD_DATASET_DIR",
        Path(__file__).resolve().parents[4] / "ofd_Dataset",
    )
)


def parse_dt(s: str) -> datetime:
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return datetime.utcnow()


def main():
    init_db()
    db = SessionLocal()
    try:
        if db.query(models.Customer).count() > 0:
            print("[customer-service] DB already seeded — skipping")
            return

        with open(DATASET_DIR / "ofd_customers.csv", newline="") as f:
            for row in csv.DictReader(f):
                db.add(models.Customer(
                    customer_id=int(row["customer_id"]),
                    name=row["name"], email=row["email"], phone=row["phone"],
                    created_at=parse_dt(row["created_at"]),
                ))
        db.commit()

        with open(DATASET_DIR / "ofd_addresses.csv", newline="") as f:
            for row in csv.DictReader(f):
                db.add(models.Address(
                    address_id=int(row["address_id"]),
                    customer_id=int(row["customer_id"]),
                    line1=row["line1"], area=row["area"], city=row["city"],
                    pincode=row["pincode"],
                    created_at=parse_dt(row["created_at"]),
                ))
        db.commit()
        print(f"[customer-service] seeded {db.query(models.Customer).count()} customers, "
              f"{db.query(models.Address).count()} addresses")
    finally:
        db.close()


if __name__ == "__main__":
    main()
