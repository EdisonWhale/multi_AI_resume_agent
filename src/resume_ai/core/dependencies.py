"""Dependency injection for FastAPI."""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .exceptions import DatabaseError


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