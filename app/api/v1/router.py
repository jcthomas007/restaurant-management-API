from fastapi import APIRouter
from app.api.v1.endpoints import (
    restaurants,
    menu_versions,
    categories,
    menu_items,
    allergens,
    bulk_operations
)

api_router = APIRouter()

api_router.include_router(
    restaurants.router,
    prefix="/restaurants",
    tags=["restaurants"]
)

api_router.include_router(
    menu_versions.router,
    tags=["menu-versions"]
)

api_router.include_router(
    categories.router,
    tags=["categories"]
)

api_router.include_router(
    menu_items.router,
    tags=["menu-items"]
)

api_router.include_router(
    allergens.router,
    prefix="/allergens",
    tags=["allergens"]
)

api_router.include_router(
    bulk_operations.router,
    tags=["bulk-operations"]
)