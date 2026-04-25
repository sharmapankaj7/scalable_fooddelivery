"""Seed order.db from OFD CSVs (historical orders + items)."""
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
        if db.query(models.Order).count() > 0:
            print("[order-service] DB already seeded — skipping"); return
        with open(DATASET_DIR / "ofd_orders.csv", newline="") as f:
            for row in csv.DictReader(f):
                total = float(row["order_total"])
                # rough split: derive tax & fee for historical seed (best-effort)
                fee = 30.0
                subtotal = max(0.0, (total - fee) / 1.05)
                tax = total - fee - subtotal
                db.add(models.Order(
                    order_id=int(row["order_id"]),
                    customer_id=int(row["customer_id"]),
                    restaurant_id=int(row["restaurant_id"]),
                    address_id=int(row["address_id"]),
                    order_status=row["order_status"],
                    subtotal=round(subtotal, 2), tax=round(tax, 2),
                    delivery_fee=fee, order_total=total,
                    payment_status=row["payment_status"],
                    created_at=parse_dt(row["created_at"]),
                ))
        db.commit()
        with open(DATASET_DIR / "ofd_order_items.csv", newline="") as f:
            for row in csv.DictReader(f):
                db.add(models.OrderItem(
                    order_item_id=int(row["order_item_id"]),
                    order_id=int(row["order_id"]),
                    item_id=int(row["item_id"]),
                    quantity=int(row["quantity"]),
                    price=float(row["price"]),
                ))
        db.commit()
        print(f"[order-service] seeded {db.query(models.Order).count()} orders, "
              f"{db.query(models.OrderItem).count()} items")
    finally:
        db.close()


if __name__ == "__main__":
    main()
