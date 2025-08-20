from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from enum import Enum
from .base import TimestampMixin


class BulkOperationStatus(str, Enum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class BulkOperationCreate(BaseModel):
    format: str  # csv or json
    version_id: Optional[UUID] = None


class BulkOperation(TimestampMixin):
    id: UUID
    restaurant_id: UUID
    operation_type: str
    file_format: str
    status: BulkOperationStatus
    file_url: Optional[HttpUrl] = None
    results: Optional[Dict[str, Any]] = None
    created_by: UUID
    completed_at: Optional[datetime] = None

    class Config:
        orm_mode = True