"""Simplified middleware for POC."""

import time
from typing import Callable
from uuid import uuid4

from fastapi import Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from .config import settings
from .logging import get_logger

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


def setup_middleware(app) -> None:
    """Configure basic middleware for POC."""
    
    # CORS middleware (essential for frontend)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Basic middleware for POC
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(SimpleLoggingMiddleware)