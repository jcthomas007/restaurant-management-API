from pydantic import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/restaurant_db"
    REDIS_URL: str = "redis://localhost:6379"
    
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-west-2"
    AWS_S3_BUCKET: str = "restaurant-api-assets"
    
    EXTERNAL_AUTH_SERVICE_URL: str = "https://auth.example.com"
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "https://admin.restaurant.com"]
    ENVIRONMENT: str = "development"
    
    MAX_FILE_SIZE_MB: int = 1
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png"]
    
    RATE_LIMIT_PER_MINUTE: int = 60
    BULK_OPERATION_RATE_LIMIT: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()