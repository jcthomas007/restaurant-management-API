from fastapi import APIRouter, Depends, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID

from app.core.database import get_db
from app.core.auth import get_current_user, verify_restaurant_access, AuthenticatedUser
from app.schemas.restaurant import Restaurant, RestaurantCreate, RestaurantUpdate, RestaurantSummary
from app.schemas.base import ImageUploadResponse
from app.services.restaurant_service import RestaurantService
from app.services.file_service import FileService
from app.core.exceptions import NotFoundException

router = APIRouter()


@router.get("", response_model=List[RestaurantSummary])
async def get_restaurants(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get restaurants user has access to"""
    return await RestaurantService.get_user_restaurants(db, current_user.user_id)


@router.post("", response_model=Restaurant, status_code=status.HTTP_201_CREATED)
async def create_restaurant(
    restaurant_data: RestaurantCreate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create new restaurant"""
    return await RestaurantService.create_restaurant(db, restaurant_data, current_user.user_id)


@router.get("/{restaurant_id}", response_model=Restaurant)
async def get_restaurant(
    restaurant_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Get restaurant details"""
    restaurant = await RestaurantService.get_restaurant(db, restaurant_id)
    if not restaurant:
        raise NotFoundException("Restaurant not found")
    return restaurant


@router.put("/{restaurant_id}", response_model=Restaurant)
async def update_restaurant(
    restaurant_id: UUID,
    restaurant_data: RestaurantUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Update restaurant"""
    return await RestaurantService.update_restaurant(db, restaurant_id, restaurant_data)


@router.delete("/{restaurant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_restaurant(
    restaurant_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Delete restaurant"""
    await RestaurantService.delete_restaurant(db, restaurant_id)


@router.post("/{restaurant_id}/logo", response_model=ImageUploadResponse)
async def upload_restaurant_logo(
    restaurant_id: UUID,
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    _: bool = Depends(verify_restaurant_access)
):
    """Upload restaurant logo"""
    # Validate file
    FileService.validate_image_file(file)
    
    # Upload to S3
    file_url = await FileService.upload_image(
        file, 
        f"restaurants/{restaurant_id}/logo"
    )
    
    # Update restaurant
    await RestaurantService.update_logo_url(db, restaurant_id, file_url)
    
    return ImageUploadResponse(url=file_url)