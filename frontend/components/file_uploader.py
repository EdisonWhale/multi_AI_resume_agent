"""File upload component with drag-and-drop support."""

import os
import tempfile
from typing import Optional, Any, Callable
import streamlit as st

from core.logging import get_logger
from core.exceptions import ValidationError, UIError
from config.settings import get_settings
from utils.validators import validate_uploaded_file, sanitize_filename
from utils.formatters import format_file_size

logger = get_logger(__name__)
settings = get_settings()


def render_file_uploader(
    label: str = "选择简历文件",
    help_text: Optional[str] = None,
    accept_multiple_files: bool = False,
    key: Optional[str] = None,
    on_upload: Optional[Callable[[Any], None]] = None
) -> Optional[Any]:
    """Render file uploader component with validation.
    
    Args:
        label: Upload button label
        help_text: Help text to display
        accept_multiple_files: Whether to accept multiple files
        key: Streamlit component key
        on_upload: Callback function when file is uploaded
        
    Returns:
        Uploaded file object or None
    """
    
    try:
        # Create upload section
        st.markdown("### 📤 文件上传")
        
        # Display upload instructions
        if help_text:
            st.info(help_text)
        else:
            st.info(
                f"支持的文件格式: {', '.join(settings.upload.allowed_extensions)} | "
                f"最大文件大小: {settings.upload.max_file_size_mb}MB"
            )
        
        # File uploader widget
        uploaded_file = st.file_uploader(
            label,
            type=settings.upload.allowed_extensions,
            accept_multiple_files=accept_multiple_files,
            key=key,
            help="拖拽文件到这里或点击选择文件"
        )
        
        if uploaded_file is not None:
            # Validate uploaded file
            try:
                validate_uploaded_file(uploaded_file)
                
                # Display file information
                render_file_info(uploaded_file)
                
                # Call upload callback if provided
                if on_upload:
                    on_upload(uploaded_file)
                
                return uploaded_file
                
            except ValidationError as e:
                st.error(f"❌ 文件验证失败: {e.user_message}")
                return None
            except Exception as e:
                logger.error("File upload error", error=str(e))
                st.error("❌ 文件上传失败，请重试")
                return None
        
        return None
        
    except Exception as e:
        logger.error("File uploader render error", error=str(e))
        raise UIError("文件上传组件渲染失败") from e


def render_file_info(uploaded_file: Any) -> None:
    """Render uploaded file information.
    
    Args:
        uploaded_file: Streamlit UploadedFile object
    """
    
    try:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("文件名", uploaded_file.name)
        
        with col2:
            st.metric("文件大小", format_file_size(uploaded_file.size))
        
        with col3:
            file_extension = os.path.splitext(uploaded_file.name)[1].upper()
            st.metric("文件类型", file_extension)
        
        # Success message
        st.success("✅ 文件上传成功！")
        
    except Exception as e:
        logger.error("File info render error", error=str(e))
        st.warning("⚠️ 无法显示文件信息")


