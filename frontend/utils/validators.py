"""Validation utilities for Resume AI Frontend."""

import os
import re
from typing import List, Optional, Tuple, Any
from pathlib import Path

from core.logging import get_logger
from core.exceptions import ValidationError
from config.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()


class FileValidator:
    """File validation utilities."""
    
    def __init__(self) -> None:
        """Initialize file validator."""
        self.max_file_size = settings.upload.max_file_size_mb * 1024 * 1024
        self.allowed_extensions = settings.upload.allowed_extensions
    
    def validate_file(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Validate uploaded file.
        
        Args:
            file_path: Path to file to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                return False, "文件不存在"
            
            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size > self.max_file_size:
                max_size_mb = self.max_file_size / 1024 / 1024
                return False, f"文件大小超过限制 ({max_size_mb:.1f}MB)"
            
            if file_size == 0:
                return False, "文件为空"
            
            # Check file extension
            file_extension = Path(file_path).suffix.lower().lstrip('.')
            if file_extension not in self.allowed_extensions:
                allowed = ", ".join(self.allowed_extensions)
                return False, f"不支持的文件格式。支持的格式: {allowed}"
            
            # Additional validation based on file type
            if file_extension in ['pdf']:
                return self._validate_pdf(file_path)
            elif file_extension in ['docx']:
                return self._validate_docx(file_path)
            elif file_extension in ['txt']:
                return self._validate_text(file_path)
            elif file_extension in ['png', 'jpg', 'jpeg']:
                return self._validate_image(file_path)
            
            return True, None
            
        except Exception as e:
            logger.error("File validation error", error=str(e), file_path=file_path)
            return False, f"文件验证失败: {str(e)}"
    
    def _validate_pdf(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Validate PDF file.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        try:
            # Check PDF header
            with open(file_path, 'rb') as f:
                header = f.read(5)
                if header != b'%PDF-':
                    return False, "无效的PDF文件格式"
            
            return True, None
            
        except Exception as e:
            return False, f"PDF验证失败: {str(e)}"
    
    def _validate_docx(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Validate DOCX file.
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        try:
            # Check ZIP header (DOCX is a ZIP file)
            with open(file_path, 'rb') as f:
                header = f.read(4)
                if header not in [b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08']:
                    return False, "无效的DOCX文件格式"
            
            return True, None
            
        except Exception as e:
            return False, f"DOCX验证失败: {str(e)}"
    
    def _validate_text(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Validate text file.
        
        Args:
            file_path: Path to text file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        try:
            # Try to read as UTF-8
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read(100)  # Read first 100 chars
                if not content.strip():
                    return False, "文本文件为空"
            
            return True, None
            
        except UnicodeDecodeError:
            return False, "文本文件编码不正确，请使用UTF-8编码"
        except Exception as e:
            return False, f"文本文件验证失败: {str(e)}"
    
    def _validate_image(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Validate image file.
        
        Args:
            file_path: Path to image file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        try:
            # Check image headers
            with open(file_path, 'rb') as f:
                header = f.read(10)
                
                # PNG header
                if header.startswith(b'\x89PNG\r\n\x1a\n'):
                    return True, None
                
                # JPEG header
                if header.startswith(b'\xff\xd8\xff'):
                    return True, None
                
                return False, "无效的图片文件格式"
            
        except Exception as e:
            return False, f"图片验证失败: {str(e)}"


class FormValidator:
    """Form input validation utilities."""
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, Optional[str]]:
        """Validate email address.
        
        Args:
            email: Email address to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        if not email:
            return False, "邮箱地址不能为空"
        
        # Basic email regex
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "邮箱地址格式不正确"
        
        return True, None
    
    @staticmethod
    def validate_job_description(job_desc: str) -> Tuple[bool, Optional[str]]:
        """Validate job description input.
        
        Args:
            job_desc: Job description text
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        if not job_desc or not job_desc.strip():
            return False, "职位描述不能为空"
        
        if len(job_desc.strip()) < 10:
            return False, "职位描述太短，至少需要10个字符"
        
        if len(job_desc) > 10000:
            return False, "职位描述太长，最多10000个字符"
        
        return True, None
    
    @staticmethod
    def validate_workflow_name(name: str) -> Tuple[bool, Optional[str]]:
        """Validate workflow name.
        
        Args:
            name: Workflow name
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        if not name or not name.strip():
            return False, "工作流名称不能为空"
        
        if len(name.strip()) < 2:
            return False, "工作流名称太短"
        
        if len(name) > 100:
            return False, "工作流名称太长"
        
        # Check for invalid characters
        invalid_chars = ['<', '>', ':', '"', '|', '?', '*', '/']
        if any(char in name for char in invalid_chars):
            return False, "工作流名称包含无效字符"
        
        return True, None
    
    @staticmethod
    def validate_url(url: str) -> Tuple[bool, Optional[str]]:
        """Validate URL format.
        
        Args:
            url: URL to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        
        if not url:
            return False, "URL不能为空"
        
        # Basic URL regex
        pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        if not re.match(pattern, url):
            return False, "URL格式不正确"
        
        return True, None


def validate_uploaded_file(uploaded_file: Any) -> None:
    """Validate Streamlit uploaded file.
    
    Args:
        uploaded_file: Streamlit UploadedFile object
        
    Raises:
        ValidationError: If validation fails
    """
    
    if uploaded_file is None:
        raise ValidationError("请选择要上传的文件")
    
    # Check file size
    max_size = settings.upload.max_file_size_mb * 1024 * 1024
    if uploaded_file.size > max_size:
        max_size_mb = max_size / 1024 / 1024
        raise ValidationError(f"文件大小超过限制 ({max_size_mb:.1f}MB)")
    
    if uploaded_file.size == 0:
        raise ValidationError("文件为空")
    
    # Check file extension
    if uploaded_file.name:
        file_extension = Path(uploaded_file.name).suffix.lower().lstrip('.')
        if file_extension not in settings.upload.allowed_extensions:
            allowed = ", ".join(settings.upload.allowed_extensions)
            raise ValidationError(f"不支持的文件格式。支持的格式: {allowed}")
    else:
        raise ValidationError("无法确定文件格式")


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    
    # Remove dangerous characters
    safe_chars = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Limit length
    if len(safe_chars) > 100:
        name, ext = os.path.splitext(safe_chars)
        safe_chars = name[:96] + ext
    
    return safe_chars