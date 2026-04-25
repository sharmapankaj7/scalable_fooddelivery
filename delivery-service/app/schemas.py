from datetime import datetime
from typing import List, Optional, Generic, TypeVar, Literal
from pydantic import BaseModel, ConfigDict


DeliveryStatus = Literal["ASSIGNED", "PICKED", "DELIVERED", "CANCELLED"]


class DriverBase(BaseModel):
    name: str
    phone: str
    vehicle_type: str
    is_active: bool = True


class DriverCreate(DriverBase): pass


class DriverOut(DriverBase):
    model_config = ConfigDict(from_attributes=True)
    driver_id: int


class AssignRequest(BaseModel):
    order_id: int


class StatusUpdate(BaseModel):
    status: DeliveryStatus


class DeliveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    delivery_id: int
    order_id: int
    driver_id: int
    status: DeliveryStatus
    assigned_at: datetime
    picked_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: List[T]
    page: int
    size: int
    total: int
