"""Order Service router — orchestrates Restaurant + Customer + Payment + Delivery."""
import logging
import time
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session
from .. import models, schemas
from ..db import get_db
from ..errors import AppError
from ..pagination import PaginationParams
from ..config import settings
from .. import http_client
from ..metrics import ORDERS_PLACED, DELIVERY_ASSIGN_LATENCY

log = logging.getLogger("order")
router = APIRouter(prefix="/v1/orders", tags=["orders"])


def _round(v: float) -> float:
    return round(v + 1e-9, 2)


def _calc_totals(lines):
    subtotal = sum(l["price"] * l["quantity"] for l in lines)
    tax = subtotal * settings.TAX_RATE
    delivery_fee = settings.DELIVERY_FEE
    total = subtotal + tax + delivery_fee
    return _round(subtotal), _round(tax), _round(delivery_fee), _round(total)


@router.post("", response_model=schemas.OrderOut, status_code=201)
def create_order(
    payload: schemas.CreateOrderRequest,
    db: Session = Depends(get_db),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    # ----- Validate quantities/limits (defence in depth, schema also enforces) -----
    if len(payload.items) > settings.MAX_ITEMS_PER_ORDER:
        raise AppError("TOO_MANY_ITEMS",
                       f"Max {settings.MAX_ITEMS_PER_ORDER} items per order", 400)
    if any(i.quantity > settings.MAX_QTY_PER_ITEM for i in payload.items):
        raise AppError("QTY_EXCEEDED",
                       f"Each item quantity must be ≤ {settings.MAX_QTY_PER_ITEM}", 400)

    # ----- Idempotency on order placement -----
    if idempotency_key:
        existing = db.query(models.Order).filter_by(idempotency_key=idempotency_key).first()
        if existing:
            return existing

    # ----- 1. Resolve customer address (Customer Service) -----
    addr_resp = http_client.get(f"{settings.CUSTOMER_SERVICE_URL}/v1/addresses/{payload.address_id}")
    if addr_resp.status_code == 404:
        raise AppError("ADDRESS_NOT_FOUND", f"Address {payload.address_id} not found", 404)
    if addr_resp.status_code >= 400:
        raise AppError("UPSTREAM_ERROR", f"Customer service error: {addr_resp.text}", 502)
    address = addr_resp.json()
    if address["customer_id"] != payload.customer_id:
        raise AppError("ADDRESS_OWNERSHIP", "Address does not belong to the customer", 400)

    # ----- 2. Validate items + restaurant (Restaurant Service) -----
    val_resp = http_client.post(
        f"{settings.RESTAURANT_SERVICE_URL}/v1/internal/validate-items",
        json={
            "restaurant_id": payload.restaurant_id,
            "items": [i.model_dump() for i in payload.items],
        },
    )
    if val_resp.status_code == 404:
        raise AppError("RESTAURANT_OR_ITEM_NOT_FOUND", val_resp.text, 404)
    if val_resp.status_code >= 400:
        raise AppError("UPSTREAM_ERROR", f"Restaurant service error: {val_resp.text}", 502)
    rv = val_resp.json()

    if not rv["is_open"]:
        raise AppError("RESTAURANT_CLOSED",
                       f"Restaurant {payload.restaurant_id} is closed", 409)
    unavailable = [l["item_id"] for l in rv["lines"] if not l["is_available"]]
    if unavailable:
        raise AppError("ITEMS_UNAVAILABLE",
                       f"Items unavailable: {unavailable}", 409)
    if rv["restaurant_city"].strip().lower() != address["city"].strip().lower():
        raise AppError("CITY_MISMATCH",
                       f"Delivery city '{address['city']}' must match restaurant city '{rv['restaurant_city']}'",
                       400)

    subtotal, tax, fee, total = _calc_totals(rv["lines"])

    # ----- 3. Persist order in PENDING -----
    order = models.Order(
        customer_id=payload.customer_id,
        restaurant_id=payload.restaurant_id,
        address_id=payload.address_id,
        restaurant_name=rv["restaurant_name"],
        address_city=address["city"],
        order_status="PENDING",
        subtotal=subtotal, tax=tax, delivery_fee=fee, order_total=total,
        payment_status="PENDING",
        payment_method=payload.payment_method,
        idempotency_key=idempotency_key,
    )
    db.add(order); db.flush()
    for line in rv["lines"]:
        db.add(models.OrderItem(
            order_id=order.order_id, item_id=line["item_id"],
            item_name=line["name"], quantity=line["quantity"], price=line["price"],
        ))
    db.commit(); db.refresh(order)

    # ----- 4. Charge Payment Service -----
    pay_key = idempotency_key or str(uuid.uuid4())
    pay_resp = http_client.post(
        f"{settings.PAYMENT_SERVICE_URL}/v1/payments/charge",
        json={
            "order_id": order.order_id,
            "amount": order.order_total,
            "method": payload.payment_method,
        },
        headers={"Idempotency-Key": f"order-{order.order_id}-{pay_key}"},
    )
    if pay_resp.status_code >= 400:
        order.order_status = "PAYMENT_FAILED"
        order.payment_status = "FAILED"
        db.commit(); db.refresh(order)
        raise AppError("PAYMENT_ERROR", f"Payment failed: {pay_resp.text}", 502)
    payment = pay_resp.json()
    order.payment_id = payment["payment_id"]
    order.payment_status = payment["status"]

    if payment["status"] in ("SUCCESS", "PENDING"):  # PENDING for COD
        order.order_status = "CONFIRMED"
    else:
        order.order_status = "CANCELLED"
        db.commit(); db.refresh(order)
        ORDERS_PLACED.labels(status="CANCELLED").inc()
        return order

    db.commit(); db.refresh(order)
    ORDERS_PLACED.labels(status="CONFIRMED").inc()

    # ----- 5. Assign delivery (best-effort) -----
    try:
        t0 = time.time()
        http_client.post(
            f"{settings.DELIVERY_SERVICE_URL}/v1/deliveries/assign",
            json={"order_id": order.order_id},
        )
        DELIVERY_ASSIGN_LATENCY.observe((time.time() - t0) * 1000)
    except AppError as e:
        log.warning(f"delivery assignment failed for order {order.order_id}: {e.message}")

    return order


@router.get("", response_model=schemas.Page[schemas.OrderOut])
def list_orders(
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    customer_id: Optional[int] = None,
    restaurant_id: Optional[int] = None,
    order_status: Optional[str] = None,
):
    q = db.query(models.Order)
    if customer_id is not None: q = q.filter(models.Order.customer_id == customer_id)
    if restaurant_id is not None: q = q.filter(models.Order.restaurant_id == restaurant_id)
    if order_status: q = q.filter(models.Order.order_status == order_status)
    total = q.count()
    items = pg.apply(q.order_by(models.Order.order_id.desc())).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@router.get("/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    o = db.get(models.Order, order_id)
    if not o: raise AppError("ORDER_NOT_FOUND", f"Order {order_id} not found", 404)
    return o


@router.post("/{order_id}/cancel", response_model=schemas.OrderOut)
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    o = db.get(models.Order, order_id)
    if not o: raise AppError("ORDER_NOT_FOUND", f"Order {order_id} not found", 404)
    if o.order_status in ("CANCELLED", "DELIVERED"):
        raise AppError("INVALID_STATE", f"Order is already {o.order_status}", 409)
    # best-effort refund if payment was charged
    if o.payment_id and o.payment_status in ("SUCCESS", "CAPTURED"):
        try:
            http_client.post(
                f"{settings.PAYMENT_SERVICE_URL}/v1/payments/{o.payment_id}/refund",
                json={"reason": "order cancelled"},
            )
            o.payment_status = "REFUNDED"
        except AppError:
            pass
    o.order_status = "CANCELLED"
    db.commit(); db.refresh(o)
    return o
