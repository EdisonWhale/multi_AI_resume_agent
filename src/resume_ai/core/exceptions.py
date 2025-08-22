"""Custom exception classes for the application."""

from typing import Any, Dict, Optional


class ResumeAIException(Exception):
    """Base exception for Resume AI application."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(ResumeAIException):
    """Raised when input validation fails."""
    pass


class FileProcessingError(ResumeAIException):
    """Raised when file processing fails."""
    pass


class ExtractionError(FileProcessingError):
    """Raised when data extraction fails."""
    pass


class AgentError(ResumeAIException):
    """Base exception for agent-related errors."""
    pass


class AgentExecutionError(AgentError):
    """Raised when agent execution fails."""
    pass


class MatchingError(AgentError):
    """Raised when ATS matching fails."""
    pass


class WorkflowError(ResumeAIException):
    """Raised when workflow execution fails."""
    pass


class DatabaseError(ResumeAIException):
    """Raised when database operations fail."""
    pass


class ExternalServiceError(ResumeAIException):
    """Raised when external service calls fail."""
    pass


class RateLimitExceededError(ResumeAIException):
    """Raised when rate limits are exceeded."""
    pass


class AuthenticationError(ResumeAIException):
    """Raised when authentication fails."""
    pass


class AuthorizationError(ResumeAIException):
    """Raised when authorization fails."""
    pass


class ResourceNotFoundError(ResumeAIException):
    """Raised when requested resource is not found."""
    pass


class ResourceConflictError(ResumeAIException):
    """Raised when resource conflict occurs."""
    pass


class ConversationError(ResumeAIException):
    """Raised when thread operations fail. (Kept for compatibility)"""
    pass