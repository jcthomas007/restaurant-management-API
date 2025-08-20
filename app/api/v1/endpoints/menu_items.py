from fastapi import APIRouter, Depends, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db
from app.core.auth import get_current_user, AuthenticatedUser
from app.schemas.menu import MenuItem, MenuItemCreate, MenuItemUpdate, ItemReorder, MenuItemDetail
from app.schemas.base import PaginatedResponse, ImageUploadResponse
from app.schemas.allergen import Allergen, AllergenUpdate
from app.services.menu_item_service import MenuItemService
from app.services.file_service import FileService
from app.core.exceptions import NotFoundException

router = APIRouter()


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


async def verify_item_access(
    item_id: UUID, 
    current_user: AuthenticatedUser, 
    db: AsyncSession
):
    """Verify user has access to item's restaurant"""
    from sqlalchemy import select
    from sqlalchemy.orm import joinedload
    from app.models.menu import MenuItem, MenuCategory
    from app.core.auth import verify_restaurant_access
    
    result = await db.execute(
        select(MenuItem)
        .options(
            joinedload(MenuItem.category)
            .joinedload(MenuCategory.menu_version)
        )
        .where(MenuItem.id == item_id)
    )
    item = result.scalar_one_or_none()
    
    if not item:
        raise NotFoundException("Menu item not found")
    
    await verify_restaurant_access(item.category.menu_version.restaurant_id, current_user, db)
    return item


@router.get("/categories/{category_id}/items", response_model=PaginatedResponse[MenuItem])
async def get_items(
    category_id: UUID,
    available: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get items in category"""
    await verify_category_access(category_id, current_user, db)
    return await MenuItemService.get_items_paginated(db, category_id, available, page, limit)


@router.post("/categories/{category_id}/items", response_model=MenuItem, status_code=status.HTTP_201_CREATED)
async def create_menu_item(
    category_id: UUID,
    item_data: MenuItemCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create menu item"""
    await verify_category_access(category_id, current_user, db)
    return await MenuItemService.create_menu_item(db, category_id, item_data)


@router.get("/items/{item_id}", response_model=MenuItemDetail)
async def get_menu_item(
    item_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get menu item details"""
    await verify_item_access(item_id, current_user, db)
    menu_item = await MenuItemService.get_menu_item(db, item_id, include_allergens=True)
    if not menu_item:
        raise NotFoundException("Menu item not found")
    return menu_item


@router.put("/items/{item_id}", response_model=MenuItem)
async def update_menu_item(
    item_id: UUID,
    item_data: MenuItemUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update menu item"""
    await verify_item_access(item_id, current_user, db)
    return await MenuItemService.update_menu_item(db, item_id, item_data)


@router.post("/items/{item_id}/image", response_model=ImageUploadResponse)
async def upload_item_image(
    item_id: UUID,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload menu item image"""
    await verify_item_access(item_id, current_user, db)
    
    # Validate file
    FileService.validate_image_file(file)
    
    # Upload to S3
    file_url = await FileService.upload_image(
        file, 
        f"menu-items/{item_id}"
    )
    
    # Update menu item
    await MenuItemService.update_item_image(db, item_id, file_url)
    
    return ImageUploadResponse(url=file_url)


@router.put("/categories/{category_id}/items/reorder", response_model=List[MenuItem])
async def reorder_items(
    category_id: UUID,
    reorder_data: List[ItemReorder],
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Reorder items in category"""
    await verify_category_access(category_id, current_user, db)
    return await MenuItemService.reorder_items(db, category_id, reorder_data)


@router.patch("/items/{item_id}/availability", response_model=MenuItem)
async def toggle_item_availability(
    item_id: UUID,
    availability_data: dict,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Toggle item availability"""
    await verify_item_access(item_id, current_user, db)
    is_available = availability_data.get("is_available", True)
    return await MenuItemService.toggle_availability(db, item_id, is_available)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_item(
    item_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete menu item"""
    await verify_item_access(item_id, current_user, db)
    await MenuItemService.delete_menu_item(db, item_id)


@router.get("/items/{item_id}/allergens", response_model=List[Allergen])
async def get_item_allergens(
    item_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get item allergens"""
    await verify_item_access(item_id, current_user, db)
    return await MenuItemService.get_item_allergens(db, item_id)


@router.put("/items/{item_id}/allergens", response_model=MenuItemDetail)
async def set_item_allergens(
    item_id: UUID,
    allergen_data: AllergenUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Set item allergens"""
    await verify_item_access(item_id, current_user, db)
    return await MenuItemService.update_item_allergens(db, item_id, allergen_data)