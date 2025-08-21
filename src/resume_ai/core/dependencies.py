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


async def get_postgres_saver():
    """Get LangGraph PostgresSaver dependency."""
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        
        # Use the same database URL as the main application
        saver = PostgresSaver.from_conn_string(
            settings.database.url,
            table_name=settings.langgraph.postgres_table_name
        )
        
        # Initialize the saver (creates tables if needed)
        await saver.setup()
        
        return saver
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LangGraph checkpointer unavailable"
        ) from e


async def get_conversation_store():
    """Get LangGraph Store dependency for cross-session memory."""
    try:
        from langgraph.store.postgres import PostgresStore
        
        store = PostgresStore.from_conn_string(
            settings.database.url,
            namespace=settings.langgraph.store_namespace
        )
        
        return store
    except Exception as e:
        # Fallback to in-memory store
        from langgraph.store import InMemoryStore
        return InMemoryStore()


async def get_conversation_service(
    db_session: AsyncSession = Depends(get_database_session),
    postgres_saver = Depends(get_postgres_saver),
    conversation_store = Depends(get_conversation_store)
):
    """Get conversation service dependency."""
    from ..services.conversation import ConversationService
    
    try:
        service = ConversationService(
            checkpointer=postgres_saver,
            store=conversation_store,
            db_session=db_session
        )
        
        return service
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Conversation service unavailable"
        ) from e