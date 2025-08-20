from sqlalchemy import Column, String, TIMESTAMP, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class BulkOperation(Base):
    __tablename__ = "bulk_operations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id = Column(UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True)
    operation_type = Column(String(50), nullable=False)
    file_format = Column(String(10), nullable=False)
    status = Column(String(20), nullable=False, default="processing")
    file_url = Column(String(500))
    results = Column(JSONB)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    completed_at = Column(TIMESTAMP(timezone=True))
    
    restaurant = relationship("Restaurant", back_populates="bulk_operations")
    creator = relationship("User", back_populates="bulk_operations")