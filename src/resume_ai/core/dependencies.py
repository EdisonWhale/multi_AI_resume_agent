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


def get_settings():
    """Get application settings dependency."""
    return settings


async def get_langgraph_checkpointer():
    """Get LangGraph checkpointer dependency - Fixed Version."""
    
    try:
        # For now, use MemorySaver to ensure stability
        # This addresses the async context manager issues with PostgresSaver
        from langgraph.checkpoint.memory import MemorySaver
        saver = MemorySaver()
        print("✅ Using memory checkpointer (stable, no persistence between restarts)")
        return saver
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LangGraph checkpointer unavailable: {str(e)}"
        ) from e


async def get_conversation_store():
    """Get LangGraph Store dependency for cross-session memory."""
    # For now, return None since Store is optional
    return None


async def get_conversation_service(
    db_session: AsyncSession = Depends(get_database_session),
    checkpointer = Depends(get_langgraph_checkpointer),
    # conversation_store = Depends(get_conversation_store)  # TODO: Add when Store is available
):
    """Get conversation service dependency."""
    from ..services.conversation import ConversationService
    
    try:
        service = ConversationService(
            checkpointer=checkpointer,
            # store=conversation_store,  # TODO: Add when Store is available
            db_session=db_session
        )
        
        return service
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Conversation service unavailable"
        ) from e
