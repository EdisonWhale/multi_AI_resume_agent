"""Application header component."""

import streamlit as st
from core.state import state_manager
from config.settings import get_settings

settings = get_settings()


def render_header() -> None:
    """Render application header."""
    
    # Get current page
    current_page = state_manager.get_value('app', 'current_page', 'upload')
    
    # Page titles
    page_titles = {
        'upload': '📤 文件上传',
        'workflow': '⚙️ 工作流跟踪', 
        'results': '📊 结果查看',
        'dashboard': '📋 管理面板'
    }
    
    # Current page title
    page_title = page_titles.get(current_page, '📄 Resume AI')
    
    # Render header
    header_html = f"""
    <div class="app-header">
        <h1>{page_title}</h1>
        <p style="margin: 0.5rem 0 0 0; opacity: 0.9;">
            使用 AI 技术优化简历，提高 ATS 通过率和求职成功率
        </p>
    </div>
    """
    
    st.markdown(header_html, unsafe_allow_html=True)