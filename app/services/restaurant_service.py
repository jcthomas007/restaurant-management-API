from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload
from typing import List, Optional
from uuid import UUID

from app.models.restaurant import Restaurant as RestaurantModel, UserRestaurantAccess
from app.schemas.restaurant import RestaurantCreate, RestaurantUpdate, RestaurantSummary
from app.core.exceptions import NotFoundException, ConflictException


class RestaurantService:
    
    @staticmethod
    async def get_user_restaurants(db: AsyncSession, user_id: UUID) -> List[RestaurantSummary]:
        """Get all restaurants user has access to"""
        query = (
            select(RestaurantModel)
            .join(UserRestaurantAccess)
            .where(UserRestaurantAccess.user_id == user_id)
            .order_by(RestaurantModel.name)
        )
        
        result = await db.execute(query)
        restaurants = result.scalars().all()
        
        return [
            RestaurantSummary(
                id=restaurant.id,
                name=restaurant.name,
                logo_url=restaurant.logo_url
            )
            for restaurant in restaurants
        ]
    
    @staticmethod
    async def create_restaurant(
        db: AsyncSession, 
        restaurant_data: RestaurantCreate, 
        user_id: UUID
    ) -> RestaurantModel:
        """Create a new restaurant"""
        restaurant = RestaurantModel(
            **restaurant_data.dict(),
            created_by=user_id
        )
        
        db.add(restaurant)
        await db.flush()
        
        # Grant access to creator
        access = UserRestaurantAccess(
            user_id=user_id,
            restaurant_id=restaurant.id
        )
        db.add(access)
        
        await db.commit()
        await db.refresh(restaurant)
        return restaurant
    
    @staticmethod
    async def get_restaurant(db: AsyncSession, restaurant_id: UUID) -> Optional[RestaurantModel]:
        """Get restaurant by ID"""
        result = await db.execute(
            select(RestaurantModel).where(RestaurantModel.id == restaurant_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def update_restaurant(
        db: AsyncSession,
        restaurant_id: UUID,
        restaurant_data: RestaurantUpdate
    ) -> RestaurantModel:
        """Update restaurant"""
        restaurant = await RestaurantService.get_restaurant(db, restaurant_id)
        if not restaurant:
            raise NotFoundException("Restaurant not found")
        
        update_data = restaurant_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(restaurant, field, value)
        
        await db.commit()
        await db.refresh(restaurant)
        return restaurant
    
    @staticmethod
    async def delete_restaurant(db: AsyncSession, restaurant_id: UUID) -> bool:
        """Delete restaurant"""
        restaurant = await RestaurantService.get_restaurant(db, restaurant_id)
        if not restaurant:
            raise NotFoundException("Restaurant not found")
        
        # Delete access records first
        await db.execute(
            delete(UserRestaurantAccess).where(
                UserRestaurantAccess.restaurant_id == restaurant_id
            )
        )
        
        await db.delete(restaurant)
        await db.commit()
        return True
    
    @staticmethod
    async def update_logo_url(
        db: AsyncSession,
        restaurant_id: UUID,
        logo_url: str
    ) -> RestaurantModel:
        """Update restaurant logo URL"""
        restaurant = await RestaurantService.get_restaurant(db, restaurant_id)
        if not restaurant:
            raise NotFoundException("Restaurant not found")
        
        restaurant.logo_url = logo_url
        await db.commit()
        await db.refresh(restaurant)
        return restaurant