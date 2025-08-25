"""Dependency injection for FastAPI - Fixed Version."""

import asyncio
from typing import AsyncGenerator

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .exceptions import DatabaseError


async def get_database_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session dependency."""
    from ..services.database import get_async_session
    
    session = None
    try:
        async with get_async_session() as session:
            yield session
    except (GeneratorExit, asyncio.CancelledError):
        # Handle graceful shutdown - don't raise DatabaseError for these
        raise
    except Exception as e:
        # Provide more detailed error information for debugging
        error_details = {
            "error": str(e),
            "database_url": settings.database.url,
            "connection_info": "Check if PostgreSQL is running and accessible"
        }
        
        # Don't log sensitive connection details in production
        if not settings.debug:
            error_details.pop("database_url", None)
            
        raise DatabaseError(
            message=f"Failed to create database session: {str(e)}",
            error_code="DB_SESSION_ERROR", 
            details=error_details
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


def get_settings():
    """Get application settings dependency."""
    return settings


async def get_langgraph_checkpointer():
    """Get LangGraph checkpointer dependency - Use MemorySaver for stability."""
    
    try:
        # For immediate compatibility, use MemorySaver
        # This avoids the AsyncPostgresSaver context manager issues
        from langgraph.checkpoint.memory import MemorySaver
        saver = MemorySaver()
        print("✅ Using Memory checkpointer (session-persistent)")
        return saver
        
        # TODO: Re-enable PostgreSQL checkpointer once async context manager issue is resolved
        # from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        # 
        # # Use the async URL directly for AsyncPostgresSaver
        # async_url = settings.database.url
        # 
        # # Convert to postgres:// scheme if needed (AsyncPostgresSaver supports postgresql://)
        # if "postgresql+asyncpg://" in async_url:
        #     # AsyncPostgresSaver can handle postgresql:// URLs
        #     async_url = async_url.replace("postgresql+asyncpg://", "postgresql://")
        # 
        # # Create checkpointer instance
        # checkpointer_context = AsyncPostgresSaver.from_conn_string(async_url)
        # 
        # print("✅ Using PostgreSQL checkpointer (persistent across restarts)")
        # return checkpointer_context
        
    except Exception as e:
        # Final fallback to MemorySaver
        try:
            from langgraph.checkpoint.memory import MemorySaver
            saver = MemorySaver()
            print("⚠️ Fallback to memory checkpointer due to error")
            return saver
        except Exception as fallback_e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"LangGraph checkpointer unavailable: {str(e)}, fallback failed: {str(fallback_e)}"
            ) from e


# get_conversation_store removed - Thread API uses PostgresSaver only
# async def get_conversation_store():
#     """Get LangGraph Store dependency for cross-session memory - DEPRECATED."""
#     return None


# ConversationService removed - Thread API now uses ThreadManager directly
# async def get_conversation_service(...):
#     """Get conversation service dependency - DEPRECATED."""
#     # This service has been removed in favor of ThreadManager
#     pass
