"""API routes for Resume AI."""

from fastapi import APIRouter

from .upload import router as upload_router
from .workflow import router as workflow_router
from .resume import router as resume_router
from .auth import router as auth_router

# Main API router
api_router = APIRouter()

# Include sub-routers
api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(upload_router, prefix="/upload", tags=["File Upload"])
api_router.include_router(workflow_router, prefix="/workflow", tags=["Workflow"])
api_router.include_router(resume_router, prefix="/resume", tags=["Resume Management"])