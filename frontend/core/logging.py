"""Structured logging configuration for the frontend application.

Provides consistent logging across all frontend components with proper formatting
and context management.
"""

import logging
import sys
from typing import Any, Dict, Optional
from pathlib import Path

import structlog
from structlog.typing import FilteringBoundLogger

from config.settings import get_settings


def setup_logging() -> None:
    """Set up structured logging configuration.
    
    Configures both standard logging and structlog for consistent
    log formatting and context management.
    """
    settings = get_settings()
    
    # Configure standard logging
    log_level = getattr(logging, settings.logging.level)
    
    # Create formatter
    formatter = logging.Formatter(settings.logging.format)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Add file handler if enabled
    if settings.logging.enable_file_logging and settings.logging.log_file_path:
        log_file = Path(settings.logging.log_file_path)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.dev.ConsoleRenderer(colors=True)
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.WriteLoggerFactory(),
        cache_logger_on_first_use=True,
    )


class ContextLogger:
    """Logger with automatic context management."""
    
    def __init__(self, name: str) -> None:
        """Initialize context logger.
        
        Args:
            name: Logger name
        """
        self.name = name
        self._logger: FilteringBoundLogger = structlog.get_logger(name)
    
    def bind(self, **kwargs: Any) -> "ContextLogger":
        """Bind context variables to logger.
        
        Args:
            **kwargs: Context variables to bind
            
        Returns:
            New logger instance with bound context
        """
        new_logger = ContextLogger(self.name)
        new_logger._logger = self._logger.bind(**kwargs)
        return new_logger
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message.
        
        Args:
            message: Log message
            **kwargs: Additional context
        """
        self._logger.debug(message, **kwargs)
    
    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message.
        
        Args:
            message: Log message
            **kwargs: Additional context
        """
        self._logger.info(message, **kwargs)
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message.
        
        Args:
            message: Log message
            **kwargs: Additional context
        """
        self._logger.warning(message, **kwargs)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message.
        
        Args:
            message: Log message
            **kwargs: Additional context
        """
        self._logger.error(message, **kwargs)
    
    def critical(self, message: str, **kwargs: Any) -> None:
        """Log critical message.
        
        Args:
            message: Log message
            **kwargs: Additional context
        """
        self._logger.critical(message, **kwargs)
    
    def exception(self, message: str, **kwargs: Any) -> None:
        """Log exception with traceback.
        
        Args:
            message: Log message
            **kwargs: Additional context
        """
        self._logger.exception(message, **kwargs)


def get_logger(name: str) -> ContextLogger:
    """Get logger instance for given name.
    
    Args:
        name: Logger name (typically module name)
        
    Returns:
        Configured logger instance
    """
    return ContextLogger(name)


class LogContext:
    """Context manager for temporary log context."""
    
    def __init__(self, logger: ContextLogger, **context: Any) -> None:
        """Initialize log context.
        
        Args:
            logger: Logger instance
            **context: Context variables
        """
        self.logger = logger
        self.context = context
        self.original_logger: Optional[ContextLogger] = None
    
    def __enter__(self) -> ContextLogger:
        """Enter context and bind variables."""
        self.original_logger = self.logger
        return self.logger.bind(**self.context)
    
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit context and restore original logger."""
        # Context is automatically restored when the bound logger goes out of scope
        pass


def log_function_call(func_name: str, **kwargs: Any) -> Dict[str, Any]:
    """Create log context for function calls.
    
    Args:
        func_name: Function name
        **kwargs: Function arguments
        
    Returns:
        Log context dictionary
    """
    return {
        "function": func_name,
        "args": {k: v for k, v in kwargs.items() if not k.startswith("_")}
    }


def log_api_call(
    method: str,
    url: str,
    status_code: Optional[int] = None,
    duration_ms: Optional[float] = None,
    **kwargs: Any
) -> Dict[str, Any]:
    """Create log context for API calls.
    
    Args:
        method: HTTP method
        url: Request URL
        status_code: Response status code
        duration_ms: Request duration in milliseconds
        **kwargs: Additional context
        
    Returns:
        Log context dictionary
    """
    context = {
        "api_method": method,
        "api_url": url,
        **kwargs
    }
    
    if status_code is not None:
        context["status_code"] = status_code
    
    if duration_ms is not None:
        context["duration_ms"] = duration_ms
    
    return context


def log_user_action(
    action: str,
    component: Optional[str] = None,
    **kwargs: Any
) -> Dict[str, Any]:
    """Create log context for user actions.
    
    Args:
        action: User action
        component: UI component
        **kwargs: Additional context
        
    Returns:
        Log context dictionary
    """
    context = {
        "user_action": action,
        **kwargs
    }
    
    if component:
        context["component"] = component
    
    return context