"""Dependency injection for FastAPI."""

from typing import AsyncGenerator, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .exceptions import AuthenticationError, DatabaseError


# Security scheme
security = HTTPBearer(auto_error=False)


async def get_database_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session dependency."""
    from ..services.database import get_async_session
    
    try:
        async with get_async_session() as session:
            yield session
    except Exception as e:
        raise DatabaseError(
            message="Failed to create database session",
            error_code="DB_SESSION_ERROR",
            details={"error": str(e)}
        ) from e


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_database_session)
) -> Optional[dict]:
    """Get current authenticated user."""
    if not credentials:
        return None
    
    try:
        # TODO: Implement JWT token validation
        # For now, return a mock user for development
        if settings.debug:
            return {
                "id": "dev_user_1",
                "email": "dev@example.com",
                "is_active": True
            }
        
        # In production, validate JWT token here
        token = credentials.credentials
        # user = await validate_jwt_token(token, db)
        # return user
        
        raise AuthenticationError(
            message="Token validation not implemented",
            error_code="AUTH_NOT_IMPLEMENTED"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


async def require_authenticated_user(
    current_user: Optional[dict] = Depends(get_current_user)
) -> dict:
    """Require authenticated user."""
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


async def get_redis_client():
    """Get Redis client dependency."""
    from ..services.cache import get_redis_client
    
    try:
        return await get_redis_client()
    except Exception as e:
        # Redis is optional, log warning but don't fail
        from .logging import get_logger
        logger = get_logger(__name__)
        logger.warning("Redis unavailable", error=str(e))
        return None


async def get_qdrant_client():
    """Get Qdrant client dependency."""
    from ..services.vector_store import get_qdrant_client
    
    try:
        return await get_qdrant_client()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector database unavailable"
        ) from e


async def get_s3_client():
    """Get S3 client dependency."""
    from ..services.storage import get_s3_client
    
    try:
        return await get_s3_client()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="File storage unavailable"
        ) from e


def get_settings():
    """Get application settings dependency."""
    return settings