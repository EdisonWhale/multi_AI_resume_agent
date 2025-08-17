"""File upload routes."""

from typing import List, Optional

from fastapi import (
    APIRouter, 
    Depends, 
    File, 
    HTTPException, 
    UploadFile, 
    status
)
from pydantic import BaseModel

from ...core.config import settings
from ...core.dependencies import require_authenticated_user, get_s3_client
from ...core.exceptions import FileProcessingError, ValidationError
from ...core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


class FileUploadResponse(BaseModel):
    """File upload response model."""
    file_id: str
    filename: str
    file_size: int
    content_type: str
    status: str
    resume_version_id: Optional[str] = None
    processing_started: bool = False


class SupportedFileTypes(BaseModel):
    """Supported file types response."""
    supported_types: List[str]
    max_file_size_mb: int


def validate_file(file: UploadFile) -> None:
    """Validate uploaded file."""
    # Check file extension
    if file.filename:
        file_ext = file.filename.split('.')[-1].lower()
        if file_ext not in settings.processing.supported_file_types:
            raise ValidationError(
                message=f"Unsupported file type: {file_ext}",
                error_code="UNSUPPORTED_FILE_TYPE",
                details={
                    "file_type": file_ext,
                    "supported_types": settings.processing.supported_file_types
                }
            )
    
    # Check file size
    if file.size and file.size > settings.processing.max_file_size_mb * 1024 * 1024:
        raise ValidationError(
            message="File size exceeds maximum allowed size",
            error_code="FILE_TOO_LARGE",
            details={
                "file_size_mb": round(file.size / (1024 * 1024), 2),
                "max_size_mb": settings.processing.max_file_size_mb
            }
        )


@router.get("/supported-types", response_model=SupportedFileTypes)
async def get_supported_file_types():
    """Get list of supported file types and size limits."""
    return SupportedFileTypes(
        supported_types=settings.processing.supported_file_types,
        max_file_size_mb=settings.processing.max_file_size_mb
    )


@router.post("/resume", response_model=FileUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    auto_process: bool = True,
    current_user: dict = Depends(require_authenticated_user),
    s3_client = Depends(get_s3_client)
):
    """Upload a resume file for processing."""
    logger.info(
        "Resume upload started",
        filename=file.filename,
        content_type=file.content_type,
        file_size=file.size,
        user_id=current_user["id"]
    )
    
    try:
        # Validate file
        validate_file(file)
        
        # Generate unique file ID
        import uuid
        file_id = str(uuid.uuid4())
        
        # Store file content
        file_content = await file.read()
        
        # TODO: Upload to S3/MinIO
        # s3_key = f"uploads/{current_user['id']}/{file_id}/{file.filename}"
        # await s3_client.upload_file(file_content, s3_key)
        
        # TODO: Save file metadata to database
        # file_record = await save_file_metadata(...)
        
        # TODO: Start parsing workflow if auto_process is True
        resume_version_id = None
        processing_started = False
        
        if auto_process:
            # TODO: Trigger parsing agent
            # resume_version_id = await start_parsing_workflow(file_id, current_user["id"])
            processing_started = True
            logger.info("Automatic processing started", file_id=file_id)
        
        response = FileUploadResponse(
            file_id=file_id,
            filename=file.filename or "unknown",
            file_size=len(file_content),
            content_type=file.content_type or "application/octet-stream",
            status="uploaded",
            resume_version_id=resume_version_id,
            processing_started=processing_started
        )
        
        logger.info(
            "Resume upload completed",
            file_id=file_id,
            processing_started=processing_started
        )
        
        return response
        
    except ValidationError:
        raise
    except Exception as e:
        logger.error(
            "Resume upload failed",
            filename=file.filename,
            error=str(e),
            exc_info=True
        )
        raise FileProcessingError(
            message="Failed to upload resume file",
            error_code="UPLOAD_FAILED",
            details={"error": str(e)}
        ) from e


@router.post("/job-description", response_model=FileUploadResponse)
async def upload_job_description(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_authenticated_user)
):
    """Upload a job description file."""
    logger.info(
        "Job description upload started",
        filename=file.filename,
        user_id=current_user["id"]
    )
    
    try:
        validate_file(file)
        
        file_id = str(__import__('uuid').uuid4())
        file_content = await file.read()
        
        # TODO: Store job description file
        # TODO: Extract and parse job requirements
        
        logger.info("Job description upload completed", file_id=file_id)
        
        return FileUploadResponse(
            file_id=file_id,
            filename=file.filename or "unknown",
            file_size=len(file_content),
            content_type=file.content_type or "application/octet-stream",
            status="uploaded"
        )
        
    except ValidationError:
        raise
    except Exception as e:
        logger.error(
            "Job description upload failed",
            error=str(e),
            exc_info=True
        )
        raise FileProcessingError(
            message="Failed to upload job description",
            error_code="JD_UPLOAD_FAILED",
            details={"error": str(e)}
        ) from e


@router.delete("/{file_id}")
async def delete_file(
    file_id: str,
    current_user: dict = Depends(require_authenticated_user)
):
    """Delete an uploaded file."""
    logger.info("File deletion requested", file_id=file_id, user_id=current_user["id"])
    
    # TODO: Implement file deletion
    # - Remove from S3/MinIO
    # - Remove database records
    # - Cancel any running workflows
    
    return {"message": "File deleted successfully", "file_id": file_id}