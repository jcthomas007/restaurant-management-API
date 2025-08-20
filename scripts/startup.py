#!/usr/bin/env python3
"""
Startup script to initialize the database with common allergens
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import AsyncSessionLocal
from app.services.allergen_service import AllergenService


async def initialize_database():
    """Initialize database with common allergens"""
    print("Initializing database...")
    
    async with AsyncSessionLocal() as db:
        try:
            await AllergenService.seed_common_allergens(db)
            print("✅ Common allergens seeded successfully")
        except Exception as e:
            print(f"❌ Error seeding allergens: {e}")
            return False
    
    print("✅ Database initialization complete")
    return True


if __name__ == "__main__":
    success = asyncio.run(initialize_database())
    sys.exit(0 if success else 1)