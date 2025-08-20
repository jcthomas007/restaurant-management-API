from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db
from app.core.auth import get_current_user, verify_restaurant_access, AuthenticatedUser
from app.schemas.menu import (
    MenuVersion, MenuVersionCreate, MenuVersionUpdate, 
    MenuVersionDetail, MenuVersionStatus
)
from app.services.menu_service import MenuService
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("/restaurants/{restaurant_id}/menu-versions", response_model=List[MenuVersion])
async def get_menu_versions(
    restaurant_id: UUID,
    status: Optional[MenuVersionStatus] = Query(None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Get menu versions for restaurant"""
    return await MenuService.get_menu_versions(db, restaurant_id, status)


@router.post("/restaurants/{restaurant_id}/menu-versions", response_model=MenuVersion, status_code=status.HTTP_201_CREATED)
async def create_menu_version(
    restaurant_id: UUID,
    version_data: MenuVersionCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Create new menu version"""
    return await MenuService.create_menu_version(db, restaurant_id, version_data, current_user.user_id)


@router.get("/menu-versions/{version_id}", response_model=MenuVersionDetail)
async def get_menu_version(
    version_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get menu version details"""
    menu_version = await MenuService.get_menu_version(db, version_id)
    if not menu_version:
        raise NotFoundException("Menu version not found")
    
    # Verify user has access to the restaurant
    await verify_restaurant_access(menu_version.restaurant_id, current_user, db)
    
    return menu_version


@router.put("/menu-versions/{version_id}", response_model=MenuVersion)
async def update_menu_version(
    version_id: UUID,
    version_data: MenuVersionUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update menu version"""
    # Get version to verify restaurant access
    menu_version = await MenuService.get_menu_version(db, version_id)
    if not menu_version:
        raise NotFoundException("Menu version not found")
    
    await verify_restaurant_access(menu_version.restaurant_id, current_user, db)
    
    return await MenuService.update_menu_version(db, version_id, version_data)


@router.post("/menu-versions/{version_id}/publish", response_model=MenuVersion)
async def publish_menu_version(
    version_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Publish menu version (set to Live)"""
    # Get version to verify restaurant access
    menu_version = await MenuService.get_menu_version(db, version_id)
    if not menu_version:
        raise NotFoundException("Menu version not found")
    
    await verify_restaurant_access(menu_version.restaurant_id, current_user, db)
    
    return await MenuService.publish_menu_version(db, version_id)


@router.post("/menu-versions/{version_id}/archive", response_model=MenuVersion)
async def archive_menu_version(
    version_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Archive menu version"""
    # Get version to verify restaurant access
    menu_version = await MenuService.get_menu_version(db, version_id)
    if not menu_version:
        raise NotFoundException("Menu version not found")
    
    await verify_restaurant_access(menu_version.restaurant_id, current_user, db)
    
    return await MenuService.archive_menu_version(db, version_id)


@router.delete("/menu-versions/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_version(
    version_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete menu version (only if Working status)"""
    # Get version to verify restaurant access
    menu_version = await MenuService.get_menu_version(db, version_id)
    if not menu_version:
        raise NotFoundException("Menu version not found")
    
    await verify_restaurant_access(menu_version.restaurant_id, current_user, db)
    
    await MenuService.delete_menu_version(db, version_id)