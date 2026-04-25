from datetime import datetime
from typing import List, Optional, Generic, TypeVar
from pydantic import BaseModel, Field, ConfigDict


class RestaurantBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    cuisine: str
    city: str
    rating: float = Field(0.0, ge=0, le=5)
    is_open: bool = True


class RestaurantCreate(RestaurantBase):
    pass


class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    cuisine: Optional[str] = None
    city: Optional[str] = None
    rating: Optional[float] = None
    is_open: Optional[bool] = None


class RestaurantOut(RestaurantBase):
    model_config = ConfigDict(from_attributes=True)
    restaurant_id: int
    created_at: datetime


class MenuItemBase(BaseModel):
    name: str
    category: str
    price: float = Field(..., gt=0)
    is_available: bool = True


class MenuItemCreate(MenuItemBase):
    pass


class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    is_available: Optional[bool] = None


class MenuItemOut(MenuItemBase):
    model_config = ConfigDict(from_attributes=True)
    item_id: int
    restaurant_id: int


class ValidateItemsRequest(BaseModel):
    restaurant_id: int
    items: List[dict]  # [{"item_id": int, "quantity": int}]


class ValidatedLine(BaseModel):
    item_id: int
    name: str
    price: float
    quantity: int
    is_available: bool


class ValidateItemsResponse(BaseModel):
    restaurant_id: int
    restaurant_name: str
    restaurant_city: str
    is_open: bool
    lines: List[ValidatedLine]


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: List[T]
    page: int
    size: int
    total: int
