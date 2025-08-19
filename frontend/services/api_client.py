"""Enterprise-grade API client with comprehensive error handling and caching.

Provides robust HTTP communication with the backend API, including
retry logic, circuit breaker pattern, and intelligent caching.
"""

import time
import asyncio
from typing import Any, Dict, List, Optional, Union, BinaryIO
from dataclasses import dataclass, field
from enum import Enum
import json

import httpx
import streamlit as st

from config.settings import get_settings
from core.logging import get_logger, log_api_call
from core.exceptions import APIError, ValidationError
from core.cache import cache_manager
from models.api import *

logger = get_logger(__name__)


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreaker:
    """Circuit breaker for API fault tolerance."""
    
    failure_threshold: int = 5
    recovery_timeout: float = 60.0
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: float = field(default_factory=time.time)
    
    def can_execute(self) -> bool:
        """Check if request can be executed."""
        if self.state == CircuitState.CLOSED:
            return True
        elif self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                return True
            return False
        else:  # HALF_OPEN
            return True
    
    def record_success(self) -> None:
        """Record successful request."""
        self.failure_count = 0
        self.state = CircuitState.CLOSED
    
    def record_failure(self) -> None:
        """Record failed request."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN


class APIClient:
    """Enterprise-grade API client with fault tolerance and caching."""
    
    def __init__(self) -> None:
        """Initialize API client."""
        self.settings = get_settings()
        self.base_url = self.settings.api.full_url
        self.timeout = self.settings.api.timeout_seconds
        self.max_retries = self.settings.api.max_retries
        self.retry_delay = self.settings.api.retry_delay
        
        # Circuit breaker for fault tolerance
        self.circuit_breaker = CircuitBreaker()
        
        # HTTP client configurations for both sync and async
        client_config = {
            "base_url": self.base_url,
            "timeout": self.timeout,
            "headers": {
                "User-Agent": "Resume-AI-Frontend/0.1.0"
            }
        }
        
        # Synchronous client
        self.client = httpx.Client(**client_config)
        # Async client for async operations
        self.async_client = httpx.AsyncClient(**client_config)
        
        logger.info(
            "API client initialized",
            base_url=self.base_url,
            timeout=self.timeout,
            max_retries=self.max_retries
        )
    
    def _make_request_sync(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, BinaryIO]] = None,
        params: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        cache_ttl: Optional[float] = None
    ) -> Dict[str, Any]:
        """Make synchronous HTTP request with comprehensive error handling."""
        
        # Check circuit breaker
        if not self.circuit_breaker.can_execute():
            raise APIError(
                "Service temporarily unavailable",
                status_code=503,
                error_code="CIRCUIT_BREAKER_OPEN",
                user_message="服务暂时不可用，请稍后重试"
            )
        
        # Check cache for GET requests
        if method.upper() == "GET" and cache_key:
            cached_response = cache_manager.get("api_responses", cache_key)
            if cached_response is not None:
                logger.debug("API cache hit", endpoint=endpoint, cache_key=cache_key)
                return cached_response
        
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        start_time = time.time()
        
        # Prepare request
        kwargs = {
            "params": params,
            "timeout": self.timeout
        }
        
        if files:
            # For file uploads, don't set JSON content type
            kwargs["files"] = files
            if data:
                kwargs["data"] = data
        elif data:
            kwargs["json"] = data
        
        last_exception = None
        
        # Retry logic
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(
                    "Making API request",
                    method=method,
                    url=url,
                    attempt=attempt + 1
                )
                
                response = self.client.request(method, url, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                
                # Log API call
                bound_logger = logger.bind(**log_api_call(
                    method=method,
                    url=url,
                    status_code=response.status_code,
                    duration_ms=duration_ms
                ))
                
                if response.is_success:
                        # Success - record and parse response
                        self.circuit_breaker.record_success()
                        
                        try:
                            response_data = response.json()
                        except json.JSONDecodeError:
                            response_data = {"message": response.text}
                        
                        # Cache successful GET responses
                        if method.upper() == "GET" and cache_key:
                            cache_manager.set(
                                "api_responses",
                                cache_key,
                                response_data,
                                cache_ttl
                            )
                        
                        logger.info("API request successful")
                        return response_data
                    
                else:
                        # Handle HTTP errors
                        try:
                            error_data = response.json()
                            error_message = error_data.get("message", "API request failed")
                            error_details = error_data.get("details", {})
                        except json.JSONDecodeError:
                            error_message = f"HTTP {response.status_code}: {response.text}"
                            error_details = {}
                        
                        api_error = APIError(
                            message=error_message,
                            status_code=response.status_code,
                            response_data=error_data if 'error_data' in locals() else {},
                            error_code=f"HTTP_{response.status_code}",
                            details=error_details
                        )
                        
                        # Don't retry on client errors (4xx)
                        if 400 <= response.status_code < 500:
                            self.circuit_breaker.record_failure()
                            logger.error("API client error", error=str(api_error))
                            raise api_error
                        
                        # Retry on server errors (5xx)
                        last_exception = api_error
                        logger.warning(
                            "API server error, retrying",
                            status_code=response.status_code,
                            attempt=attempt + 1
                        )
            
            except httpx.RequestError as e:
                # Network/connection errors
                last_exception = APIError(
                    message=f"Network error: {str(e)}",
                    status_code=0,  # Indicate network/connection error
                    error_code="NETWORK_ERROR",
                    details={"original_error": str(e)}
                )
                
                logger.warning(
                    "API network error, retrying",
                    error=str(e),
                    attempt=attempt + 1
                )
            
            except Exception as e:
                # Unexpected errors
                last_exception = APIError(
                    message=f"Unexpected error: {str(e)}",
                    status_code=0,  # Indicate client-side error
                    error_code="UNEXPECTED_ERROR",
                    details={"original_error": str(e)}
                )
                
                logger.error(
                    "Unexpected API error",
                    error=str(e),
                    attempt=attempt + 1
                )
            
            # Wait before retry (with exponential backoff)
            if attempt < self.max_retries:
                delay = self.retry_delay * (2 ** attempt)
                logger.debug("Waiting before retry", delay=delay)
                time.sleep(delay)
        
        # All retries exhausted
        self.circuit_breaker.record_failure()
        
        if last_exception:
            logger.error("API request failed after all retries")
            raise last_exception
        else:
            raise APIError(
                "API request failed after all retries",
                status_code=0,  # Indicate client-side retry exhaustion
                error_code="MAX_RETRIES_EXCEEDED"
            )

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, BinaryIO]] = None,
        params: Optional[Dict[str, Any]] = None,
        cache_key: Optional[str] = None,
        cache_ttl: Optional[float] = None
    ) -> Dict[str, Any]:
        """Make HTTP request with comprehensive error handling.
        
        Args:
            method: HTTP method
            endpoint: API endpoint
            data: Request data
            files: File uploads
            params: Query parameters
            cache_key: Cache key for GET requests
            cache_ttl: Cache TTL in seconds
            
        Returns:
            Response data
            
        Raises:
            APIError: For API-related errors
        """
        # Check circuit breaker
        if not self.circuit_breaker.can_execute():
            raise APIError(
                "Service temporarily unavailable",
                status_code=503,
                error_code="CIRCUIT_BREAKER_OPEN",
                user_message="服务暂时不可用，请稍后重试"
            )
        
        # Check cache for GET requests
        if method.upper() == "GET" and cache_key:
            cached_response = cache_manager.get("api_responses", cache_key)
            if cached_response is not None:
                logger.debug("API cache hit", endpoint=endpoint, cache_key=cache_key)
                return cached_response
        
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        start_time = time.time()
        
        # Prepare request
        kwargs = {
            "params": params,
            "timeout": self.timeout
        }
        
        if files:
            # For file uploads, don't set JSON content type
            kwargs["files"] = files
            if data:
                kwargs["data"] = data
        elif data:
            kwargs["json"] = data
        
        last_exception = None
        
        # Retry logic
        for attempt in range(self.max_retries + 1):
            try:
                logger.debug(
                    "Making API request",
                    method=method,
                    url=url,
                    attempt=attempt + 1
                )
                
                response = await self.async_client.request(method, url, **kwargs)
                duration_ms = (time.time() - start_time) * 1000
                
                # Log API call
                bound_logger = logger.bind(**log_api_call(
                    method=method,
                    url=url,
                    status_code=response.status_code,
                    duration_ms=duration_ms
                ))
                
                if response.is_success:
                        # Success - record and parse response
                        self.circuit_breaker.record_success()
                        
                        try:
                            response_data = response.json()
                        except json.JSONDecodeError:
                            response_data = {"message": response.text}
                        
                        # Cache successful GET responses
                        if method.upper() == "GET" and cache_key:
                            cache_manager.set(
                                "api_responses",
                                cache_key,
                                response_data,
                                cache_ttl
                            )
                        
                        logger.info("API request successful")
                        return response_data
                    
                else:
                        # Handle HTTP errors
                        try:
                            error_data = response.json()
                            error_message = error_data.get("message", "API request failed")
                            error_details = error_data.get("details", {})
                        except json.JSONDecodeError:
                            error_message = f"HTTP {response.status_code}: {response.text}"
                            error_details = {}
                        
                        api_error = APIError(
                            message=error_message,
                            status_code=response.status_code,
                            response_data=error_data if 'error_data' in locals() else {},
                            error_code=f"HTTP_{response.status_code}",
                            details=error_details
                        )
                        
                        # Don't retry on client errors (4xx)
                        if 400 <= response.status_code < 500:
                            self.circuit_breaker.record_failure()
                            logger.error("API client error", error=str(api_error))
                            raise api_error
                        
                        # Retry on server errors (5xx)
                        last_exception = api_error
                        logger.warning(
                            "API server error, retrying",
                            status_code=response.status_code,
                            attempt=attempt + 1
                        )
            
            except httpx.RequestError as e:
                # Network/connection errors
                last_exception = APIError(
                    message=f"Network error: {str(e)}",
                    status_code=0,  # Indicate network/connection error
                    error_code="NETWORK_ERROR",
                    details={"original_error": str(e)}
                )
                
                logger.warning(
                    "API network error, retrying",
                    error=str(e),
                    attempt=attempt + 1
                )
            
            except Exception as e:
                # Unexpected errors
                last_exception = APIError(
                    message=f"Unexpected error: {str(e)}",
                    status_code=0,  # Indicate client-side error
                    error_code="UNEXPECTED_ERROR",
                    details={"original_error": str(e)}
                )
                
                logger.error(
                    "Unexpected API error",
                    error=str(e),
                    attempt=attempt + 1
                )
            
            # Wait before retry (with exponential backoff)
            if attempt < self.max_retries:
                delay = self.retry_delay * (2 ** attempt)
                logger.debug("Waiting before retry", delay=delay)
                await asyncio.sleep(delay)
        
        # All retries exhausted
        self.circuit_breaker.record_failure()
        
        if last_exception:
            logger.error("API request failed after all retries")
            raise last_exception
        else:
            raise APIError(
                "API request failed after all retries",
                status_code=0,  # Indicate client-side retry exhaustion
                error_code="MAX_RETRIES_EXCEEDED"
            )
    
    # File Upload Methods
    
    def upload_resume_sync(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        job_description: Optional[str] = None,
        auto_apply: bool = False,
        optimization_focus: Optional[List[str]] = None
    ) -> WorkflowResponse:
        """Upload resume and start workflow (synchronous).
        
        Args:
            file_content: File content bytes
            filename: Original filename
            content_type: MIME content type
            job_description: Optional job description
            auto_apply: Auto-apply AI suggestions
            optimization_focus: Optimization focus areas
            
        Returns:
            Workflow response with workflow ID
        """
        files = {
            "file": (filename, file_content, content_type)
        }
        
        data = {}
        if job_description:
            data["job_description"] = job_description
        if auto_apply:
            data["auto_apply_patches"] = auto_apply
        if optimization_focus:
            data["optimization_focus"] = json.dumps(optimization_focus)
        
        response_data = self._make_request_sync(
            "POST",
            "/workflow/upload",
            data=data,
            files=files
        )
        
        return WorkflowResponse(**response_data)

    async def upload_resume(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        job_description: Optional[str] = None,
        auto_apply: bool = False,
        optimization_focus: Optional[List[str]] = None
    ) -> WorkflowResponse:
        """Upload resume and start workflow.
        
        Args:
            file_content: File content bytes
            filename: Original filename
            content_type: MIME content type
            job_description: Optional job description
            auto_apply: Auto-apply AI suggestions
            optimization_focus: Optimization focus areas
            
        Returns:
            Workflow response with workflow ID
        """
        files = {
            "file": (filename, file_content, content_type)
        }
        
        data = {}
        if job_description:
            data["job_description"] = job_description
        if auto_apply:
            data["auto_apply_patches"] = auto_apply
        if optimization_focus:
            data["optimization_focus"] = json.dumps(optimization_focus)
        
        response_data = await self._make_request(
            "POST",
            "/workflow/upload",
            data=data,
            files=files
        )
        
        return WorkflowResponse(**response_data)
    
    # Workflow Methods
    
    def get_workflow_status_sync(self, workflow_id: str) -> WorkflowTrace:
        """Get workflow status and trace (synchronous).
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Workflow trace with current status
        """
        cache_key = f"workflow_status:{workflow_id}"
        
        response_data = self._make_request_sync(
            "GET",
            f"/workflow/{workflow_id}",
            cache_key=cache_key,
            cache_ttl=10.0  # Cache for 10 seconds
        )
        
        # Convert agents from dict list to AgentExecution objects
        if "agents" in response_data and response_data["agents"]:
            from models.api import AgentExecution
            response_data["agents"] = [
                AgentExecution(**agent) for agent in response_data["agents"]
            ]
        
        return WorkflowTrace(**response_data)
    
    async def get_workflow_status(self, workflow_id: str) -> WorkflowTrace:
        """Get workflow status and trace.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Workflow trace with current status
        """
        cache_key = f"workflow_status:{workflow_id}"
        
        response_data = await self._make_request(
            "GET",
            f"/workflow/{workflow_id}",
            cache_key=cache_key,
            cache_ttl=10.0  # Cache for 10 seconds
        )
        
        # Convert agents from dict list to AgentExecution objects
        if "agents" in response_data and response_data["agents"]:
            from models.api import AgentExecution
            response_data["agents"] = [
                AgentExecution(**agent) for agent in response_data["agents"]
            ]
        
        return WorkflowTrace(**response_data)
    
    async def apply_patch(
        self,
        workflow_id: str,
        patch_id: str,
        approved: bool,
        user_comment: Optional[str] = None
    ) -> Dict[str, Any]:
        """Apply or reject a patch suggestion.
        
        Args:
            workflow_id: Workflow identifier
            patch_id: Patch identifier
            approved: Whether patch is approved
            user_comment: Optional user comment
            
        Returns:
            Application result
        """
        data = {
            "patch_id": patch_id,
            "approved": approved
        }
        
        if user_comment:
            data["user_comment"] = user_comment
        
        return await self._make_request(
            "POST",
            f"/workflow/{workflow_id}/apply-patch",
            data=data
        )
    
    async def pause_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Pause a running workflow.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Pause result
        """
        return await self._make_request(
            "POST",
            f"/workflow/{workflow_id}/pause"
        )
    
    async def resume_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Resume a paused workflow.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Resume result
        """
        return await self._make_request(
            "POST",
            f"/workflow/{workflow_id}/resume"
        )
    
    async def cancel_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Cancel a workflow.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            Cancellation result
        """
        return await self._make_request(
            "POST",
            f"/workflow/{workflow_id}/cancel"
        )
    
    # Resume Management Methods
    
    async def list_resumes(
        self,
        limit: int = 20,
        offset: int = 0
    ) -> ResumeListResponse:
        """List user resumes.
        
        Args:
            limit: Maximum results to return
            offset: Results offset
            
        Returns:
            List of resume metadata
        """
        params = {"limit": limit, "offset": offset}
        cache_key = f"resumes:list:{limit}:{offset}"
        
        response_data = await self._make_request(
            "GET",
            "/resume",
            params=params,
            cache_key=cache_key,
            cache_ttl=60.0  # Cache for 1 minute
        )
        
        return ResumeListResponse(**response_data)
    
    async def get_resume(self, resume_id: str) -> ResumeMetadata:
        """Get resume metadata.
        
        Args:
            resume_id: Resume identifier
            
        Returns:
            Resume metadata
        """
        cache_key = f"resume:{resume_id}"
        
        response_data = await self._make_request(
            "GET",
            f"/resume/{resume_id}",
            cache_key=cache_key,
            cache_ttl=300.0  # Cache for 5 minutes
        )
        
        return ResumeMetadata(**response_data)
    
    async def delete_resume(self, resume_id: str) -> Dict[str, Any]:
        """Delete a resume.
        
        Args:
            resume_id: Resume identifier
            
        Returns:
            Deletion result
        """
        # Clear related cache entries
        cache_manager.delete("api_responses", f"resume:{resume_id}")
        
        return await self._make_request(
            "DELETE",
            f"/resume/{resume_id}"
        )
    
    async def export_resume(
        self,
        resume_id: str,
        version_id: str,
        format: str = "pdf"
    ) -> bytes:
        """Export resume in specified format.
        
        Args:
            resume_id: Resume identifier
            version_id: Version identifier
            format: Export format (pdf, docx, txt)
            
        Returns:
            Exported file content
        """
        params = {"format": format}
        
        # For binary responses, we need a different approach
        url = f"{self.base_url}/resume/{resume_id}/export/{version_id}"
        
        try:
            response = self.client.get(url, params=params)
            response.raise_for_status()
            return response.content
        
        except httpx.HTTPStatusError as e:
            raise APIError(
                f"Export failed: HTTP {e.response.status_code}",
                status_code=e.response.status_code,
                error_code="EXPORT_FAILED"
            )
        except Exception as e:
            raise APIError(
                f"Export failed: {str(e)}",
                status_code=0,  # Indicate client-side export error
                error_code="EXPORT_ERROR",
                details={"original_error": str(e)}
            )
    
    # Health and Utility Methods
    
    async def health_check(self) -> Dict[str, Any]:
        """Check API health.
        
        Returns:
            Health status
        """
        try:
            # Health endpoint is outside the API prefix
            health_url = f"{self.settings.api.base_url}/health"
            response = self.client.get(health_url, timeout=self.timeout)
            
            if response.is_success:
                try:
                    return response.json()
                except json.JSONDecodeError:
                    return {"status": "healthy", "message": response.text}
            else:
                return {"status": "unhealthy", "error": f"HTTP {response.status_code}"}
        except Exception as e:
            logger.error("Health check failed", error=str(e))
            return {"status": "unhealthy", "error": str(e)}
    
    def get_circuit_breaker_status(self) -> Dict[str, Any]:
        """Get circuit breaker status.
        
        Returns:
            Circuit breaker state and metrics
        """
        return {
            "state": self.circuit_breaker.state.value,
            "failure_count": self.circuit_breaker.failure_count,
            "last_failure_time": self.circuit_breaker.last_failure_time,
            "can_execute": self.circuit_breaker.can_execute()
        }
    
    def reset_circuit_breaker(self) -> None:
        """Reset circuit breaker to closed state."""
        self.circuit_breaker.state = CircuitState.CLOSED
        self.circuit_breaker.failure_count = 0
        logger.info("Circuit breaker reset")
    
    def close(self) -> None:
        """Close HTTP clients."""
        self.client.close()
        if hasattr(self, 'async_client'):
            asyncio.create_task(self.async_client.aclose())
        logger.info("API client closed")


# Global API client instance
_api_client: Optional[APIClient] = None


def get_api_client() -> APIClient:
    """Get global API client instance.
    
    Returns:
        API client instance
    """
    global _api_client
    
    if _api_client is None:
        _api_client = APIClient()
    
    return _api_client