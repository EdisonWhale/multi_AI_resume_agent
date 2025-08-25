"""Main FastAPI application."""

# Load environment variables first
from dotenv import load_dotenv
load_dotenv()

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..core.config import settings
from ..core.exceptions import ResumeAIException
from ..core.logging import get_logger, setup_logging
from ..core.middleware import setup_middleware
from .routes import api_router

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan events."""
    # Startup
    logger.info("Starting Resume AI application", version=settings.app_version)
    
    # Initialize services
    await initialize_services()
    
    yield
    
    # Shutdown
    logger.info("Shutting down Resume AI application")
    await cleanup_services()


async def initialize_services() -> None:
    """Initialize all external services."""
    try:
        # Validate critical configurations first
        await validate_configuration()
        
        # Initialize database
        from ..services.database import initialize_database
        await initialize_database()
        logger.info("Database initialized")
        
        # Initialize Thread system (LangGraph PostgresSaver only)
        # v1.2 compliant: PostgreSQL-only architecture, no conversation dependencies
        from ..core.dependencies import get_langgraph_checkpointer
        
        # Initialize LangGraph PostgresSaver for Thread persistence
        try:
            postgres_saver = await get_langgraph_checkpointer()
            logger.info("LangGraph PostgresSaver initialized for Thread system")
        except Exception as e:
            logger.warning("Failed to initialize PostgresSaver", error=str(e))
        
        # Initialize other services as needed
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error("Failed to initialize services", error=str(e), exc_info=True)
        raise


async def validate_configuration():
    """Validate critical application configuration."""
    logger.info("Validating configuration...")
    
    # Check database URL
    if not settings.database.url:
        raise ValueError("DATABASE_URL not configured")
        
    # Parse database URL for validation
    db_url = settings.database.url
    if "localhost" in db_url or "127.0.0.1" in db_url:
        logger.info("Using local PostgreSQL database")
    elif "postgres:" in db_url:
        logger.warning("Using Docker service name 'postgres' - ensure running in Docker")
    
    # Check if running in development with proper .env loading
    if settings.debug:
        import os
        env_loaded = bool(os.environ.get("DATABASE_URL"))
        if not env_loaded:
            logger.warning("DATABASE_URL not found in environment - .env file may not be loaded")
    
    logger.info("Configuration validation completed")


async def cleanup_services() -> None:
    """Cleanup all services on shutdown."""
    try:
        # Cleanup database connections
        from ..services.database import cleanup_database
        await cleanup_database()
        
        # Cleanup other services
        logger.info("Services cleaned up successfully")
        
    except Exception as e:
        logger.error("Error during service cleanup", error=str(e), exc_info=True)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    # Setup logging first
    setup_logging()
    
    # Create FastAPI app
    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
    )
    
    # Setup middleware
    setup_middleware(app)
    
    # Setup exception handlers
    setup_exception_handlers(app)
    
    # Include API routes
    app.include_router(api_router, prefix=settings.api_prefix)
    
    # Health check endpoint (outside API prefix)
    @app.get("/health")
    async def health_check():
        """Health check endpoint with database status."""
        try:
            # Check database connectivity
            from ..services.database import check_database_health
            db_health = await check_database_health()
            
            overall_status = "healthy" if db_health["status"] == "healthy" else "unhealthy"
            
            return {
                "status": overall_status,
                "version": settings.app_version,
                "environment": "development" if settings.debug else "production",
                "database": db_health,
                "configuration": {
                    "database_configured": bool(settings.database.url),
                    "openai_configured": bool(settings.openai.api_key),
                    "env_loaded": bool(os.environ.get("DATABASE_URL"))
                }
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "version": settings.app_version,
                "error": str(e),
                "database": {"status": "unavailable"}
            }
    
    return app


def setup_exception_handlers(app: FastAPI) -> None:
    """Setup custom exception handlers."""
    
    @app.exception_handler(ResumeAIException)
    async def resume_ai_exception_handler(
        request: Request, 
        exc: ResumeAIException
    ) -> JSONResponse:
        """Handle custom Resume AI exceptions."""
        logger.error(
            "Resume AI exception",
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
            request_id=getattr(request.state, "request_id", "unknown"),
        )
        
        status_code_map = {
            "ValidationError": 400,
            "ConversationError": 400,  # Kept for Thread error handling
            "FileProcessingError": 422,
            "AgentExecutionError": 500,
            "WorkflowError": 500,
            "DatabaseError": 500,
            "ExternalServiceError": 503,
            "RateLimitExceededError": 429,
            "AuthenticationError": 401,
            "AuthorizationError": 403,
            "ResourceNotFoundError": 404,
            "ResourceConflictError": 409,
        }
        
        status_code = status_code_map.get(exc.__class__.__name__, 500)
        
        return JSONResponse(
            status_code=status_code,
            content={
                "error": {
                    "type": exc.__class__.__name__,
                    "code": exc.error_code,
                    "message": exc.message,
                    "details": exc.details,
                }
            }
        )
    
    def clean_validation_errors(errors):
        """Clean validation errors to remove non-JSON-serializable objects."""
        cleaned_errors = []
        for error in errors:
            cleaned_error = {}
            for key, value in error.items():
                if key == 'input' and isinstance(value, bytes):
                    # Convert bytes to a string representation for logging
                    cleaned_error[key] = f"<bytes: {len(value)} bytes>"
                elif isinstance(value, bytes):
                    cleaned_error[key] = f"<bytes: {len(value)} bytes>"
                elif isinstance(value, (dict, list)):
                    # For nested structures, recursively clean
                    try:
                        import json
                        json.dumps(value)  # Test if serializable
                        cleaned_error[key] = value
                    except (TypeError, ValueError):
                        cleaned_error[key] = str(value)
                else:
                    cleaned_error[key] = value
            cleaned_errors.append(cleaned_error)
        return cleaned_errors

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, 
        exc: RequestValidationError
    ) -> JSONResponse:
        """Handle Pydantic validation errors."""
        cleaned_errors = clean_validation_errors(exc.errors())
        
        logger.warning(
            "Validation error",
            errors=cleaned_errors,
            request_id=getattr(request.state, "request_id", "unknown"),
        )
        
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "type": "ValidationError",
                    "message": "Request validation failed",
                    "details": cleaned_errors,
                }
            }
        )
    
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, 
        exc: StarletteHTTPException
    ) -> JSONResponse:
        """Handle HTTP exceptions."""
        logger.warning(
            "HTTP exception",
            status_code=exc.status_code,
            detail=exc.detail,
            request_id=getattr(request.state, "request_id", "unknown"),
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "type": "HTTPException",
                    "message": exc.detail,
                    "status_code": exc.status_code,
                }
            }
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(
        request: Request, 
        exc: Exception
    ) -> JSONResponse:
        """Handle all other exceptions."""
        logger.error(
            "Unhandled exception",
            error=str(exc),
            request_id=getattr(request.state, "request_id", "unknown"),
            exc_info=True,
        )
        
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "type": "InternalServerError",
                    "message": "An internal server error occurred",
                    "details": {"error": str(exc)} if settings.debug else {},
                }
            }
        )


# Create the application instance
app = create_app()