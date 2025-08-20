from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_, or_
from sqlalchemy.orm import selectinload, joinedload
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from app.models.menu import MenuVersion, MenuCategory, MenuItem as MenuItemModel, MenuItemAllergen
from app.models.allergen import Allergen as AllergenModel
from app.schemas.menu import (
    MenuVersionCreate, MenuVersionUpdate, MenuVersionStatus,
    CategoryCreate, CategoryUpdate, CategoryReorder,
    MenuItemCreate, MenuItemUpdate, ItemReorder
)
from app.core.exceptions import NotFoundException, BusinessLogicException, ConflictException


class MenuService:
    
    @staticmethod
    async def get_menu_versions(
        db: AsyncSession, 
        restaurant_id: UUID, 
        status: Optional[MenuVersionStatus] = None
    ) -> List[MenuVersion]:
        """Get menu versions for restaurant"""
        query = select(MenuVersion).where(MenuVersion.restaurant_id == restaurant_id)
        
        if status:
            query = query.where(MenuVersion.status == status.value)
        
        query = query.order_by(MenuVersion.created_at.desc())
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def create_menu_version(
        db: AsyncSession,
        restaurant_id: UUID,
        version_data: MenuVersionCreate,
        user_id: UUID
    ) -> MenuVersion:
        """Create new menu version"""
        # Check for duplicate name
        existing = await db.execute(
            select(MenuVersion).where(
                and_(
                    MenuVersion.restaurant_id == restaurant_id,
                    MenuVersion.version_name == version_data.version_name
                )
            )
        )
        
        if existing.scalar_one_or_none():
            raise ConflictException("Menu version name already exists")
        
        menu_version = MenuVersion(
            restaurant_id=restaurant_id,
            version_name=version_data.version_name,
            status=MenuVersionStatus.WORKING.value,
            created_by=user_id
        )
        
        db.add(menu_version)
        await db.commit()
        await db.refresh(menu_version)
        return menu_version
    
    @staticmethod
    async def get_menu_version(
        db: AsyncSession, 
        version_id: UUID
    ) -> Optional[MenuVersion]:
        """Get menu version with categories"""
        result = await db.execute(
            select(MenuVersion)
            .options(
                selectinload(MenuVersion.categories)
                .selectinload(MenuCategory.items)
            )
            .where(MenuVersion.id == version_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def update_menu_version(
        db: AsyncSession,
        version_id: UUID,
        version_data: MenuVersionUpdate
    ) -> MenuVersion:
        """Update menu version"""
        menu_version = await MenuService.get_menu_version(db, version_id)
        if not menu_version:
            raise NotFoundException("Menu version not found")
        
        # Check if trying to update published version
        if menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        update_data = version_data.dict(exclude_unset=True)
        
        # Check for duplicate name if updating name
        if 'version_name' in update_data:
            existing = await db.execute(
                select(MenuVersion).where(
                    and_(
                        MenuVersion.restaurant_id == menu_version.restaurant_id,
                        MenuVersion.version_name == update_data['version_name'],
                        MenuVersion.id != version_id
                    )
                )
            )
            if existing.scalar_one_or_none():
                raise ConflictException("Menu version name already exists")
        
        for field, value in update_data.items():
            setattr(menu_version, field, value)
        
        await db.commit()
        await db.refresh(menu_version)
        return menu_version
    
    @staticmethod
    async def publish_menu_version(
        db: AsyncSession,
        version_id: UUID
    ) -> MenuVersion:
        """Publish menu version (set to Live)"""
        menu_version = await MenuService.get_menu_version(db, version_id)
        if not menu_version:
            raise NotFoundException("Menu version not found")
        
        if menu_version.status != MenuVersionStatus.WORKING.value:
            raise BusinessLogicException("Only working versions can be published")
        
        # Archive current live version
        await db.execute(
            update(MenuVersion)
            .where(
                and_(
                    MenuVersion.restaurant_id == menu_version.restaurant_id,
                    MenuVersion.status == MenuVersionStatus.LIVE.value
                )
            )
            .values(status=MenuVersionStatus.ARCHIVED.value)
        )
        
        # Set this version to live
        menu_version.status = MenuVersionStatus.LIVE.value
        menu_version.published_at = datetime.utcnow()
        
        await db.commit()
        await db.refresh(menu_version)
        return menu_version
    
    @staticmethod
    async def archive_menu_version(
        db: AsyncSession,
        version_id: UUID
    ) -> MenuVersion:
        """Archive menu version"""
        menu_version = await MenuService.get_menu_version(db, version_id)
        if not menu_version:
            raise NotFoundException("Menu version not found")
        
        menu_version.status = MenuVersionStatus.ARCHIVED.value
        
        await db.commit()
        await db.refresh(menu_version)
        return menu_version
    
    @staticmethod
    async def delete_menu_version(
        db: AsyncSession,
        version_id: UUID
    ) -> bool:
        """Delete menu version (only if Working status)"""
        menu_version = await MenuService.get_menu_version(db, version_id)
        if not menu_version:
            raise NotFoundException("Menu version not found")
        
        if menu_version.status != MenuVersionStatus.WORKING.value:
            raise BusinessLogicException("Only working versions can be deleted")
        
        await db.delete(menu_version)
        await db.commit()
        return True
    
    # Category methods
    @staticmethod
    async def get_categories(
        db: AsyncSession,
        version_id: UUID
    ) -> List[MenuCategory]:
        """Get categories in menu version"""
        result = await db.execute(
            select(MenuCategory)
            .where(MenuCategory.menu_version_id == version_id)
            .order_by(MenuCategory.sort_order, MenuCategory.created_at)
        )
        return result.scalars().all()
    
    @staticmethod
    async def create_category(
        db: AsyncSession,
        version_id: UUID,
        category_data: CategoryCreate
    ) -> MenuCategory:
        """Create category"""
        # Verify version exists and is working
        menu_version = await MenuService.get_menu_version(db, version_id)
        if not menu_version:
            raise NotFoundException("Menu version not found")
        
        if menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        category = MenuCategory(
            menu_version_id=version_id,
            **category_data.dict()
        )
        
        db.add(category)
        await db.commit()
        await db.refresh(category)
        return category
    
    @staticmethod
    async def update_category(
        db: AsyncSession,
        category_id: UUID,
        category_data: CategoryUpdate
    ) -> MenuCategory:
        """Update category"""
        result = await db.execute(
            select(MenuCategory)
            .options(joinedload(MenuCategory.menu_version))
            .where(MenuCategory.id == category_id)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            raise NotFoundException("Category not found")
        
        if category.menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        update_data = category_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(category, field, value)
        
        await db.commit()
        await db.refresh(category)
        return category
    
    @staticmethod
    async def reorder_categories(
        db: AsyncSession,
        version_id: UUID,
        reorder_data: List[CategoryReorder]
    ) -> List[MenuCategory]:
        """Reorder categories"""
        # Verify version exists and is working
        menu_version = await MenuService.get_menu_version(db, version_id)
        if not menu_version:
            raise NotFoundException("Menu version not found")
        
        if menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        # Update sort orders
        for item in reorder_data:
            await db.execute(
                update(MenuCategory)
                .where(
                    and_(
                        MenuCategory.id == item.id,
                        MenuCategory.menu_version_id == version_id
                    )
                )
                .values(sort_order=item.sort_order)
            )
        
        await db.commit()
        return await MenuService.get_categories(db, version_id)
    
    @staticmethod
    async def delete_category(
        db: AsyncSession,
        category_id: UUID
    ) -> bool:
        """Delete category"""
        result = await db.execute(
            select(MenuCategory)
            .options(joinedload(MenuCategory.menu_version))
            .where(MenuCategory.id == category_id)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            raise NotFoundException("Category not found")
        
        if category.menu_version.status == MenuVersionStatus.LIVE.value:
            raise BusinessLogicException("Cannot modify live menu version")
        
        await db.delete(category)
        await db.commit()
        return True