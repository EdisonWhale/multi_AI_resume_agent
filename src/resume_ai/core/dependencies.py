"""Dependency injection for FastAPI."""

from typing import AsyncGenerator

from fastapi import HTTPException, status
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






async def get_openai_service():
    """Get OpenAI service dependency."""
    from ..services.llm import OpenAIService
    
    try:
        service = OpenAIService(
            api_key=settings.openai.api_key,
            model=settings.openai.model,
            temperature=settings.openai.temperature
        )
        return service
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI service unavailable"
        ) from e


async def get_database():
    """Get database service dependency."""
    from ..services.database import DatabaseService
    
    try:
        db_service = DatabaseService()
        await db_service.initialize()
        return db_service
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable"
        ) from e


async def get_vector_store():
    """Get vector store service dependency."""
    from ..services.vector_store import VectorStoreService
    
    try:
        vector_service = VectorStoreService(
            qdrant_url=settings.qdrant.url,
            collection_name=settings.qdrant.collection_name
        )
        await vector_service.initialize()
        return vector_service
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector store service unavailable"
        ) from e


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


def get_settings():
    """Get application settings dependency."""
    return settings