from datetime import datetime
from typing import List, Optional, Generic, TypeVar, Literal
from pydantic import BaseModel, Field, ConfigDict


PaymentMethod = Literal["CARD", "UPI", "WALLET", "COD"]
PaymentStatus = Literal["PENDING", "SUCCESS", "FAILED", "CAPTURED", "REFUNDED"]


class ChargeRequest(BaseModel):
    order_id: int
    amount: float = Field(..., gt=0)
    method: PaymentMethod
    # COD always PENDING; for others server simulates SUCCESS/FAILED.
    simulate: Optional[Literal["SUCCESS", "FAILED"]] = None


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    payment_id: int
    order_id: int
    amount: float
    method: PaymentMethod
    status: PaymentStatus
    reference: str
    created_at: datetime


class RefundRequest(BaseModel):
    reason: Optional[str] = None


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: List[T]
    page: int
    size: int
    total: int
