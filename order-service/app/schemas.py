from datetime import datetime
from typing import List, Optional, Generic, TypeVar, Literal
from pydantic import BaseModel, Field, ConfigDict


PaymentMethod = Literal["CARD", "UPI", "WALLET", "COD"]


class OrderItemIn(BaseModel):
    item_id: int
    quantity: int = Field(..., ge=1, le=5)


class CreateOrderRequest(BaseModel):
    customer_id: int
    restaurant_id: int
    address_id: int
    items: List[OrderItemIn] = Field(..., min_length=1, max_length=20)
    payment_method: PaymentMethod = "CARD"


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_item_id: int
    item_id: int
    item_name: Optional[str] = None
    quantity: int
    price: float


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    order_id: int
    customer_id: int
    restaurant_id: int
    address_id: int
    restaurant_name: Optional[str] = None
    address_city: Optional[str] = None
    order_status: str
    subtotal: float
    tax: float
    delivery_fee: float
    order_total: float
    payment_status: str
    payment_id: Optional[int] = None
    payment_method: Optional[str] = None
    created_at: datetime
    items: List[OrderItemOut]


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: List[T]
    page: int
    size: int
    total: int
