from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float
from .db import Base


class Payment(Base):
    __tablename__ = "payments"
    payment_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_id = Column(Integer, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    method = Column(String(20), nullable=False)   # CARD, UPI, WALLET, COD
    status = Column(String(20), nullable=False)   # PENDING, SUCCESS, FAILED, REFUNDED, CAPTURED
    reference = Column(String(64), nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    key = Column(String(80), primary_key=True)
    payment_id = Column(Integer, nullable=True)
    request_hash = Column(String(64), nullable=False)
    response_json = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
