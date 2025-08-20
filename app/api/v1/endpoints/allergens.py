from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.core.auth import get_current_user, AuthenticatedUser
from app.schemas.allergen import Allergen
from app.services.allergen_service import AllergenService

router = APIRouter()


@router.get("", response_model=List[Allergen])
async def get_allergens(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all available allergens"""
    return await AllergenService.get_all_allergens(db)