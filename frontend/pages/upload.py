"""File upload page with drag-and-drop support and validation."""

import asyncio
import uuid
from typing import Optional
import streamlit as st

from core.logging import get_logger
from core.state import state_manager
from config.settings import get_settings
from services.api_client import get_api_client
from models.ui import ComponentState, UploadProgress
from components.error_boundary import render_error_message
from components.file_uploader import render_file_uploader, save_uploaded_file, render_file_preview

logger = get_logger(__name__)
settings = get_settings()


def render() -> None:
    """Render the file upload page."""
    
    st.markdown("### 上传您的简历文件")
    st.markdown("支持 PDF、Word、文本和图片格式，AI 将自动解析并开始优化分析。")
    
    # Two column layout
    col1, col2 = st.columns([2, 1])
    
    with col1:
        render_upload_section()
    
    with col2:
        render_info_section()
    
    # Show recent uploads
    render_recent_uploads()


def render_upload_section() -> None:
    """Render the main upload section."""
    
    st.subheader("📁 选择文件")
    
    # File uploader
    uploaded_file = st.file_uploader(
        "拖拽文件到此处或点击选择",
        type=settings.upload.allowed_extensions,
        help=f"支持的格式: {', '.join([ext.upper() for ext in settings.upload.allowed_extensions])}，最大 {settings.upload.max_file_size_mb}MB",
        key="resume_uploader"
    )
    
    if uploaded_file:
        render_file_details(uploaded_file)
        
        # Job description input
        st.subheader("🎯 目标职位（可选）")
        
        job_description = st.text_area(
            "职位描述",
            placeholder="粘贴目标职位的JD描述，AI将针对性地优化您的简历...",
            height=120,
            help="提供职位描述可以让AI更精准地优化简历内容和关键词"
        )
        
        # Advanced options
        with st.expander("🔧 高级选项"):
            col1, col2 = st.columns(2)
            
            with col1:
                auto_apply = st.checkbox(
                    "自动应用建议",
                    value=False,
                    help="AI将自动应用低风险的优化建议"
                )
            
            with col2:
                strictness = st.selectbox(
                    "分析严格度",
                    ["标准", "严格", "宽松"],
                    index=0,
                    help="控制AI分析的严格程度"
                )
            
            optimization_focus = st.multiselect(
                "优化重点",
                ["ATS得分", "关键词匹配", "影响力量化", "格式优化", "内容简洁性"],
                default=["ATS得分", "关键词匹配"],
                help="选择希望AI重点优化的方面"
            )
        
        # Upload button
        if st.button("🚀 开始AI优化", type="primary", use_container_width=True):
            start_upload_workflow(
                uploaded_file,
                job_description,
                auto_apply,
                strictness,
                optimization_focus
            )


