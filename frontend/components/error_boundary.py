"""Error boundary component for graceful error handling."""

import streamlit as st
from contextlib import contextmanager
from typing import Generator

from core.logging import get_logger
from core.exceptions import FrontendError

logger = get_logger(__name__)


@contextmanager
def ErrorBoundary() -> Generator[None, None, None]:
    """Context manager for error boundary functionality.
    
    Catches and handles errors gracefully with user-friendly messages.
    """
    
    try:
        yield
        
    except FrontendError as e:
        logger.error("Frontend error caught by boundary", error=e.to_dict())
        
        st.error(f"❌ {e.user_message}")
        
        if hasattr(e, 'details') and e.details:
            with st.expander("错误详情"):
                st.json(e.details)
    
    except Exception as e:
        logger.error("Unexpected error caught by boundary", error=str(e), exc_info=True)
        
        st.error("""
        ❌ 应用遇到意外错误
        
        请尝试：
        - 刷新页面
        - 清除浏览器缓存
        - 检查网络连接
        
        如果问题持续存在，请联系技术支持。
        """)
        
        with st.expander("技术信息"):
            st.code(f"Error: {type(e).__name__}: {str(e)}")


def render_error_message(
    title: str,
    message: str,
    error_type: str = "error",
    show_details: bool = False,
    details: dict = None
) -> None:
    """Render standardized error message.
    
    Args:
        title: Error title
        message: Error message
        error_type: Type of error (error, warning, info)
        show_details: Whether to show error details
        details: Error details dictionary
    """
    
    # Choose appropriate Streamlit function
    if error_type == "warning":
        st.warning(f"⚠️ **{title}**\n\n{message}")
    elif error_type == "info":
        st.info(f"ℹ️ **{title}**\n\n{message}")
    else:
        st.error(f"❌ **{title}**\n\n{message}")
    
    # Show details if provided
    if show_details and details:
        with st.expander("详细信息"):
            st.json(details)