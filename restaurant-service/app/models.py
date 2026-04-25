from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from .db import Base


class Restaurant(Base):
    __tablename__ = "restaurants"
    restaurant_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(160), nullable=False)
    cuisine = Column(String(80), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    rating = Column(Float, default=0.0)
    is_open = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    items = relationship("MenuItem", back_populates="restaurant", cascade="all,delete-orphan")


class MenuItem(Base):
    __tablename__ = "menu_items"
    item_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.restaurant_id", ondelete="CASCADE"),
                           nullable=False, index=True)
    name = Column(String(160), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    price = Column(Float, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False, index=True)
    restaurant = relationship("Restaurant", back_populates="items")
