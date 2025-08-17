"""Structured logging configuration."""

import logging
import sys
from typing import Any, Dict

import structlog
from structlog.contextvars import merge_contextvars

from .config import settings


def setup_logging() -> None:
    """Configure structured logging for the application."""
    
    # Configure structlog
    structlog.configure(
        processors=[
            merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if not settings.debug
            else structlog.dev.ConsoleRenderer(colors=True),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level),
    )
    
    # Set specific logger levels
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.database.echo else logging.WARNING
    )
    
    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.INFO)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class LoggerMixin:
    """Mixin to add logger property to classes."""
    
    @property
    def logger(self) -> structlog.stdlib.BoundLogger:
        """Get logger instance for this class."""
        return get_logger(self.__class__.__name__)


def log_function_call(
    logger: structlog.stdlib.BoundLogger,
    function_name: str,
    **kwargs: Any
) -> None:
    """Log function call with parameters."""
    logger.info(
        "Function called",
        function=function_name,
        parameters=kwargs
    )


def log_agent_execution(
    logger: structlog.stdlib.BoundLogger,
    agent_name: str,
    workflow_id: str,
    input_data: Dict[str, Any],
    **kwargs: Any
) -> None:
    """Log agent execution details."""
    logger.info(
        "Agent execution started",
        agent=agent_name,
        workflow_id=workflow_id,
        input_size=len(str(input_data)),
        **kwargs
    )


def log_llm_call(
    logger: structlog.stdlib.BoundLogger,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    cost: float,
    duration_ms: int,
    **kwargs: Any
) -> None:
    """Log LLM API call details."""
    logger.info(
        "LLM call completed",
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
        cost_usd=cost,
        duration_ms=duration_ms,
        **kwargs
    )


def log_workflow_event(
    logger: structlog.stdlib.BoundLogger,
    event_type: str,
    workflow_id: str,
    **kwargs: Any
) -> None:
    """Log workflow state change events."""
    logger.info(
        "Workflow event",
        event_type=event_type,
        workflow_id=workflow_id,
        **kwargs
    )