"""Seed restaurant.db from OFD CSVs."""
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


def to_bool(s): return str(s).strip().lower() in ("true", "1", "yes")


def main():
    init_db()
    db = SessionLocal()
    try:
        if db.query(models.Restaurant).count() > 0:
            print("[restaurant-service] DB already seeded — skipping"); return
        with open(DATASET_DIR / "ofd_restaurants.csv", newline="") as f:
            for row in csv.DictReader(f):
                db.add(models.Restaurant(
                    restaurant_id=int(row["restaurant_id"]),
                    name=row["name"], cuisine=row["cuisine"], city=row["city"],
                    rating=float(row["rating"]), is_open=to_bool(row["is_open"]),
                    created_at=parse_dt(row["created_at"]),
                ))
        db.commit()
        with open(DATASET_DIR / "ofd_menu_items.csv", newline="") as f:
            for row in csv.DictReader(f):
                db.add(models.MenuItem(
                    item_id=int(row["item_id"]),
                    restaurant_id=int(row["restaurant_id"]),
                    name=row["name"], category=row["category"],
                    price=float(row["price"]), is_available=to_bool(row["is_available"]),
                ))
        db.commit()
        print(f"[restaurant-service] seeded {db.query(models.Restaurant).count()} restaurants, "
              f"{db.query(models.MenuItem).count()} menu items")
    finally:
        db.close()


if __name__ == "__main__":
    main()
