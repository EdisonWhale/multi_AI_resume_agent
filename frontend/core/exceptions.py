"""Custom exceptions for the frontend application.

Well-defined exception hierarchy for better error handling and user experience.
"""

from typing import Any, Dict, Optional


class FrontendError(Exception):
    """Base exception for all frontend errors.
    
    Provides structured error information for consistent error handling.
    """
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_message: Optional[str] = None
    ) -> None:
        """Initialize frontend error.
        
        Args:
            message: Technical error message
            error_code: Unique error code for identification
            details: Additional error details
            user_message: User-friendly error message
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        self.user_message = user_message or self._generate_user_message()
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly error message."""
        return "发生了一个错误，请稍后重试。"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "user_message": self.user_message,
            "details": self.details
        }


class APIError(FrontendError):
    """API communication errors."""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> None:
        """Initialize API error.
        
        Args:
            message: Error message
            status_code: HTTP status code
            response_data: API response data
            **kwargs: Additional arguments for parent class
        """
        # Set status_code BEFORE calling super().__init__
        # because parent class might call _generate_user_message()
        self.status_code = status_code
        self.response_data = response_data or {}
        super().__init__(message, **kwargs)
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for API errors."""
        if not self.status_code or self.status_code == 0:
            return "网络连接错误，请检查网络连接。"
        elif self.status_code == 400:
            return "请求参数有误，请检查输入内容。"
        elif self.status_code == 401:
            return "认证失败，请重新登录。"
        elif self.status_code == 403:
            return "权限不足，无法执行此操作。"
        elif self.status_code == 404:
            return "请求的资源不存在。"
        elif self.status_code == 429:
            return "请求过于频繁，请稍后重试。"
        elif self.status_code == 503:
            return "服务暂时不可用，请稍后重试。"
        elif self.status_code >= 500:
            return "服务器内部错误，请稍后重试。"
        else:
            return "请求失败，请稍后重试。"


class ValidationError(FrontendError):
    """Input validation errors."""
    
    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        **kwargs
    ) -> None:
        """Initialize validation error.
        
        Args:
            message: Error message
            field: Field name that failed validation
            value: Invalid value
            **kwargs: Additional arguments for parent class
        """
        super().__init__(message, **kwargs)
        self.field = field
        self.value = value
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for validation errors."""
        if self.field:
            return f"输入内容有误：{self.field}"
        return "输入内容格式不正确，请检查后重试。"


class FileValidationError(ValidationError):
    """File validation specific errors."""
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for file validation errors."""
        if "size" in self.message.lower():
            return "文件大小超出限制，请选择10MB以内的文件。"
        elif "type" in self.message.lower() or "extension" in self.message.lower():
            return "文件格式不支持，请上传PDF、Word文档或图片文件。"
        elif "empty" in self.message.lower():
            return "文件内容为空，请选择有效的文件。"
        else:
            return "文件验证失败，请选择有效的文件。"


class WorkflowError(FrontendError):
    """Workflow processing errors."""
    
    def __init__(
        self,
        message: str,
        workflow_id: Optional[str] = None,
        step: Optional[str] = None,
        **kwargs
    ) -> None:
        """Initialize workflow error.
        
        Args:
            message: Error message
            workflow_id: Workflow identifier
            step: Current workflow step
            **kwargs: Additional arguments for parent class
        """
        super().__init__(message, **kwargs)
        self.workflow_id = workflow_id
        self.step = step
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for workflow errors."""
        if self.step:
            step_messages = {
                "parsing": "文档解析失败，请确保文件格式正确。",
                "ats_analysis": "ATS分析失败，请稍后重试。",
                "hr_review": "HR审查失败，请稍后重试。",
                "rewrite": "重写建议生成失败，请稍后重试。",
                "fact_check": "事实核查失败，请稍后重试。"
            }
            return step_messages.get(self.step, f"{self.step}步骤执行失败，请稍后重试。")
        return "工作流执行失败，请稍后重试。"


class UIError(FrontendError):
    """UI component errors."""
    
    def __init__(
        self,
        message: str,
        component: Optional[str] = None,
        **kwargs
    ) -> None:
        """Initialize UI error.
        
        Args:
            message: Error message
            component: Component name
            **kwargs: Additional arguments for parent class
        """
        super().__init__(message, **kwargs)
        self.component = component
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for UI errors."""
        return "界面显示异常，请刷新页面重试。"


class CacheError(FrontendError):
    """Cache operation errors."""
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for cache errors."""
        return "缓存操作失败，可能影响加载速度。"


class StateError(FrontendError):
    """State management errors."""
    
    def _generate_user_message(self) -> str:
        """Generate user-friendly message for state errors."""
        return "状态同步失败，请刷新页面。"