from pydantic import BaseModel
from uuid import UUID
from .base import TimestampMixin


class User(TimestampMixin):
    id: UUID
    external_user_id: str

    class Config:
        orm_mode = True