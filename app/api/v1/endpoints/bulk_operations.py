from fastapi import APIRouter, Depends, status, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.core.auth import get_current_user, verify_restaurant_access, AuthenticatedUser
from app.schemas.bulk_operation import BulkOperation, BulkOperationCreate
from app.schemas.base import PaginatedResponse
from app.services.bulk_operation_service import BulkOperationService
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.post("/restaurants/{restaurant_id}/export", response_model=BulkOperation, status_code=status.HTTP_201_CREATED)
async def export_menu_data(
    restaurant_id: UUID,
    export_data: BulkOperationCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Export menu data"""
    return await BulkOperationService.create_export_operation(
        db, restaurant_id, export_data, current_user.user_id
    )


@router.post("/restaurants/{restaurant_id}/import", response_model=BulkOperation, status_code=status.HTTP_201_CREATED)
async def import_menu_data(
    restaurant_id: UUID,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Import menu data"""
    return await BulkOperationService.create_import_operation(
        db, restaurant_id, file, current_user.user_id
    )


@router.get("/bulk-operations/{operation_id}", response_model=BulkOperation)
async def get_bulk_operation_status(
    operation_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get bulk operation status"""
    operation = await BulkOperationService.get_bulk_operation(db, operation_id)
    if not operation:
        raise NotFoundException("Bulk operation not found")
    
    # Verify user has access to the restaurant
    await verify_restaurant_access(operation.restaurant_id, current_user, db)
    
    return operation


@router.get("/restaurants/{restaurant_id}/bulk-operations", response_model=List[BulkOperation])
async def get_bulk_operations_history(
    restaurant_id: UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Get bulk operations history"""
    return await BulkOperationService.get_bulk_operations_history(
        db, restaurant_id, page, limit
    )