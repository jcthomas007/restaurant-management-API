from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import httpx

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import AuthenticationException, AuthorizationException
from app.models.user import User
from app.models.restaurant import UserRestaurantAccess
from uuid import UUID

security = HTTPBearer()


class AuthenticatedUser:
    def __init__(self, user_id: UUID, external_user_id: str, user: Optional[User] = None):
        self.user_id = user_id
        self.external_user_id = external_user_id
        self.user = user


async def verify_token_with_external_service(token: str) -> dict:
    """Verify token with external authentication service"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.EXTERNAL_AUTH_SERVICE_URL}/verify",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0
            )
            if response.status_code == 200:
                return response.json()
            else:
                raise AuthenticationException("Invalid token")
    except httpx.RequestError:
        # Fallback to JWT validation if external service is unavailable
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            return payload
        except JWTError:
            raise AuthenticationException("Invalid token")


async def get_or_create_user(db: AsyncSession, external_user_id: str) -> User:
    """Get existing user or create new one"""
    result = await db.execute(
        select(User).where(User.external_user_id == external_user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        user = User(external_user_id=external_user_id)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> AuthenticatedUser:
    """Get current authenticated user"""
    try:
        token_data = await verify_token_with_external_service(credentials.credentials)
        external_user_id = token_data.get("sub") or token_data.get("user_id")
        
        if not external_user_id:
            raise AuthenticationException("Invalid token payload")
        
        user = await get_or_create_user(db, external_user_id)
        
        return AuthenticatedUser(
            user_id=user.id,
            external_user_id=external_user_id,
            user=user
        )
    
    except AuthenticationException:
        raise
    except Exception as e:
        raise AuthenticationException("Authentication failed")


async def verify_restaurant_access(
    restaurant_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """Verify user has access to restaurant"""
    result = await db.execute(
        select(UserRestaurantAccess).where(
            UserRestaurantAccess.user_id == current_user.user_id,
            UserRestaurantAccess.restaurant_id == restaurant_id
        )
    )
    access = result.scalar_one_or_none()
    
    if not access:
        raise AuthorizationException("Access denied to restaurant")
    
    return True