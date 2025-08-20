from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID

from app.models.allergen import Allergen as AllergenModel
from app.core.exceptions import NotFoundException


class AllergenService:
    
    @staticmethod
    async def get_all_allergens(db: AsyncSession) -> List[AllergenModel]:
        """Get all active allergens"""
        result = await db.execute(
            select(AllergenModel)
            .where(AllergenModel.is_active == True)
            .order_by(AllergenModel.name)
        )
        return result.scalars().all()
    
    @staticmethod
    async def get_allergen(db: AsyncSession, allergen_id: UUID) -> AllergenModel:
        """Get allergen by ID"""
        result = await db.execute(
            select(AllergenModel).where(AllergenModel.id == allergen_id)
        )
        allergen = result.scalar_one_or_none()
        if not allergen:
            raise NotFoundException("Allergen not found")
        return allergen
    
    @staticmethod
    async def seed_common_allergens(db: AsyncSession):
        """Seed database with common allergens"""
        common_allergens = [
            ("Gluten", "Contains wheat, barley, rye, or related grains"),
            ("Dairy", "Contains milk or milk-derived ingredients"),
            ("Eggs", "Contains eggs or egg-derived ingredients"),
            ("Fish", "Contains fish or fish-derived ingredients"),
            ("Shellfish", "Contains crustaceans, mollusks, or related seafood"),
            ("Tree Nuts", "Contains almonds, walnuts, pecans, cashews, etc."),
            ("Peanuts", "Contains peanuts or peanut-derived ingredients"),
            ("Soy", "Contains soy or soy-derived ingredients"),
            ("Sesame", "Contains sesame seeds or sesame oil"),
        ]
        
        for name, description in common_allergens:
            # Check if allergen already exists
            existing = await db.execute(
                select(AllergenModel).where(AllergenModel.name == name)
            )
            
            if not existing.scalar_one_or_none():
                allergen = AllergenModel(
                    name=name,
                    description=description
                )
                db.add(allergen)
        
        await db.commit()