def render_drag_drop_uploader(
    label: str = "拖拽文件到这里",
    height: int = 200,
    key: Optional[str] = None
) -> Optional[Any]:
    """Render drag-and-drop style file uploader.
    
    Args:
        label: Upload area label
        height: Upload area height in pixels
        key: Streamlit component key
        
    Returns:
        Uploaded file object or None
    """
    
    try:
        # Create styled upload area
        st.markdown(f"""
        <div style="
            border: 2px dashed #ccc;
            border-radius: 10px;
            padding: 20px;
            text-align: center;
            height: {height}px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 20px 0;
            background-color: #f9f9f9;
        ">
            <div>
                <h3 style="color: #666; margin: 10px 0;">📁 {label}</h3>
                <p style="color: #888; margin: 5px 0;">
                    支持: {', '.join(settings.upload.allowed_extensions)}
                </p>
                <p style="color: #888; margin: 5px 0;">
                    最大: {settings.upload.max_file_size_mb}MB
                </p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # File uploader (hidden under the styled area)
        uploaded_file = st.file_uploader(
            "选择文件",
            type=settings.upload.allowed_extensions,
            key=key,
            label_visibility="collapsed"
        )
        
        return uploaded_file
        
    except Exception as e:
        logger.error("Drag-drop uploader render error", error=str(e))
        return None


def save_uploaded_file(uploaded_file: Any, target_dir: Optional[str] = None) -> str:
    """Save uploaded file to disk.
    
    Args:
        uploaded_file: Streamlit UploadedFile object
        target_dir: Target directory (uses temp dir if None)
        
    Returns:
        Path to saved file
        
    Raises:
        ValidationError: If file validation fails
    """
    
    try:
        # Validate file first
        validate_uploaded_file(uploaded_file)
        
        # Sanitize filename
        safe_filename = sanitize_filename(uploaded_file.name)
        
        # Determine target directory
        if target_dir is None:
            target_dir = tempfile.mkdtemp()
        
        # Create target directory if it doesn't exist
        os.makedirs(target_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(target_dir, safe_filename)
        
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        logger.info(
            "File saved successfully",
            filename=safe_filename,
            file_path=file_path,
            file_size=uploaded_file.size
        )
        
        return file_path
        
    except ValidationError:
        raise
    except Exception as e:
        logger.error("File save error", error=str(e), filename=uploaded_file.name)
        raise UIError("文件保存失败") from e


def render_file_preview(uploaded_file: Any, max_lines: int = 10) -> None:
    """Render file content preview.
    
    Args:
        uploaded_file: Streamlit UploadedFile object
        max_lines: Maximum lines to preview for text files
    """
    
    try:
        file_extension = os.path.splitext(uploaded_file.name)[1].lower()
        
        with st.expander("📋 文件预览"):
            if file_extension == '.txt':
                # Preview text content
                try:
                    content = uploaded_file.read().decode('utf-8')
                    lines = content.split('\n')
                    
                    if len(lines) > max_lines:
                        preview_lines = lines[:max_lines]
                        preview_content = '\n'.join(preview_lines)
                        st.text_area(
                            "文本内容预览",
                            value=preview_content,
                            height=200,
                            disabled=True
                        )
                        st.info(f"显示前{max_lines}行，共{len(lines)}行")
                    else:
                        st.text_area(
                            "文本内容",
                            value=content,
                            height=200,
                            disabled=True
                        )
                    
                    # Reset file pointer
                    uploaded_file.seek(0)
                    
                except UnicodeDecodeError:
                    st.warning("⚠️ 无法预览：文件编码不正确")
                except Exception as e:
                    st.error("❌ 预览失败")
                    logger.error("Text preview error", error=str(e))
            
            elif file_extension in ['.pdf', '.docx']:
                st.info("📄 PDF/DOCX文件预览功能开发中...")
                
            elif file_extension.lower() in ['.png', '.jpg', '.jpeg']:
                # Display image
                st.image(uploaded_file, caption=uploaded_file.name)
                
            else:
                st.info("❓ 不支持预览此文件类型")
    
    except Exception as e:
        logger.error("File preview error", error=str(e))
        st.warning("⚠️ 无法生成文件预览")


def render_upload_progress(
    current_step: int,
    total_steps: int,
    step_name: str
) -> None:
    """Render upload progress indicator.
    
    Args:
        current_step: Current step number
        total_steps: Total number of steps
        step_name: Name of current step
    """
    
    try:
        progress_percentage = (current_step / total_steps) * 100
        
        st.markdown("### 📊 上传进度")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.progress(progress_percentage / 100)
            
        with col2:
            st.metric("进度", f"{progress_percentage:.0f}%")
        
        st.info(f"当前步骤: {step_name} ({current_step}/{total_steps})")
        
    except Exception as e:
        logger.error("Upload progress render error", error=str(e))


if __name__ == "__main__":
    # Demo usage
    st.title("文件上传组件演示")
    
    uploaded_file = render_file_uploader(
        label="上传简历文件",
        help_text="请选择您的简历文件进行AI优化分析"
    )
    
    if uploaded_file:
        render_file_preview(uploaded_file)