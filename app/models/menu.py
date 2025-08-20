from sqlalchemy import Column, String, Text, Integer, Boolean, TIMESTAMP, ForeignKey, DECIMAL, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class MenuVersion(Base):
    __tablename__ = "menu_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id = Column(UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True)
    version_name = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    published_at = Column(TIMESTAMP(timezone=True))
    
    __table_args__ = (
        CheckConstraint("status IN ('Live', 'Working', 'Archived')", name="check_menu_version_status"),
    )
    
    restaurant = relationship("Restaurant", back_populates="menu_versions")
    creator = relationship("User", back_populates="created_menu_versions")
    categories = relationship("MenuCategory", back_populates="menu_version", cascade="all, delete-orphan")


class MenuCategory(Base):
    __tablename__ = "menu_categories"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    menu_version_id = Column(UUID(as_uuid=True), ForeignKey("menu_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    sort_order = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    menu_version = relationship("MenuVersion", back_populates="categories")
    items = relationship("MenuItem", back_populates="category", cascade="all, delete-orphan")


class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category_id = Column(UUID(as_uuid=True), ForeignKey("menu_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    price = Column(DECIMAL(10, 2), nullable=False)
    image_url = Column(String(500))
    is_available = Column(Boolean, default=True)
    ingredients = Column(ARRAY(String))
    custom_allergen_info = Column(Text)
    nutritional_info = Column(JSONB)
    sort_order = Column(Integer, default=0)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now())
    
    category = relationship("MenuCategory", back_populates="items")
    allergens = relationship("MenuItemAllergen", back_populates="menu_item", cascade="all, delete-orphan")


class MenuItemAllergen(Base):
    __tablename__ = "menu_item_allergens"

    menu_item_id = Column(UUID(as_uuid=True), ForeignKey("menu_items.id", ondelete="CASCADE"), primary_key=True)
    allergen_id = Column(UUID(as_uuid=True), ForeignKey("allergens.id"), primary_key=True)
    
    menu_item = relationship("MenuItem", back_populates="allergens")
    allergen = relationship("Allergen", back_populates="menu_items")