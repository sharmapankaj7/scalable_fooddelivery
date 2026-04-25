from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from .db import Base


class Driver(Base):
    __tablename__ = "drivers"
    driver_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(120), nullable=False)
    phone = Column(String(20), nullable=False)
    vehicle_type = Column(String(20), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)


class Delivery(Base):
    __tablename__ = "deliveries"
    delivery_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_id = Column(Integer, nullable=False, unique=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.driver_id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="ASSIGNED")  # ASSIGNED|PICKED|DELIVERED|CANCELLED
    assigned_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    picked_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    driver = relationship("Driver")
