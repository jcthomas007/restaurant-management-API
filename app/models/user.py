from sqlalchemy import Column, String, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_user_id = Column(String(255), unique=True, nullable=False, index=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    restaurants = relationship("UserRestaurantAccess", back_populates="user")
    created_restaurants = relationship("Restaurant", back_populates="creator")
    created_menu_versions = relationship("MenuVersion", back_populates="creator")
    bulk_operations = relationship("BulkOperation", back_populates="creator")