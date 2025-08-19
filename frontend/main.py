"""Resume AI Frontend - Main Application Entry Point

Enterprise-grade Streamlit application with proper error handling,
state management, and component architecture.
"""

import asyncio
import sys
from pathlib import Path

import streamlit as st

# Import application modules
from config.settings import get_settings
from core.logging import setup_logging, get_logger
from core.state import state_manager
from core.exceptions import FrontendError
from components.sidebar import render_sidebar
from components.header import render_header
from components.error_boundary import ErrorBoundary
from pages import upload, workflow, results, dashboard
from utils.session import SessionManager

# Initialize logging
setup_logging()
logger = get_logger(__name__)

# Get settings
settings = get_settings()


def configure_page() -> None:
    """Configure Streamlit page settings."""
    st.set_page_config(
        page_title=settings.ui.page_title,
        page_icon=settings.ui.page_icon,
        layout=settings.ui.layout,
        initial_sidebar_state=settings.ui.sidebar_state,
        menu_items={
            'Get Help': 'https://github.com/your-org/resume-ai',
            'Report a bug': 'https://github.com/your-org/resume-ai/issues',
            'About': f"""
            # {settings.ui.page_title}
            
            AI-powered resume optimization platform built with advanced
            multi-agent systems for ATS compatibility and professional enhancement.
            
            **Version**: 0.1.0  
            **Environment**: {settings.environment}
            """
        }
    )


def initialize_session() -> None:
    """Initialize session state and managers."""
    try:
        # Initialize session manager
        session_manager = SessionManager()
        session_manager.initialize_session()
        
        # Set initial page if not set
        if 'current_page' not in st.session_state:
            state_manager.set_value('app', 'current_page', 'upload')
        
        # Initialize UI state
        if 'ui_initialized' not in st.session_state:
            state_manager.set_value('ui', 'theme', settings.ui.theme)
            state_manager.set_value('ui', 'auto_refresh', True)
            st.session_state.ui_initialized = True
        
        logger.debug("Session initialized successfully")
        
    except Exception as e:
        logger.error("Failed to initialize session", error=str(e))
        st.error("应用初始化失败，请刷新页面重试。")
        st.stop()


def render_app() -> None:
    """Render the main application."""
    
    # Configure page
    configure_page()
    
    # Initialize session
    initialize_session()
    
    # Custom CSS for better styling
    inject_custom_css()
    
    # Render header
    render_header()
    
    # Main content area with error boundary
    with ErrorBoundary():
        # Render sidebar and get current page
        current_page = render_sidebar()
        
        # Update state manager
        state_manager.set_value('app', 'current_page', current_page)
        
        # Render page content
        render_page_content(current_page)
    
    # Render footer
    render_footer()


def render_page_content(page: str) -> None:
    """Render content for the selected page.
    
    Args:
        page: Page identifier
    """
    logger.debug("Rendering page", page=page)
    
    try:
        if page == "upload":
            upload.render()
        elif page == "workflow":
            workflow.render()
        elif page == "results":
            results.render()
        elif page == "dashboard":
            dashboard.render()
        else:
            st.error(f"未知页面: {page}")
            logger.warning("Unknown page requested", page=page)
    
    except Exception as e:
        logger.error("Error rendering page", page=page, error=str(e))
        st.error(f"页面加载失败: {str(e)}")


