from pydantic import BaseModel, HttpUrl
from typing import List, Any, Generic, TypeVar
from datetime import datetime
from enum import Enum

T = TypeVar('T')


class TimestampMixin(BaseModel):
    created_at: datetime
    updated_at: datetime


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    limit: int
    total_pages: int

    @classmethod
    def create(cls, items: List[T], total: int, page: int, limit: int):
        total_pages = (total + limit - 1) // limit
        return cls(
            items=items,
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages
        )


class ImageUploadResponse(BaseModel):
    url: HttpUrl
    message: str = "Image uploaded successfully"