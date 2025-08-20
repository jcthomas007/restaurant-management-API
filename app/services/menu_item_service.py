from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, func
from sqlalchemy.orm import selectinload, joinedload
from typing import List, Optional
from uuid import UUID
from math import ceil

from app.models.menu import MenuItem as MenuItemModel, MenuItemAllergen, MenuCategory
from app.models.allergen import Allergen as AllergenModel
from app.schemas.menu import (
    MenuItemCreate, MenuItemUpdate, ItemReorder, MenuItemDetail
)
from app.schemas.base import PaginatedResponse
from app.schemas.allergen import AllergenUpdate
from app.core.exceptions import NotFoundException, BusinessLogicException


class MenuItemService:
    
    @staticmethod
    async def get_items_paginated(
        db: AsyncSession,
        category_id: UUID,
        available: Optional[bool] = None,
        page: int = 1,
        limit: int = 50
    ) -> PaginatedResponse[MenuItemModel]:
        """Get paginated items in category"""
        # Build query
        query = select(MenuItemModel).where(MenuItemModel.category_id == category_id)
        
        if available is not None:
            query = query.where(MenuItemModel.is_available == available)
        
        # Count total items
        count_query = select(func.count()).select_from(
            query.subquery()
        )
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Get paginated items
        offset = (page - 1) * limit
        query = query.order_by(MenuItemModel.sort_order, MenuItemModel.created_at).offset(offset).limit(limit)
        
        result = await db.execute(query)
        items = result.scalars().all()
        
        return PaginatedResponse.create(items, total, page, limit)
    
    @staticmethod
    async def create_menu_item(
        db: AsyncSession,
        category_id: UUID,
        item_data: MenuItemCreate
    ) -> MenuItemModel:
        """Create menu item"""
        # Verify category exists and version is working
        result = await db.execute(
            select(MenuCategory)
            .options(joinedload(MenuCategory.menu_version))
            .where(MenuCategory.id == category_id)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            raise NotFoundException("Category not found")
        
        from app.schemas.menu import MenuVersionStatus
        if category.menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        menu_item = MenuItemModel(
            category_id=category_id,
            **item_data.dict()
        )
        
        db.add(menu_item)
        await db.commit()
        await db.refresh(menu_item)
        return menu_item
    
    @staticmethod
    async def get_menu_item(
        db: AsyncSession,
        item_id: UUID,
        include_allergens: bool = False
    ) -> Optional[MenuItemModel]:
        """Get menu item by ID"""
        query = select(MenuItemModel).where(MenuItem.id == item_id)
        
        if include_allergens:
            query = query.options(
                selectinload(MenuItem.allergens).selectinload(MenuItemAllergen.allergen)
            )
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def update_menu_item(
        db: AsyncSession,
        item_id: UUID,
        item_data: MenuItemUpdate
    ) -> MenuItemModel:
        """Update menu item"""
        result = await db.execute(
            select(MenuItemModel)
            .options(
                joinedload(MenuItem.category)
                .joinedload(MenuCategory.menu_version)
            )
            .where(MenuItem.id == item_id)
        )
        menu_item = result.scalar_one_or_none()
        
        if not menu_item:
            raise NotFoundException("Menu item not found")
        
        from app.schemas.menu import MenuVersionStatus
        if menu_item.category.menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        update_data = item_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(menu_item, field, value)
        
        await db.commit()
        await db.refresh(menu_item)
        return menu_item
    
    @staticmethod
    async def update_item_image(
        db: AsyncSession,
        item_id: UUID,
        image_url: str
    ) -> MenuItemModel:
        """Update menu item image URL"""
        menu_item = await MenuItemService.get_menu_item(db, item_id)
        if not menu_item:
            raise NotFoundException("Menu item not found")
        
        menu_item.image_url = image_url
        await db.commit()
        await db.refresh(menu_item)
        return menu_item
    
    @staticmethod
    async def reorder_items(
        db: AsyncSession,
        category_id: UUID,
        reorder_data: List[ItemReorder]
    ) -> List[MenuItemModel]:
        """Reorder items in category"""
        # Verify category exists and version is working
        result = await db.execute(
            select(MenuCategory)
            .options(joinedload(MenuCategory.menu_version))
            .where(MenuCategory.id == category_id)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            raise NotFoundException("Category not found")
        
        from app.schemas.menu import MenuVersionStatus
        if category.menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        # Update sort orders
        for item in reorder_data:
            await db.execute(
                update(MenuItemModel)
                .where(
                    and_(
                        MenuItemModel.id == item.id,
                        MenuItemModel.category_id == category_id
                    )
                )
                .values(sort_order=item.sort_order)
            )
        
        await db.commit()
        
        # Return updated items
        result = await db.execute(
            select(MenuItemModel)
            .where(MenuItemModel.category_id == category_id)
            .order_by(MenuItemModel.sort_order, MenuItemModel.created_at)
        )
        return result.scalars().all()
    
    @staticmethod
    async def toggle_availability(
        db: AsyncSession,
        item_id: UUID,
        is_available: bool
    ) -> MenuItemModel:
        """Toggle menu item availability"""
        menu_item = await MenuItemService.get_menu_item(db, item_id)
        if not menu_item:
            raise NotFoundException("Menu item not found")
        
        menu_item.is_available = is_available
        await db.commit()
        await db.refresh(menu_item)
        return menu_item
    
    @staticmethod
    async def delete_menu_item(
        db: AsyncSession,
        item_id: UUID
    ) -> bool:
        """Delete menu item"""
        result = await db.execute(
            select(MenuItemModel)
            .options(
                joinedload(MenuItem.category)
                .joinedload(MenuCategory.menu_version)
            )
            .where(MenuItem.id == item_id)
        )
        menu_item = result.scalar_one_or_none()
        
        if not menu_item:
            raise NotFoundException("Menu item not found")
        
        from app.schemas.menu import MenuVersionStatus
        if menu_item.category.menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        await db.delete(menu_item)
        await db.commit()
        return True
    
    @staticmethod
    async def get_item_allergens(
        db: AsyncSession,
        item_id: UUID
    ) -> List[AllergenModel]:
        """Get menu item allergens"""
        result = await db.execute(
            select(AllergenModel)
            .join(MenuItemAllergen)
            .where(MenuItemAllergen.menu_item_id == item_id)
        )
        return result.scalars().all()
    
    @staticmethod
    async def update_item_allergens(
        db: AsyncSession,
        item_id: UUID,
        allergen_data: AllergenUpdate
    ) -> MenuItemDetail:
        """Update menu item allergens"""
        # Verify item exists
        menu_item = await MenuItemService.get_menu_item(db, item_id)
        if not menu_item:
            raise NotFoundException("Menu item not found")
        
        # Delete existing allergen associations
        await db.execute(
            select(MenuItemAllergen).where(MenuItemAllergen.menu_item_id == item_id)
        )
        
        # Add new allergen associations
        for allergen_id in allergen_data.allergen_ids:
            association = MenuItemAllergen(
                menu_item_id=item_id,
                allergen_id=allergen_id
            )
            db.add(association)
        
        # Update custom allergen info
        if allergen_data.custom_allergen_info is not None:
            menu_item.custom_allergen_info = allergen_data.custom_allergen_info
        
        await db.commit()
        
        # Return item with allergens
        return await MenuItemService.get_menu_item(db, item_id, include_allergens=True)