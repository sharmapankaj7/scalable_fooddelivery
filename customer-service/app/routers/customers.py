from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from .. import models, schemas
from ..db import get_db
from ..errors import AppError
from ..pagination import PaginationParams

router = APIRouter(prefix="/v1/customers", tags=["customers"])


@router.post("", response_model=schemas.CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(payload: schemas.CustomerCreate, db: Session = Depends(get_db)):
    if db.query(models.Customer).filter_by(email=payload.email).first():
        raise AppError("EMAIL_EXISTS", f"Email {payload.email} already registered", 409)
    c = models.Customer(**payload.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.get("", response_model=schemas.Page[schemas.CustomerOut])
def list_customers(
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    name: Optional[str] = None,
    email: Optional[str] = None,
):
    q = db.query(models.Customer)
    if name:
        q = q.filter(models.Customer.name.ilike(f"%{name}%"))
    if email:
        q = q.filter(models.Customer.email.ilike(f"%{email}%"))
    total = q.count()
    items = pg.apply(q.order_by(models.Customer.customer_id)).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


@router.get("/{customer_id}", response_model=schemas.CustomerOut)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    c = db.get(models.Customer, customer_id)
    if not c:
        raise AppError("CUSTOMER_NOT_FOUND", f"Customer {customer_id} not found", 404)
    return c


@router.put("/{customer_id}", response_model=schemas.CustomerOut)
def update_customer(customer_id: int, payload: schemas.CustomerUpdate, db: Session = Depends(get_db)):
    c = db.get(models.Customer, customer_id)
    if not c:
        raise AppError("CUSTOMER_NOT_FOUND", f"Customer {customer_id} not found", 404)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/{customer_id}", status_code=204)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    c = db.get(models.Customer, customer_id)
    if not c:
        raise AppError("CUSTOMER_NOT_FOUND", f"Customer {customer_id} not found", 404)
    db.delete(c)
    db.commit()


# ---- Addresses ----
@router.post("/{customer_id}/addresses", response_model=schemas.AddressOut, status_code=201)
def add_address(customer_id: int, payload: schemas.AddressCreate, db: Session = Depends(get_db)):
    if not db.get(models.Customer, customer_id):
        raise AppError("CUSTOMER_NOT_FOUND", f"Customer {customer_id} not found", 404)
    a = models.Address(customer_id=customer_id, **payload.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


@router.get("/{customer_id}/addresses", response_model=schemas.Page[schemas.AddressOut])
def list_addresses(
    customer_id: int,
    db: Session = Depends(get_db),
    pg: PaginationParams = Depends(),
    city: Optional[str] = None,
):
    if not db.get(models.Customer, customer_id):
        raise AppError("CUSTOMER_NOT_FOUND", f"Customer {customer_id} not found", 404)
    q = db.query(models.Address).filter(models.Address.customer_id == customer_id)
    if city:
        q = q.filter(models.Address.city.ilike(f"%{city}%"))
    total = q.count()
    items = pg.apply(q.order_by(models.Address.address_id)).all()
    return {"items": items, "page": pg.page, "size": pg.size, "total": total}


address_router = APIRouter(prefix="/v1/addresses", tags=["addresses"])


@address_router.get("/{address_id}", response_model=schemas.AddressOut)
def get_address(address_id: int, db: Session = Depends(get_db)):
    a = db.get(models.Address, address_id)
    if not a:
        raise AppError("ADDRESS_NOT_FOUND", f"Address {address_id} not found", 404)
    return a


@address_router.put("/{address_id}", response_model=schemas.AddressOut)
def update_address(address_id: int, payload: schemas.AddressUpdate, db: Session = Depends(get_db)):
    a = db.get(models.Address, address_id)
    if not a:
        raise AppError("ADDRESS_NOT_FOUND", f"Address {address_id} not found", 404)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(a, k, v)
    db.commit()
    db.refresh(a)
    return a


@address_router.delete("/{address_id}", status_code=204)
def delete_address(address_id: int, db: Session = Depends(get_db)):
    a = db.get(models.Address, address_id)
    if not a:
        raise AppError("ADDRESS_NOT_FOUND", f"Address {address_id} not found", 404)
    db.delete(a)
    db.commit()