def render_file_details(uploaded_file) -> None:
    """Render uploaded file details.
    
    Args:
        uploaded_file: Streamlit UploadedFile object
    """
    
    # Validate file
    validation_result = validate_uploaded_file(uploaded_file)
    
    if not validation_result["valid"]:
        render_error_message(
            "文件验证失败",
            validation_result["message"],
            error_type="error"
        )
        return
    
    # File information card
    st.markdown(f"""
    <div class="info-card">
        <h4>📄 文件信息</h4>
        <ul>
            <li><strong>文件名:</strong> {uploaded_file.name}</li>
            <li><strong>文件大小:</strong> {uploaded_file.size / 1024:.1f} KB</li>
            <li><strong>文件类型:</strong> {uploaded_file.type or '未知'}</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    # Preview for images
    if uploaded_file.type and uploaded_file.type.startswith('image'):
        st.image(uploaded_file, caption="简历预览", use_column_width=True)


def render_info_section() -> None:
    """Render information and help section."""
    
    st.subheader("ℹ️ 使用说明")
    
    st.markdown("""
    <div class="info-card">
        <h4>📋 支持格式</h4>
        <ul>
            <li><strong>PDF</strong> - 推荐格式</li>
            <li><strong>Word</strong> (.docx)</li>
            <li><strong>文本</strong> (.txt)</li>
            <li><strong>图片</strong> (.png, .jpg, .jpeg)</li>
        </ul>
        
        <h4>📏 文件要求</h4>
        <ul>
            <li>最大文件大小: 10MB</li>
            <li>建议使用清晰的PDF格式</li>
            <li>确保文本内容可读</li>
        </ul>
        
        <h4>🔒 隐私保护</h4>
        <ul>
            <li>文件安全加密传输</li>
            <li>分析完成后自动删除</li>
            <li>严格的数据保护措施</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    # Example button
    if st.button("📖 查看示例简历", use_container_width=True):
        show_example_resume()


def render_recent_uploads() -> None:
    """Render recent uploads section."""
    
    # Get recent uploads from state
    recent_uploads = state_manager.get_value('workflow', 'recent_uploads', [])
    
    if recent_uploads:
        st.subheader("📝 最近上传")
        
        for upload in recent_uploads[:5]:  # Show last 5
            with st.expander(f"📄 {upload.get('filename', 'Unknown')}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**状态:** {upload.get('status', 'Unknown')}")
                
                with col2:
                    st.write(f"**上传时间:** {upload.get('created_at', 'Unknown')}")
                
                with col3:
                    if upload.get('workflow_id'):
                        if st.button("查看", key=f"view_{upload['workflow_id']}"):
                            state_manager.set_value('workflow', 'current_workflow_id', upload['workflow_id'])
                            state_manager.set_value('app', 'current_page', 'workflow')
                            st.rerun()


def validate_uploaded_file(uploaded_file) -> dict:
    """Validate uploaded file.
    
    Args:
        uploaded_file: Streamlit UploadedFile object
        
    Returns:
        Validation result dictionary
    """
    
    # Check file size
    if uploaded_file.size > settings.upload.max_file_size_bytes:
        return {
            "valid": False,
            "message": f"文件大小 ({uploaded_file.size / 1024 / 1024:.1f}MB) 超过限制 ({settings.upload.max_file_size_mb}MB)"
        }
    
    # Check file extension
    if uploaded_file.name:
        file_ext = uploaded_file.name.split('.')[-1].lower()
        if file_ext not in settings.upload.allowed_extensions:
            return {
                "valid": False,
                "message": f"不支持的文件类型: .{file_ext}"
            }
    
    # Check if file is empty
    if uploaded_file.size == 0:
        return {
            "valid": False,
            "message": "文件为空，请选择有效的文件"
        }
    
    return {"valid": True, "message": "文件验证通过"}


def start_upload_workflow(
    uploaded_file,
    job_description: Optional[str],
    auto_apply: bool,
    strictness: str,
    optimization_focus: list
) -> None:
    """Start the upload and optimization workflow.
    
    Args:
        uploaded_file: Uploaded file object
        job_description: Optional job description
        auto_apply: Whether to auto-apply suggestions
        strictness: Analysis strictness level
        optimization_focus: List of optimization focus areas
    """
    
    try:
        # Show progress
        progress_placeholder = st.empty()
        with progress_placeholder.container():
            st.info("🚀 正在上传文件并启动AI分析...")
            progress_bar = st.progress(0)
        
        # Read file content
        file_content = uploaded_file.read()
        progress_bar.progress(0.2)
        
        # Get API client
        api_client = get_api_client()
        
        # Upload file and start workflow via backend API
        logger.info(f"Starting upload workflow for {uploaded_file.name}")
        
        # Call backend API using synchronous method for Streamlit
        workflow_response = api_client.upload_resume_sync(
            file_content=file_content,
            filename=uploaded_file.name,
            content_type=uploaded_file.type or "application/octet-stream",
            job_description=job_description if job_description else None,
            auto_apply=auto_apply,
            optimization_focus=optimization_focus
        )
        
        progress_bar.progress(1.0)
        
        # Store workflow information from backend response
        workflow_data = {
            "workflow_id": workflow_response.workflow_id,
            "filename": uploaded_file.name,
            "file_size": uploaded_file.size,
            "status": workflow_response.status,
            "progress_percentage": 0.0,
            "created_at": workflow_response.created_at,
            "job_description": job_description,
            "auto_apply": auto_apply,
            "strictness": strictness,
            "optimization_focus": optimization_focus,
            "estimated_completion_minutes": workflow_response.estimated_completion_minutes
        }
        
        # Update state
        workflows = state_manager.get_value('workflow', 'workflows', {})
        workflows[workflow_response.workflow_id] = workflow_data
        state_manager.set_value('workflow', 'workflows', workflows)
        state_manager.set_value('workflow', 'current_workflow_id', workflow_response.workflow_id)
        
        # Add to recent uploads
        recent_uploads = state_manager.get_value('workflow', 'recent_uploads', [])
        recent_uploads.insert(0, workflow_data)
        recent_uploads = recent_uploads[:10]  # Keep only last 10
        state_manager.set_value('workflow', 'recent_uploads', recent_uploads)
        
        # Clear progress and show success
        progress_placeholder.empty()
        
        st.success(f"✅ 文件上传成功！AI分析已启动，工作流ID: {workflow_response.workflow_id[:8]}...")
        
        # Auto-navigate to workflow tracking
        import time
        time.sleep(1)
        state_manager.set_value('app', 'current_page', 'workflow')
        st.rerun()
        
    except Exception as e:
        logger.error("Upload workflow failed", error=str(e), exc_info=True)
        progress_placeholder.empty()
        render_error_message(
            "上传失败",
            f"文件上传过程中出现错误：{str(e)}",
            error_type="error"
        )


def show_example_resume() -> None:
    """Show example resume modal."""
    
    st.markdown("""
    ### 📖 示例简历格式
    
    **推荐的简历结构：**
    
    ```
    姓名
    联系方式 (邮箱、电话、LinkedIn)
    
    专业摘要
    2-3句话概括您的专业背景和核心优势
    
    工作经验
    • 公司名称 | 职位 | 时间
    • 具体成就和量化结果
    • 使用行业关键词
    
    教育背景
    • 学校 | 专业 | 学位 | 时间
    
    技能
    • 技术技能
    • 语言能力
    • 证书认证
    
    项目经验 (可选)
    • 项目名称和描述
    • 使用的技术栈
    • 项目成果
    ```
    
    **优化建议：**
    - 使用行业相关的关键词
    - 量化您的成就 (数字、百分比等)
    - 保持格式简洁清晰
    - 避免使用表格和复杂格式
    """)


if __name__ == "__main__":
    render()