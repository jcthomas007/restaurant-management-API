from sqlalchemy import Column, String, Text, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    logo_url = Column(String(500))
    service_zipcodes = Column(ARRAY(String))
    phone = Column(String(20))
    email = Column(String(255))
    website_url = Column(String(500))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    creator = relationship("User", back_populates="created_restaurants")
    user_access = relationship("UserRestaurantAccess", back_populates="restaurant")
    menu_versions = relationship("MenuVersion", back_populates="restaurant")
    bulk_operations = relationship("BulkOperation", back_populates="restaurant")


class UserRestaurantAccess(Base):
    __tablename__ = "user_restaurant_access"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True)
    restaurant_id = Column(UUID(as_uuid=True), ForeignKey("restaurants.id"), primary_key=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="restaurants")
    restaurant = relationship("Restaurant", back_populates="user_access")