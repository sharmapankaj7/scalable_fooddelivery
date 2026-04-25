from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship
from .db import Base


class Order(Base):
    __tablename__ = "orders"
    order_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    customer_id = Column(Integer, nullable=False, index=True)
    restaurant_id = Column(Integer, nullable=False, index=True)
    address_id = Column(Integer, nullable=False)
    # snapshots — avoid cross-DB joins
    restaurant_name = Column(String(160), nullable=True)
    address_city = Column(String(80), nullable=True)
    order_status = Column(String(24), nullable=False, default="PENDING")
    # PENDING|CONFIRMED|CANCELLED|DELIVERED|PAYMENT_FAILED
    subtotal = Column(Float, nullable=False, default=0)
    tax = Column(Float, nullable=False, default=0)
    delivery_fee = Column(Float, nullable=False, default=0)
    order_total = Column(Float, nullable=False, default=0)
    payment_status = Column(String(20), nullable=False, default="PENDING")
    payment_id = Column(Integer, nullable=True)
    payment_method = Column(String(20), nullable=True)
    idempotency_key = Column(String(80), nullable=True, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    items = relationship("OrderItem", back_populates="order", cascade="all,delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    order_item_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.order_id", ondelete="CASCADE"), nullable=False)
    item_id = Column(Integer, nullable=False)
    item_name = Column(String(160), nullable=True)  # snapshot
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)  # unit price snapshot
    order = relationship("Order", back_populates="items")
