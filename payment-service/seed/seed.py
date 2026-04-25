"""Seed payment.db from OFD payments CSV (historical payments)."""
import csv, os, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.db import SessionLocal, init_db  # noqa
from app import models  # noqa

DATASET_DIR = Path(os.getenv("OFD_DATASET_DIR",
                              Path(__file__).resolve().parents[4] / "ofd_Dataset"))


def parse_dt(s):
    try: return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
    except Exception: return datetime.utcnow()


def main():
    init_db()
    db = SessionLocal()
    try:
        if db.query(models.Payment).count() > 0:
            print("[payment-service] DB already seeded — skipping"); return
        with open(DATASET_DIR / "ofd_payments.csv", newline="") as f:
            for row in csv.DictReader(f):
                db.add(models.Payment(
                    payment_id=int(row["payment_id"]),
                    order_id=int(row["order_id"]),
                    amount=float(row["amount"]),
                    method=row["method"], status=row["status"],
                    reference=row["reference"],
                    created_at=parse_dt(row["created_at"]),
                ))
        db.commit()
        print(f"[payment-service] seeded {db.query(models.Payment).count()} payments")
    finally:
        db.close()


if __name__ == "__main__":
    main()
