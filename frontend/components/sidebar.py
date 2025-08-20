"""Application sidebar with navigation and status information."""

from typing import Dict, Any
import streamlit as st
from streamlit_option_menu import option_menu

from core.logging import get_logger
from core.state import state_manager
from config.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()


def render_sidebar() -> str:
    """Render application sidebar with navigation.
    
    Returns:
        Selected page identifier
    """
    
    with st.sidebar:
        # Application title and logo
        st.markdown("""
        <div style="text-align: center; padding: 1rem 0;">
            <h1 style="margin: 0; color: #667eea;">📄 Resume AI</h1>
            <p style="margin: 0; color: #6c757d; font-size: 0.875rem;">智能简历优化平台</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Navigation menu
        selected_page = render_navigation_menu()
        
        st.divider()
        
        # Status information
        render_status_section()
        
        st.divider()
        
        # Settings and utilities
        render_settings_section()
        
        # Help and support
        render_help_section()
    
    return selected_page


def render_navigation_menu() -> str:
    """Render main navigation menu.
    
    Returns:
        Selected page identifier
    """
    
    # Get current workflow state
    current_workflow_id = state_manager.get_value('workflow', 'current_workflow_id')
    
    # Define menu options
    menu_options = [
        "文件上传",
        "工作流跟踪", 
        "结果查看",
        "管理面板"
    ]
    
    menu_icons = [
        "cloud-upload",
        "gear",
        "eye",
        "grid"
    ]
    
    # Disable certain options based on state
    disabled_options = []
    if not current_workflow_id:
        disabled_options.extend(["工作流跟踪", "结果查看"])
    
    # Get current page from state
    current_page_map = {
        "文件上传": "upload",
        "工作流跟踪": "workflow", 
        "结果查看": "results",
        "管理面板": "dashboard"
    }
    
    reverse_page_map = {v: k for k, v in current_page_map.items()}
    current_page = state_manager.get_value('app', 'current_page', 'upload')
    current_menu_item = reverse_page_map.get(current_page, "文件上传")
    
    # Find current index
    try:
        default_index = menu_options.index(current_menu_item)
    except ValueError:
        default_index = 0
    
    # Render navigation menu
    selected = option_menu(
        menu_title="导航",
        options=menu_options,
        icons=menu_icons,
        menu_icon="list",
        default_index=default_index,
        key="nav_menu",
        styles={
            "container": {"padding": "0"},
            "icon": {"color": "#667eea", "font-size": "16px"},
            "nav-link": {
                "font-size": "14px",
                "text-align": "left",
                "margin": "0px",
                "padding": "8px 12px",
                "--hover-color": "#f8f9fa"
            },
            "nav-link-selected": {
                "background-color": "#667eea",
                "color": "white"
            },
        }
    )
    
    # Show disabled notice if needed
    if selected in disabled_options:
        st.warning(f"请先上传简历文件才能访问「{selected}」")
        return "upload"
    
    # Map back to page identifier
    page = current_page_map.get(selected, "upload")
    
    logger.debug("Navigation selection", selected=selected, page=page)
    
    return page


def render_status_section() -> None:
    """Render application status section."""
    
    st.subheader("📊 状态")
    
    # Get current workflow status
    current_workflow_id = state_manager.get_value('workflow', 'current_workflow_id')
    
    if current_workflow_id:
        # Show current workflow info
        workflows = state_manager.get_value('workflow', 'workflows', {})
        current_workflow = workflows.get(current_workflow_id, {})
        
        status = current_workflow.get('status', 'unknown')
        progress = current_workflow.get('progress_percentage', 0.0)
        
        # Status indicator
        status_colors = {
            'pending': '🟡',
            'running': '🔵', 
            'completed': '🟢',
            'failed': '🔴',
            'cancelled': '⚪'
        }
        
        status_icon = status_colors.get(status, '❓')
        
        st.markdown(f"""
        **当前工作流**  
        {status_icon} {status.title()}  
        进度: {progress:.1f}%
        """)
        
        # Progress bar
        if status in ['pending', 'running']:
            st.progress(progress / 100.0)
    else:
        st.info("暂无活跃的工作流")
    
    # API connection status
    api_status = check_api_connection()
    api_icon = "🟢" if api_status else "🔴"
    api_text = "在线" if api_status else "离线"
    
    st.markdown(f"**API 连接**: {api_icon} {api_text}")
    
    # System info (in development mode)
    if settings.debug:
        st.markdown("**环境**: 🛠️ 开发模式")


def render_settings_section() -> None:
    """Render settings and preferences section."""
    
    st.subheader("⚙️ 设置")
    
    # Theme selection
    current_theme = state_manager.get_value('ui', 'theme', 'light')
    theme_options = ["light", "dark", "auto"]
    theme_labels = ["明亮", "深色", "自动"]
    
    try:
        current_theme_index = theme_options.index(current_theme)
    except ValueError:
        current_theme_index = 0
    
    selected_theme_index = st.selectbox(
        "界面主题",
        range(len(theme_options)),
        index=current_theme_index,
        format_func=lambda x: theme_labels[x],
        key="theme_selector"
    )
    
    selected_theme = theme_options[selected_theme_index]
    if selected_theme != current_theme:
        state_manager.set_value('ui', 'theme', selected_theme)
        st.rerun()
    
    # Auto-refresh setting
    auto_refresh = st.checkbox(
        "自动刷新状态",
        value=state_manager.get_value('ui', 'auto_refresh', True),
        key="auto_refresh_setting"
    )
    
    if auto_refresh != state_manager.get_value('ui', 'auto_refresh', True):
        state_manager.set_value('ui', 'auto_refresh', auto_refresh)
    
    # Language selection (placeholder)
    st.selectbox(
        "语言",
        ["中文", "English"],
        index=0,
        disabled=True,
        help="多语言支持即将推出"
    )


def render_help_section() -> None:
    """Render help and support section."""
    
    st.subheader("❓ 帮助")
    
    with st.expander("使用指南"):
        st.markdown("""
        **快速开始：**
        1. 点击「文件上传」上传简历
        2. 填写目标职位描述（可选）
        3. 启动 AI 优化工作流
        4. 在「工作流跟踪」查看进度
        5. 在「结果查看」审核并应用建议
        
        **支持的文件格式：**
        - PDF 文档 (推荐)
        - Word 文档 (.docx)
        - 纯文本文件 (.txt)
        - 图片文件 (.png, .jpg, .jpeg)
        
        **文件大小限制：** 10MB
        """)
    
    with st.expander("常见问题"):
        st.markdown("""
        **Q: 上传的文件安全吗？**
        A: 是的，所有文件都经过安全加密处理，仅用于简历优化分析。
        
        **Q: AI 分析需要多长时间？**
        A: 通常在 2-5 分钟内完成，具体时间取决于简历复杂度。
        
        **Q: 可以同时处理多个简历吗？**
        A: 目前每次只能处理一个简历，但支持多个版本管理。
        
        **Q: 如何提高 ATS 得分？**
        A: 遵循 AI 建议，重点关注关键词匹配和量化成果。
        """)
    
    # Contact and support links
    st.markdown("""
    **获取支持：**
    - 📧 [技术支持](mailto:support@resume-ai.com)
    - 📚 [完整文档](https://docs.resume-ai.com)
    - 🐛 [报告问题](https://github.com/your-org/resume-ai/issues)
    """)
    
    # Debug information (development mode only)
    if settings.debug:
        with st.expander("🛠️ 调试信息"):
            current_workflow_id = state_manager.get_value('workflow', 'current_workflow_id')
            st.json({
                "session_state_keys": list(st.session_state.keys()),
                "current_workflow_id": current_workflow_id,
                "app_state": state_manager.get_value('app', ''),
                "settings": {
                    "environment": settings.environment,
                    "api_base_url": settings.api.base_url,
                    "debug": settings.debug
                }
            })


def check_api_connection() -> bool:
    """Check if API is accessible.
    
    Returns:
        True if API is accessible
    """
    try:
        # This would make an actual health check in a real implementation
        # For now, just return True
        return True
    except Exception:
        return False