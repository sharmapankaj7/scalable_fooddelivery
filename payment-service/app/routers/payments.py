import hashlib, json, random, string
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session
from .. import models, schemas
from ..db import get_db
from ..errors import AppError
from ..pagination import PaginationParams
from ..metrics import PAYMENTS_TOTAL, PAYMENTS_FAILED

router = APIRouter(prefix="/v1/payments", tags=["payments"])


def _ref() -> str:
    return "PAY" + datetime.utcnow().strftime("%Y%m%d") + "-" + "".join(
        random.choices(string.ascii_uppercase + string.digits, k=6))


def _hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


@router.post("/charge", response_model=schemas.PaymentOut, status_code=201)
def charge(
    payload: schemas.ChargeRequest,
    db: Session = Depends(get_db),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
):
    if not idempotency_key:
        raise AppError("IDEMPOTENCY_KEY_REQUIRED", "Idempotency-Key header is required for /charge", 400)

    req_hash = _hash(payload.model_dump())
    existing = db.get(models.IdempotencyKey, idempotency_key)
    if existing:
        if existing.request_hash != req_hash:
            raise AppError("IDEMPOTENCY_MISMATCH",
                           "Idempotency-Key reused with different payload", 409)
        return json.loads(existing.response_json)

    # Determine status based on method (business rule)
    if payload.method == "COD":
        status_val = "PENDING"
    else:
        # Simulate: 90% success unless caller forces.
        if payload.simulate:
            status_val = payload.simulate
        else:
            status_val = "SUCCESS" if random.random() < 0.9 else "FAILED"

    p = models.Payment(
        order_id=payload.order_id, amount=payload.amount, method=payload.method,
        status=status_val, reference=_ref(),
    )
    db.add(p); db.commit(); db.refresh(p)

    PAYMENTS_TOTAL.labels(method=payload.method, status=status_val).inc()
    if status_val == "FAILED":
        PAYMENTS_FAILED.labels(method=payload.method).inc()

    out = schemas.PaymentOut.model_validate(p).model_dump(mode="json")
    db.add(models.IdempotencyKey(
        key=idempotency_key, payment_id=p.payment_id,
        request_hash=req_hash, response_json=json.dumps(out),
    ))
    db.commit()
    return out


@router.post("/{payment_id}/capture", response_model=schemas.PaymentOut)
def capture(payment_id: int, db: Session = Depends(get_db)):
    p = db.get(models.Payment, payment_id)
    if not p: raise AppError("PAYMENT_NOT_FOUND", f"Payment {payment_id} not found", 404)
    if p.status != "SUCCESS":
        raise AppError("INVALID_STATE", f"Cannot capture payment in status {p.status}", 409)
    p.status = "CAPTURED"; db.commit(); db.refresh(p); return p


@router.post("/{payment_id}/refund", response_model=schemas.PaymentOut)
def refund(payment_id: int, payload: schemas.RefundRequest, db: Session = Depends(get_db)):
    p = db.get(models.Payment, payment_id)
    if not p: raise AppError("PAYMENT_NOT_FOUND", f"Payment {payment_id} not found", 404)
    if p.status not in ("SUCCESS", "CAPTURED"):
        raise AppError("INVALID_STATE", f"Cannot refund payment in status {p.status}", 409)
    p.status = "REFUNDED"; db.commit(); db.refresh(p); return p


@router.get("", response_model=schemas.Page[schemas.PaymentOut])
def list_payments(
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    order_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    method: Optional[str] = None,
):
    q = db.query(models.Payment)
    if order_id is not None: q = q.filter(models.Payment.order_id == order_id)
    if status_filter: q = q.filter(models.Payment.status == status_filter)
    if method: q = q.filter(models.Payment.method == method)
    total = q.count()
    items = pg.apply(q.order_by(models.Payment.payment_id.desc())).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@router.get("/{payment_id}", response_model=schemas.PaymentOut)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    p = db.get(models.Payment, payment_id)
    if not p: raise AppError("PAYMENT_NOT_FOUND", f"Payment {payment_id} not found", 404)
    return p
