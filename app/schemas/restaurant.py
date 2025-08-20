from pydantic import BaseModel, HttpUrl, Field, validator
from typing import List, Optional
from uuid import UUID
from .base import TimestampMixin


class RestaurantBase(BaseModel):
    name: str = Field(..., max_length=255, min_length=1)
    description: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    website_url: Optional[HttpUrl] = None
    service_zipcodes: List[str] = []

    @validator('service_zipcodes')
    def validate_zipcodes(cls, v):
        if v:
            for zipcode in v:
                if not zipcode.strip():
                    raise ValueError('Zipcode cannot be empty')
                if len(zipcode.strip()) < 3:
                    raise ValueError('Zipcode must be at least 3 characters')
        return [zipcode.strip() for zipcode in v if zipcode.strip()]


class RestaurantCreate(RestaurantBase):
    pass


class RestaurantUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255, min_length=1)
    description: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    website_url: Optional[HttpUrl] = None
    service_zipcodes: Optional[List[str]] = None

    @validator('service_zipcodes')
    def validate_zipcodes(cls, v):
        if v is not None:
            for zipcode in v:
                if not zipcode.strip():
                    raise ValueError('Zipcode cannot be empty')
                if len(zipcode.strip()) < 3:
                    raise ValueError('Zipcode must be at least 3 characters')
            return [zipcode.strip() for zipcode in v if zipcode.strip()]
        return v


class Restaurant(RestaurantBase, TimestampMixin):
    id: UUID
    logo_url: Optional[HttpUrl] = None
    created_by: UUID

    class Config:
        orm_mode = True


class RestaurantSummary(BaseModel):
    id: UUID
    name: str
    logo_url: Optional[HttpUrl] = None

    class Config:
        orm_mode = True