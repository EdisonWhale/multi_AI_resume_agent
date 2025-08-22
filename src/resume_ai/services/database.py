"""Database service and connection management."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from sqlalchemy.pool import NullPool

from ..core.config import settings
from ..core.logging import get_logger
from ..models.base import Base

logger = get_logger(__name__)

# Global engine and session factory
_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def get_database_url() -> str:
    """Get the database connection URL."""
    return settings.database.url


def create_engine() -> AsyncEngine:
    """Create async database engine with optimized settings."""
    database_url = get_database_url()
    
    # Configure connection pool - AsyncEngine uses AsyncAdaptedQueuePool by default
    pool_kwargs = {
        "pool_size": settings.database.pool_size,
        "max_overflow": settings.database.max_overflow,
        "pool_pre_ping": True,
        "pool_recycle": 3600,  # 1 hour
    }
    
    # Use NullPool for testing
    if "test" in database_url or database_url.startswith("sqlite"):
        pool_kwargs = {"poolclass": NullPool}
    
    engine = create_async_engine(
        database_url,
        echo=settings.database.echo,
        echo_pool=settings.debug,
        **pool_kwargs,
        # Performance optimizations
        future=True,
        # Connection arguments for PostgreSQL
        connect_args={
            "server_settings": {
                "application_name": "resume-ai",
                "jit": "off",  # Disable JIT for faster query startup
            }
        } if "postgresql" in database_url else {}
    )
    
    # Add connection event listeners
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        """Set SQLite pragmas for better performance."""
        if "sqlite" in database_url:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA cache_size=10000")
            cursor.execute("PRAGMA temp_store=MEMORY")
            cursor.close()
    
    @event.listens_for(engine.sync_engine, "connect")
    def set_postgresql_settings(dbapi_connection, connection_record):
        """Set PostgreSQL connection settings."""
        if "postgresql" in database_url:
            # For asyncpg, we need to use the connection directly
            cursor = dbapi_connection.cursor()
            # Set timezone
            cursor.execute("SET timezone = 'UTC'")
            # Optimize for OLTP workload
            cursor.execute("SET random_page_cost = 1.1")
            cursor.execute("SET effective_cache_size = '256MB'")
            cursor.close()
    
    return engine


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create async session factory."""
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,  # Manual control over flushing
        autocommit=False,
    )


async def get_engine() -> AsyncEngine:
    """Get or create the global database engine."""
    global _engine
    
    if _engine is None:
        _engine = create_engine()
        logger.info("Database engine created")
    
    return _engine


async def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Get or create the global session factory."""
    global _session_factory
    
    if _session_factory is None:
        engine = await get_engine()
        _session_factory = create_session_factory(engine)
        logger.info("Database session factory created")
    
    return _session_factory


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session with automatic cleanup."""
    session_factory = await get_session_factory()
    
    async with session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        # No need for explicit close() - async with handles it


async def initialize_database() -> None:
    """Initialize database schema and connections."""
    try:
        engine = await get_engine()
        
        # Test connection
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        
        logger.info("Database connection established successfully")
        
        # Create tables if they don't exist
        if settings.debug:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables created/verified")
        
        # Warm up connection pool
        session_factory = await get_session_factory()
        async with session_factory() as session:
            result = await session.execute(text("SELECT version()"))
            db_version = result.scalar_one_or_none()
            logger.info("Database initialized", db_version=db_version)
        
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e), exc_info=True)
        raise


async def cleanup_database() -> None:
    """Cleanup database connections."""
    global _engine, _session_factory
    
    try:
        if _engine:
            await _engine.dispose()
            logger.info("Database engine disposed")
        
        _engine = None
        _session_factory = None
        
    except Exception as e:
        logger.error("Error during database cleanup", error=str(e), exc_info=True)


async def check_database_health() -> dict:
    """Check database health and return status."""
    try:
        engine = await get_engine()
        
        # Test basic connectivity
        async with engine.begin() as conn:
            start_time = asyncio.get_event_loop().time()
            await conn.execute(text("SELECT 1"))
            response_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        # Get connection pool status
        pool = engine.pool
        pool_status = {
            "size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
            # "invalid": pool.invalid(),  # AsyncAdaptedQueuePool doesn't have invalid() method
        }
        
        return {
            "status": "healthy",
            "response_time_ms": round(response_time, 2),
            "pool": pool_status,
            "url": get_database_url().split("@")[-1],  # Hide credentials
        }
        
    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "error": str(e),
            "url": get_database_url().split("@")[-1],
        }


# Transaction management utilities
@asynccontextmanager
async def transaction() -> AsyncGenerator[AsyncSession, None]:
    """Context manager for database transactions."""
    async with get_async_session() as session:
        async with session.begin():
            yield session


async def execute_in_transaction(func, *args, **kwargs):
    """Execute a function within a database transaction."""
    async with transaction() as session:
        return await func(session, *args, **kwargs)


# Retry utilities for handling connection issues
async def with_db_retry(func, max_retries: int = 3, delay: float = 1.0):
    """Execute database operation with retry logic."""
    last_exception = None
    
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            last_exception = e
            logger.warning(
                "Database operation failed, retrying",
                attempt=attempt + 1,
                max_retries=max_retries,
                error=str(e)
            )
            
            if attempt < max_retries - 1:
                await asyncio.sleep(delay * (2 ** attempt))  # Exponential backoff
    
    logger.error(
        "Database operation failed after all retries",
        max_retries=max_retries,
        error=str(last_exception)
    )
    raise last_exception


# Database utilities
async def get_table_sizes() -> dict:
    """Get sizes of all tables in the database."""
    try:
        async with get_async_session() as session:
            # PostgreSQL-specific query
            if "postgresql" in get_database_url():
                query = text("""
                    SELECT 
                        schemaname,
                        tablename,
                        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
                        pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
                    FROM pg_tables 
                    WHERE schemaname = 'public'
                    ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
                """)
                
                result = await session.execute(query)
                return {
                    row.tablename: {
                        "size": row.size,
                        "size_bytes": row.size_bytes
                    }
                    for row in result
                }
            else:
                # For SQLite or other databases, return empty dict
                return {}
                
    except Exception as e:
        logger.error("Failed to get table sizes", error=str(e))
        return {}


async def vacuum_database() -> None:
    """Vacuum database to reclaim space (PostgreSQL/SQLite)."""
    try:
        engine = await get_engine()
        database_url = get_database_url()
        
        if "postgresql" in database_url:
            # PostgreSQL VACUUM
            async with engine.begin() as conn:
                await conn.execute(text("VACUUM ANALYZE"))
            logger.info("PostgreSQL VACUUM completed")
            
        elif "sqlite" in database_url:
            # SQLite VACUUM
            async with engine.begin() as conn:
                await conn.execute(text("VACUUM"))
            logger.info("SQLite VACUUM completed")
            
    except Exception as e:
        logger.error("Database vacuum failed", error=str(e))


class DatabaseService:
    """Database service for managing database operations."""
    
    def __init__(self):
        """Initialize database service."""
        self._initialized = False
    
    async def initialize(self):
        """Initialize the database service."""
        if not self._initialized:
            await initialize_database()
            self._initialized = True
    
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get a database session."""
        async with get_async_session() as session:
            yield session
    
    async def health_check(self) -> dict:
        """Check database health."""
        return await check_database_health()
    
    async def cleanup(self):
        """Cleanup database resources."""
        await cleanup_database()
        self._initialized = False