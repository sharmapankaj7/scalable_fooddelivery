from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from .. import models, schemas
from ..db import get_db
from ..errors import AppError
from ..pagination import PaginationParams

drivers_router = APIRouter(prefix="/v1/drivers", tags=["drivers"])


@drivers_router.post("", response_model=schemas.DriverOut, status_code=201)
def create_driver(payload: schemas.DriverCreate, db: Session = Depends(get_db)):
    d = models.Driver(**payload.model_dump())
    db.add(d); db.commit(); db.refresh(d); return d


@drivers_router.get("", response_model=schemas.Page[schemas.DriverOut])
def list_drivers(
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    is_active: Optional[bool] = None,
    vehicle_type: Optional[str] = None,
):
    q = db.query(models.Driver)
    if is_active is not None: q = q.filter(models.Driver.is_active == is_active)
    if vehicle_type: q = q.filter(models.Driver.vehicle_type == vehicle_type)
    total = q.count()
    items = pg.apply(q.order_by(models.Driver.driver_id)).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@drivers_router.get("/{driver_id}", response_model=schemas.DriverOut)
def get_driver(driver_id: int, db: Session = Depends(get_db)):
    d = db.get(models.Driver, driver_id)
    if not d: raise AppError("DRIVER_NOT_FOUND", f"Driver {driver_id} not found", 404)
    return d


# ---- Deliveries ----
deliveries_router = APIRouter(prefix="/v1/deliveries", tags=["deliveries"])


@deliveries_router.post("/assign", response_model=schemas.DeliveryOut, status_code=201)
def assign(payload: schemas.AssignRequest, db: Session = Depends(get_db)):
    existing = db.query(models.Delivery).filter_by(order_id=payload.order_id).first()
    if existing:
        return existing  # idempotent
    # naive driver picking — least busy active driver
    busy_subq = db.query(models.Delivery.driver_id).filter(
        models.Delivery.status.in_(["ASSIGNED", "PICKED"])).subquery()
    driver = (db.query(models.Driver)
              .filter(models.Driver.is_active == True)
              .filter(~models.Driver.driver_id.in_(busy_subq))
              .order_by(models.Driver.driver_id).first())
    if not driver:
        # fallback: any active driver
        driver = db.query(models.Driver).filter_by(is_active=True).order_by(models.Driver.driver_id).first()
    if not driver:
        raise AppError("NO_DRIVERS_AVAILABLE", "No active drivers available", 503)
    d = models.Delivery(order_id=payload.order_id, driver_id=driver.driver_id, status="ASSIGNED")
    db.add(d); db.commit(); db.refresh(d); return d


@deliveries_router.get("", response_model=schemas.Page[schemas.DeliveryOut])
def list_deliveries(
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    status_filter: Optional[str] = None,
    driver_id: Optional[int] = None,
):
    q = db.query(models.Delivery)
    if status_filter: q = q.filter(models.Delivery.status == status_filter)
    if driver_id is not None: q = q.filter(models.Delivery.driver_id == driver_id)
    total = q.count()
    items = pg.apply(q.order_by(models.Delivery.delivery_id.desc())).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@deliveries_router.get("/{delivery_id}", response_model=schemas.DeliveryOut)
def get_delivery(delivery_id: int, db: Session = Depends(get_db)):
    d = db.get(models.Delivery, delivery_id)
    if not d: raise AppError("DELIVERY_NOT_FOUND", f"Delivery {delivery_id} not found", 404)
    return d


@deliveries_router.get("/by-order/{order_id}", response_model=schemas.DeliveryOut)
def get_by_order(order_id: int, db: Session = Depends(get_db)):
    d = db.query(models.Delivery).filter_by(order_id=order_id).first()
    if not d: raise AppError("DELIVERY_NOT_FOUND", f"No delivery for order {order_id}", 404)
    return d


VALID_TRANSITIONS = {
    "ASSIGNED": {"PICKED", "CANCELLED"},
    "PICKED": {"DELIVERED", "CANCELLED"},
    "DELIVERED": set(),
    "CANCELLED": set(),
}


@deliveries_router.patch("/{delivery_id}/status", response_model=schemas.DeliveryOut)
def update_status(delivery_id: int, payload: schemas.StatusUpdate, db: Session = Depends(get_db)):
    d = db.get(models.Delivery, delivery_id)
    if not d: raise AppError("DELIVERY_NOT_FOUND", f"Delivery {delivery_id} not found", 404)
    if payload.status not in VALID_TRANSITIONS[d.status]:
        raise AppError("INVALID_TRANSITION",
                       f"Cannot move from {d.status} to {payload.status}", 409)
    d.status = payload.status
    if payload.status == "PICKED": d.picked_at = datetime.utcnow()
    if payload.status == "DELIVERED": d.delivered_at = datetime.utcnow()
    db.commit(); db.refresh(d); return d
