from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from .base import TimestampMixin


class Allergen(TimestampMixin):
    id: UUID
    name: str
    description: Optional[str] = None
    is_active: bool = True

    class Config:
        orm_mode = True


class AllergenUpdate(BaseModel):
    allergen_ids: List[UUID] = []
    custom_allergen_info: Optional[str] = None