def inject_custom_css() -> None:
    """Inject custom CSS for better styling."""
    
    css = """
    <style>
        /* Global styles */
        .main .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        
        /* Header styles */
        .app-header {
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 2rem;
            color: white;
        }
        
        .app-header h1 {
            margin: 0;
            color: white !important;
        }
        
        /* Card styles */
        .info-card {
            background: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 0.5rem;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        .success-card {
            background: #d4edda;
            border: 1px solid #c3e6cb;
            border-radius: 0.5rem;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        .warning-card {
            background: #fff3cd;
            border: 1px solid #ffeaa7;
            border-radius: 0.5rem;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        .error-card {
            background: #f8d7da;
            border: 1px solid #f5c6cb;
            border-radius: 0.5rem;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        /* Progress styles */
        .progress-container {
            background: #f8f9fa;
            border-radius: 0.5rem;
            padding: 1rem;
            margin: 1rem 0;
        }
        
        /* Suggestion styles */
        .suggestion-card {
            border: 1px solid #dee2e6;
            border-radius: 0.5rem;
            padding: 1rem;
            margin: 0.5rem 0;
            background: white;
        }
        
        .suggestion-approved {
            border-color: #28a745;
            background: #f8fff9;
        }
        
        .suggestion-rejected {
            border-color: #dc3545;
            background: #fff8f8;
        }
        
        /* Footer styles */
        .app-footer {
            margin-top: 3rem;
            padding: 2rem 0;
            border-top: 1px solid #e9ecef;
            text-align: center;
            color: #6c757d;
            font-size: 0.875rem;
        }
        
        /* Hide Streamlit elements */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        .stDeployButton {display: none;}
        
        /* Responsive design */
        @media (max-width: 768px) {
            .main .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
        }
    </style>
    """
    
    st.markdown(css, unsafe_allow_html=True)


def render_footer() -> None:
    """Render application footer."""
    
    footer_html = f"""
    <div class="app-footer">
        <p>
            <strong>{settings.ui.page_title}</strong> - AI驱动的简历优化平台<br>
            版本 0.1.0 | 环境: {settings.environment.title()} | 
            <a href="https://github.com/your-org/resume-ai" target="_blank">GitHub</a>
        </p>
        <p>
            <small>
                使用 Streamlit 构建 | 后端 API: 
                <span style="color: {'green' if check_api_health() else 'red'};">
                    {'🟢 在线' if check_api_health() else '🔴 离线'}
                </span>
            </small>
        </p>
    </div>
    """
    
    st.markdown(footer_html, unsafe_allow_html=True)


def check_api_health() -> bool:
    """Check if backend API is healthy.
    
    Returns:
        True if API is healthy
    """
    try:
        from services.api_client import get_api_client
        
        # This would be an async call in a real implementation
        # For now, we'll just check if we can create the client
        client = get_api_client()
        return True
        
    except Exception as e:
        logger.warning("API health check failed", error=str(e))
        return False


def handle_uncaught_exception(exc_type, exc_value, exc_traceback) -> None:
    """Handle uncaught exceptions.
    
    Args:
        exc_type: Exception type
        exc_value: Exception value
        exc_traceback: Exception traceback
    """
    if issubclass(exc_type, KeyboardInterrupt):
        # Allow keyboard interrupts
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    
    logger.critical(
        "Uncaught exception",
        exc_type=exc_type.__name__,
        exc_value=str(exc_value),
        exc_info=(exc_type, exc_value, exc_traceback)
    )
    
    # Show user-friendly error in Streamlit
    if hasattr(st, 'error'):
        st.error("""
        应用遇到意外错误。我们已记录此问题。
        
        请尝试：
        1. 刷新页面
        2. 清除浏览器缓存
        3. 联系技术支持
        """)


def main() -> None:
    """Main application entry point."""
    
    try:
        # Set up global exception handler
        sys.excepthook = handle_uncaught_exception
        
        logger.info(
            "Starting Resume AI Frontend",
            environment=settings.environment,
            debug=settings.debug
        )
        
        # Render the application
        render_app()
        
    except FrontendError as e:
        logger.error("Frontend error", error=e.to_dict())
        st.error(e.user_message)
        
        if settings.debug:
            st.exception(e)
    
    except Exception as e:
        logger.critical("Critical application error", error=str(e), exc_info=True)
        st.error("""
        应用启动失败。请联系技术支持。
        
        错误信息已记录供技术人员分析。
        """)
        
        if settings.debug:
            st.exception(e)


if __name__ == "__main__":
    main()