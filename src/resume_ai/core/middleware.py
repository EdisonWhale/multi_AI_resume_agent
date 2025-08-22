"""Simplified middleware for POC."""

import time
import asyncio
from typing import Callable
from uuid import uuid4

from fastapi import Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import settings
from .logging import get_logger
from .exceptions import ConversationError, WorkflowError  # ConversationError kept for Thread error handling

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Add request ID to all requests for basic tracing."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add request ID header."""
        request_id = str(uuid4())
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        
        return response


class SimpleLoggingMiddleware(BaseHTTPMiddleware):
    """Basic request logging for POC."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request details."""
        start_time = time.time()
        request_id = getattr(request.state, "request_id", "unknown")
        
        logger.info(
            "Request",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )
        
        try:
            response = await call_next(request)
            
            process_time = time.time() - start_time
            logger.info(
                "Response",
                request_id=request_id,
                status=response.status_code,
                duration_ms=round(process_time * 1000, 2),
            )
            
            return response
            
        except Exception as e:
            logger.error(
                "Request failed",
                request_id=request_id,
                error=str(e),
                exc_info=True,
            )
            raise


class ThreadErrorMiddleware(BaseHTTPMiddleware):
    """Enhanced error handling middleware for Thread system and LangGraph workflows."""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Handle Thread workflow errors with appropriate responses."""
        request_id = getattr(request.state, "request_id", "unknown")
        
        try:
            response = await call_next(request)
            return response
            
        except asyncio.TimeoutError as e:
            logger.warning(
                "Thread workflow timeout",
                request_id=request_id,
                path=request.url.path,
                error=str(e)
            )
            return JSONResponse(
                status_code=408,
                content={
                    "error": {
                        "type": "ThreadTimeout",
                        "message": "The thread workflow timed out. Please try again.",
                        "request_id": request_id,
                        "suggested_action": "retry_with_shorter_operation"
                    }
                }
            )
            
        except ConversationError as e:  # Kept for Thread error handling
            logger.warning(
                "Thread processing error",
                request_id=request_id,
                path=request.url.path,
                error_code=e.error_code,
                error_message=e.message
            )
            return JSONResponse(
                status_code=400,
                content={
                    "error": {
                        "type": "ThreadError",
                        "code": e.error_code,
                        "message": e.message,
                        "details": e.details,
                        "request_id": request_id
                    }
                }
            )
            
        except WorkflowError as e:
            logger.error(
                "Workflow error",
                request_id=request_id,
                path=request.url.path,
                error_code=e.error_code,
                error_message=e.message
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "type": "WorkflowError",
                        "code": e.error_code,
                        "message": "A workflow execution error occurred. Please try again.",
                        "request_id": request_id,
                        "suggested_action": "contact_support" if "critical" in (e.error_code or "") else "retry"
                    }
                }
            )
            
        except Exception as e:
            # Handle LangGraph specific errors
            error_type = type(e).__name__
            
            if "langgraph" in str(e).lower() or "checkpoint" in str(e).lower():
                logger.error(
                    "LangGraph system error", 
                    request_id=request_id,
                    path=request.url.path,
                    error=str(e),
                    error_type=error_type
                )
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": {
                            "type": "WorkflowSystemError", 
                            "message": "The thread system is temporarily unavailable. Please try again later.",
                            "request_id": request_id,
                            "suggested_action": "retry_later"
                        }
                    }
                )
            
            # Re-raise for the main exception handler
            raise


def setup_middleware(app) -> None:
    """Configure middleware for Thread-enhanced application."""
    
    # CORS middleware (essential for client applications)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Enhanced middleware stack
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(SimpleLoggingMiddleware)
    app.add_middleware(ThreadErrorMiddleware)