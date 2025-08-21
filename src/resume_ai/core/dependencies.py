"""Dependency injection for FastAPI."""

from typing import AsyncGenerator

from fastapi import Depends, HTTPException, status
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



def get_settings():
    """Get application settings dependency."""
    return settings


async def get_postgres_saver():
    """Get LangGraph PostgresSaver dependency."""
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        
        # Convert async URL to sync URL for PostgresSaver
        sync_url = settings.database.url.replace("+asyncpg", "").replace("sqlite+aiosqlite", "sqlite")
        
        # Handle PostgreSQL URL conversion properly
        if "postgresql" in sync_url:
            # Remove async driver and ensure proper postgres:// scheme
            sync_url = sync_url.replace("postgresql+asyncpg://", "postgresql://")
            sync_url = sync_url.replace("postgresql://", "postgres://")  # PostgresSaver prefers postgres://
        
        # Create PostgresSaver properly - it handles its own connection management
        saver = PostgresSaver.from_conn_string(sync_url)
        
        # Setup tables if needed
        try:
            saver.setup()
        except Exception as setup_error:
            # Log but don't fail - tables might already exist
            from ..core.logging import get_logger
            logger = get_logger(__name__)
            logger.warning(f"PostgresSaver setup warning (tables may exist): {setup_error}")
        
        return saver
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LangGraph checkpointer unavailable: {str(e)}"
        ) from e


async def get_conversation_store():
    """Get LangGraph Store dependency for cross-session memory."""
    try:
        # TODO: Implement when Store is available in LangGraph
        # from langgraph.store.postgres import PostgresStore
        # store = PostgresStore.from_conn_string(
        #     settings.database.url,
        #     namespace=settings.langgraph.store_namespace
        # )
        # return store
        return None  # Temporary fallback
    except Exception as e:
        return None  # Temporary fallback


async def get_conversation_service(
    db_session: AsyncSession = Depends(get_database_session),
    postgres_saver = Depends(get_postgres_saver),
    # conversation_store = Depends(get_conversation_store)  # TODO: Uncomment when Store is available
):
    """Get conversation service dependency."""
    from ..services.conversation import ConversationService
    
    try:
        service = ConversationService(
            checkpointer=postgres_saver,
            # store=conversation_store,  # TODO: Add when Store is available
            db_session=db_session
        )
        
        return service
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Conversation service unavailable"
        ) from e