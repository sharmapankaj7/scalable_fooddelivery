from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from .. import models, schemas
from ..db import get_db
from ..errors import AppError
from ..pagination import PaginationParams

router = APIRouter(prefix="/v1/restaurants", tags=["restaurants"])


@router.post("", response_model=schemas.RestaurantOut, status_code=201)
def create_restaurant(payload: schemas.RestaurantCreate, db: Session = Depends(get_db)):
    r = models.Restaurant(**payload.model_dump())
    db.add(r); db.commit(); db.refresh(r)
    return r


@router.get("", response_model=schemas.Page[schemas.RestaurantOut])
def list_restaurants(
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    is_open: Optional[bool] = None,
    name: Optional[str] = None,
):
    q = db.query(models.Restaurant)
    if city: q = q.filter(models.Restaurant.city.ilike(f"%{city}%"))
    if cuisine: q = q.filter(models.Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if is_open is not None: q = q.filter(models.Restaurant.is_open == is_open)
    if name: q = q.filter(models.Restaurant.name.ilike(f"%{name}%"))
    total = q.count()
    items = pg.apply(q.order_by(models.Restaurant.restaurant_id)).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@router.get("/{restaurant_id}", response_model=schemas.RestaurantOut)
def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    r = db.get(models.Restaurant, restaurant_id)
    if not r: raise AppError("RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} not found", 404)
    return r


@router.put("/{restaurant_id}", response_model=schemas.RestaurantOut)
def update_restaurant(restaurant_id: int, payload: schemas.RestaurantUpdate, db: Session = Depends(get_db)):
    r = db.get(models.Restaurant, restaurant_id)
    if not r: raise AppError("RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} not found", 404)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(r, k, v)
    db.commit(); db.refresh(r)
    return r


@router.delete("/{restaurant_id}", status_code=204)
def delete_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    r = db.get(models.Restaurant, restaurant_id)
    if not r: raise AppError("RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} not found", 404)
    db.delete(r); db.commit()


# ---- Menu ----
@router.get("/{restaurant_id}/menu", response_model=schemas.Page[schemas.MenuItemOut])
def list_menu(
    restaurant_id: int,
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    category: Optional[str] = None,
    is_available: Optional[bool] = None,
):
    if not db.get(models.Restaurant, restaurant_id):
        raise AppError("RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} not found", 404)
    q = db.query(models.MenuItem).filter(models.MenuItem.restaurant_id == restaurant_id)
    if category: q = q.filter(models.MenuItem.category.ilike(f"%{category}%"))
    if is_available is not None: q = q.filter(models.MenuItem.is_available == is_available)
    total = q.count()
    items = pg.apply(q.order_by(models.MenuItem.item_id)).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@router.post("/{restaurant_id}/menu", response_model=schemas.MenuItemOut, status_code=201)
def add_menu_item(restaurant_id: int, payload: schemas.MenuItemCreate, db: Session = Depends(get_db)):
    if not db.get(models.Restaurant, restaurant_id):
        raise AppError("RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} not found", 404)
    m = models.MenuItem(restaurant_id=restaurant_id, **payload.model_dump())
    db.add(m); db.commit(); db.refresh(m)
    return m


menu_router = APIRouter(prefix="/v1/menu-items", tags=["menu-items"])


@menu_router.get("/{item_id}", response_model=schemas.MenuItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    m = db.get(models.MenuItem, item_id)
    if not m: raise AppError("ITEM_NOT_FOUND", f"Item {item_id} not found", 404)
    return m


@menu_router.patch("/{item_id}", response_model=schemas.MenuItemOut)
def patch_item(item_id: int, payload: schemas.MenuItemUpdate, db: Session = Depends(get_db)):
    m = db.get(models.MenuItem, item_id)
    if not m: raise AppError("ITEM_NOT_FOUND", f"Item {item_id} not found", 404)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    db.commit(); db.refresh(m)
    return m


@menu_router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    m = db.get(models.MenuItem, item_id)
    if not m: raise AppError("ITEM_NOT_FOUND", f"Item {item_id} not found", 404)
    db.delete(m); db.commit()


# ---- Internal: validate items for an order ----
internal_router = APIRouter(prefix="/v1/internal", tags=["internal"])


@internal_router.post("/validate-items", response_model=schemas.ValidateItemsResponse)
def validate_items(payload: schemas.ValidateItemsRequest, db: Session = Depends(get_db)):
    r = db.get(models.Restaurant, payload.restaurant_id)
    if not r:
        raise AppError("RESTAURANT_NOT_FOUND", f"Restaurant {payload.restaurant_id} not found", 404)
    lines = []
    for raw in payload.items:
        item_id = int(raw["item_id"]); qty = int(raw["quantity"])
        m = db.get(models.MenuItem, item_id)
        if not m or m.restaurant_id != r.restaurant_id:
            raise AppError("ITEM_NOT_FOUND", f"Item {item_id} not in restaurant {r.restaurant_id}", 404)
        lines.append(schemas.ValidatedLine(
            item_id=m.item_id, name=m.name, price=m.price, quantity=qty, is_available=m.is_available,
        ))
    return schemas.ValidateItemsResponse(
        restaurant_id=r.restaurant_id, restaurant_name=r.name,
        restaurant_city=r.city, is_open=r.is_open, lines=lines,
    )
