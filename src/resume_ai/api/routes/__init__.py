"""API routes for Resume AI."""

from fastapi import APIRouter

from .upload import router as upload_router
from .workflow import router as workflow_router
from .resume import router as resume_router
from .conversation import router as conversation_router
from .threads import router as threads_router

# Main API router
api_router = APIRouter()

# v1.2 compliant routes - threads as primary dialogue interface
api_router.include_router(threads_router, tags=["Threads v1.2"])

# Legacy routes - maintain backward compatibility during transition
api_router.include_router(upload_router, prefix="/upload", tags=["File Upload"])
api_router.include_router(workflow_router, prefix="/workflow", tags=["Workflow"]) 
api_router.include_router(resume_router, prefix="/resume", tags=["Resume Management"])
api_router.include_router(conversation_router, tags=["Conversation (Legacy)"])