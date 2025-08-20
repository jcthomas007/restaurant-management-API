from pydantic import BaseModel, HttpUrl, Field, validator
from typing import List, Optional, Dict, Any, TYPE_CHECKING
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from enum import Enum
from .base import TimestampMixin

if TYPE_CHECKING:
    from .allergen import Allergen


class MenuVersionStatus(str, Enum):
    LIVE = "Live"
    WORKING = "Working"
    ARCHIVED = "Archived"


class MenuVersionBase(BaseModel):
    version_name: str = Field(..., max_length=100, min_length=1)


class MenuVersionCreate(MenuVersionBase):
    pass


class MenuVersionUpdate(BaseModel):
    version_name: Optional[str] = Field(None, max_length=100, min_length=1)


class MenuVersion(MenuVersionBase, TimestampMixin):
    id: UUID
    restaurant_id: UUID
    status: MenuVersionStatus
    created_by: UUID
    published_at: Optional[datetime] = None

    class Config:
        orm_mode = True


class CategoryBase(BaseModel):
    name: str = Field(..., max_length=100, min_length=1)
    description: Optional[str] = None
    is_active: bool = True


class CategoryCreate(CategoryBase):
    sort_order: int = Field(0, ge=0)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100, min_length=1)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = Field(None, ge=0)


class MenuCategory(CategoryBase, TimestampMixin):
    id: UUID
    menu_version_id: UUID
    sort_order: int

    class Config:
        orm_mode = True


class MenuItemBase(BaseModel):
    name: str = Field(..., max_length=255, min_length=1)
    description: Optional[str] = None
    price: Decimal = Field(..., gt=0)
    is_available: bool = True
    ingredients: List[str] = []
    custom_allergen_info: Optional[str] = None
    nutritional_info: Optional[Dict[str, Any]] = None

    @validator('price')
    def validate_price(cls, v):
        if v <= 0:
            raise ValueError('Price must be greater than 0')
        return v


class MenuItemCreate(MenuItemBase):
    sort_order: int = Field(0, ge=0)


class MenuItemUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255, min_length=1)
    description: Optional[str] = None
    price: Optional[Decimal] = Field(None, gt=0)
    is_available: Optional[bool] = None
    ingredients: Optional[List[str]] = None
    custom_allergen_info: Optional[str] = None
    nutritional_info: Optional[Dict[str, Any]] = None
    sort_order: Optional[int] = Field(None, ge=0)

    @validator('price')
    def validate_price(cls, v):
        if v is not None and v <= 0:
            raise ValueError('Price must be greater than 0')
        return v


class MenuItem(MenuItemBase, TimestampMixin):
    id: UUID
    category_id: UUID
    image_url: Optional[HttpUrl] = None
    sort_order: int

    class Config:
        orm_mode = True


class MenuItemDetail(MenuItem):
    allergens: List['Allergen'] = []

    class Config:
        orm_mode = True


class MenuVersionDetail(MenuVersion):
    categories: List[MenuCategory] = []

    class Config:
        orm_mode = True


class CategoryReorder(BaseModel):
    id: UUID
    sort_order: int = Field(..., ge=0)


class ItemReorder(BaseModel):
    id: UUID
    sort_order: int = Field(..., ge=0)


from .allergen import Allergen
MenuItemDetail.update_forward_refs()