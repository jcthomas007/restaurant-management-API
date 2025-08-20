from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.core.auth import get_current_user, AuthenticatedUser
from app.schemas.menu import (
    MenuCategory, CategoryCreate, CategoryUpdate, CategoryReorder
)
from app.services.menu_service import MenuService
from app.core.exceptions import NotFoundException

router = APIRouter()


async def verify_version_access(
    version_id: UUID, 
    current_user: AuthenticatedUser, 
    db: AsyncSession
):
    """Verify user has access to menu version's restaurant"""
    from app.core.auth import verify_restaurant_access
    
    menu_version = await MenuService.get_menu_version(db, version_id)
    if not menu_version:
        raise NotFoundException("Menu version not found")
    
    await verify_restaurant_access(menu_version.restaurant_id, current_user, db)
    return menu_version


async def verify_category_access(
    category_id: UUID, 
    current_user: AuthenticatedUser, 
    db: AsyncSession
):
    """Verify user has access to category's restaurant"""
    from sqlalchemy import select
    from sqlalchemy.orm import joinedload
    from app.models.menu import MenuCategory
    from app.core.auth import verify_restaurant_access
    
    result = await db.execute(
        select(MenuCategory)
        .options(joinedload(MenuCategory.menu_version))
        .where(MenuCategory.id == category_id)
    )
    category = result.scalar_one_or_none()
    
    if not category:
        raise NotFoundException("Category not found")
    
    await verify_restaurant_access(category.menu_version.restaurant_id, current_user, db)
    return category


@router.get("/menu-versions/{version_id}/categories", response_model=List[MenuCategory])
async def get_categories(
    version_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get categories in menu version"""
    await verify_version_access(version_id, current_user, db)
    return await MenuService.get_categories(db, version_id)


@router.post("/menu-versions/{version_id}/categories", response_model=MenuCategory, status_code=status.HTTP_201_CREATED)
async def create_category(
    version_id: UUID,
    category_data: CategoryCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create category"""
    await verify_version_access(version_id, current_user, db)
    return await MenuService.create_category(db, version_id, category_data)


@router.put("/categories/{category_id}", response_model=MenuCategory)
async def update_category(
    category_id: UUID,
    category_data: CategoryUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update category"""
    await verify_category_access(category_id, current_user, db)
    return await MenuService.update_category(db, category_id, category_data)


@router.put("/menu-versions/{version_id}/categories/reorder", response_model=List[MenuCategory])
async def reorder_categories(
    version_id: UUID,
    reorder_data: List[CategoryReorder],
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Reorder categories"""
    await verify_version_access(version_id, current_user, db)
    return await MenuService.reorder_categories(db, version_id, reorder_data)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete category"""
    await verify_category_access(category_id, current_user, db)
    await MenuService.delete_category(db, category_id)