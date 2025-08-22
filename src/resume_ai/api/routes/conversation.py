"""Conversation API routes for dialogue-driven resume optimization."""

import uuid
import asyncio
import base64
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    BackgroundTasks,
    status
)
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, validator

from ...core.logging import get_logger
from ...core.dependencies import (
    get_conversation_service,
    get_langgraph_checkpointer,
    get_conversation_store
)
from ...core.exceptions import ConversationError, ValidationError
from ...schemas.conversation import (
    ConversationStartRequest,
    ConversationMessageRequest,
    ConversationStatusResponse,
    ConversationMessageResponse,
    ConversationResponse,
    ConversationMessage,
    ConversationRole,
    MessageType,
    create_initial_conversation_state
)
from ...models.conversation import ConversationStatus
from ...workflows.conversation_master import ConversationMaster
from ...services.conversation import ConversationService

logger = get_logger(__name__)
router = APIRouter(prefix="/conversation", tags=["conversation"])


# Request/Response models
class ConversationStartRequestAPI(BaseModel):
    """API request for starting conversation."""
    user_id: str
    job_description: Optional[str] = None
    user_preferences: Optional[Dict[str, Any]] = None
    workflow_type: str = "resume_optimization"
    auto_apply_patches: bool = False
    
    @validator("user_id")
    def validate_user_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("User ID is required")
        return v.strip()


class ConversationMessageRequestAPI(BaseModel):
    """API request for sending message."""
    content: str
    message_type: MessageType = MessageType.TEXT
    metadata: Optional[Dict[str, Any]] = None
    
    @validator("content")
    def validate_content(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("Message content is required")
        if len(v) > 10000:
            raise ValueError("Message content too long (max 10000 characters)")
        return v.strip()


class FileUploadRequest(BaseModel):
    """Request for file upload with message."""
    message: str = "上传简历文件"
    metadata: Optional[Dict[str, Any]] = None


# Global conversation master instance (will be initialized on startup)
conversation_master: Optional[ConversationMaster] = None


async def get_conversation_master() -> ConversationMaster:
    """Get or create conversation master instance."""
    global conversation_master
    
    if conversation_master is None:
        checkpointer = await get_langgraph_checkpointer()
        store = await get_conversation_store()
        
        conversation_master = ConversationMaster(
            checkpointer=checkpointer,
            enable_interrupts=True
        )
    
    return conversation_master


@router.post("/start", response_model=ConversationResponse)
async def start_conversation(
    request: ConversationStartRequestAPI,
    background_tasks: BackgroundTasks,
    conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationResponse:
    """
    Start a new conversation session.
    
    Creates a new conversation thread and initializes the dialogue workflow.
    """
    
    try:
        logger.info(f"Starting conversation for user {request.user_id}")
        
        # Convert to internal request format
        start_request = ConversationStartRequest(
            user_id=request.user_id,
            job_description=request.job_description,
            user_preferences=request.user_preferences,
            workflow_type=request.workflow_type,
            auto_apply_patches=request.auto_apply_patches
        )
        
        # Create conversation thread in database
        thread_id, thread_record = await conversation_service.create_conversation_thread(start_request)
        
        # Initialize conversation state
        initial_state = create_initial_conversation_state(
            thread_id=thread_id,
            user_id=request.user_id,
            user_preferences=request.user_preferences,
            workflow_config={
                "workflow_type": request.workflow_type,
                "auto_apply_patches": request.auto_apply_patches
            }
        )
        
        # Add job description if provided
        if request.job_description:
            initial_state["job_description"] = request.job_description
        
        # Start conversation workflow in background
        background_tasks.add_task(
            _start_conversation_workflow,
            thread_id,
            request.user_id,
            initial_state
        )
        
        return ConversationResponse(
            thread_id=thread_id,
            status="started",
            message="对话已启动，请上传您的简历文件开始分析",
            data={
                "conversation_url": f"/conversation/{thread_id}",
                "status_url": f"/conversation/{thread_id}/status"
            }
        )
        
    except ConversationError as e:
        logger.error(f"Conversation start failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to start conversation: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error starting conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/{thread_id}/message", response_model=ConversationMessageResponse)
async def send_message(
    thread_id: str,
    request: ConversationMessageRequestAPI,
    conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationMessageResponse:
    """
    Send a message to an existing conversation.
    
    Processes user message and returns assistant/agent responses.
    """
    
    try:
        logger.info(f"Sending message to conversation {thread_id}")
        
        # Validate thread exists
        thread = await conversation_service.get_conversation_thread(thread_id)
        if not thread:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        if not thread.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Conversation is not active"
            )
        
        # Get conversation master
        master = await get_conversation_master()
        
        # Continue conversation with user message
        result_state = await master.continue_conversation(
            thread_id=thread_id,
            user_message=request.content,
            metadata=request.metadata
        )
        
        # Sync state with database
        await conversation_service.sync_langgraph_state(thread_id, result_state)
        
        # Get new messages since user sent their message
        recent_messages = result_state.get("messages", [])
        assistant_messages = []
        
        # Find messages after the user message
        user_message_found = False
        for msg in reversed(recent_messages):
            if user_message_found and msg.role in [ConversationRole.ASSISTANT, ConversationRole.AGENT]:
                assistant_messages.insert(0, msg)
            elif msg.role == ConversationRole.USER and msg.content == request.content:
                user_message_found = True
        
        # Prepare response
        response = ConversationMessageResponse(
            message_id=str(uuid.uuid4()),
            assistant_messages=assistant_messages,
            conversation_status=result_state["conversation_stage"],
            waiting_for_user=result_state["waiting_for_user"],
            expected_input=result_state.get("expected_user_input"),
            progress_percentage=result_state.get("progress_percentage", 0.0),
            next_actions=result_state.get("pending_actions", []),
            processing_status={"stage": result_state["conversation_stage"].value}
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Message sending failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process message: {str(e)}"
        )


@router.post("/{thread_id}/upload", response_model=ConversationMessageResponse)
async def upload_file(
    thread_id: str,
    file: UploadFile = File(...),
    message: str = Form("上传简历文件"),
    conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationMessageResponse:
    """
    Upload a file to conversation.
    
    Processes file upload and continues the conversation workflow.
    """
    
    try:
        logger.info(f"Uploading file to conversation {thread_id}: {file.filename}")
        
        # Validate file
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )
        
        # Check file size (10MB limit)
        file_size = 0
        file_content = b""
        chunk_size = 1024 * 1024  # 1MB chunks
        
        while chunk := await file.read(chunk_size):
            file_size += len(chunk)
            if file_size > 10 * 1024 * 1024:  # 10MB limit
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File too large (max 10MB)"
                )
            file_content += chunk
        
        # Validate file type
        allowed_types = ['.pdf', '.docx', '.doc', '.txt', '.png', '.jpg', '.jpeg']
        file_ext = '.' + file.filename.split('.')[-1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type. Allowed: {', '.join(allowed_types)}"
            )
        
        # Store file in conversation service
        file_attachment = await conversation_service.add_file_attachment(
            thread_id=thread_id,
            filename=file.filename,
            file_content=file_content,
            mime_type=file.content_type or "application/octet-stream",
            original_filename=file.filename
        )
        
        if not file_attachment:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to store file"
            )
        
        # Send message with file metadata
        file_metadata = {
            "file_content": file_content,
            "filename": file.filename,
            "file_size": file_size,
            "mime_type": file.content_type
        }
        
        # Get conversation master
        master = await get_conversation_master()
        
        # Continue conversation with file upload
        result_state = await master.continue_conversation(
            thread_id=thread_id,
            user_message=message,
            metadata=file_metadata
        )
        
        # Sync state with database
        await conversation_service.sync_langgraph_state(thread_id, result_state)
        
        # Get assistant responses
        recent_messages = result_state.get("messages", [])
        assistant_messages = []
        
        # Get messages generated after the upload
        for msg in recent_messages[-5:]:
            if msg.role in [ConversationRole.ASSISTANT, ConversationRole.AGENT]:
                assistant_messages.append(msg)
        
        response = ConversationMessageResponse(
            message_id=str(uuid.uuid4()),
            assistant_messages=assistant_messages,
            conversation_status=result_state["conversation_stage"],
            waiting_for_user=result_state["waiting_for_user"],
            expected_input=result_state.get("expected_user_input"),
            progress_percentage=result_state.get("progress_percentage", 0.0),
            files_processed=[file.filename],
            processing_status={
                "stage": result_state["conversation_stage"].value,
                "file_uploaded": True,
                "file_size_mb": round(file_size / 1024 / 1024, 2)
            }
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File upload failed: {str(e)}"
        )


@router.get("/{thread_id}/status", response_model=ConversationStatusResponse)
async def get_conversation_status(
    thread_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationStatusResponse:
    """
    Get current conversation status and recent messages.
    """
    
    try:
        # Get conversation thread
        thread = await conversation_service.get_conversation_thread(thread_id)
        if not thread:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get conversation master to check current state
        master = await get_conversation_master()
        current_state = await master.get_conversation_status(thread_id)
        
        # Get recent messages
        recent_messages_db = await conversation_service.get_recent_messages(thread_id, count=10)
        
        # Convert to schema format
        recent_messages = []
        for msg in recent_messages_db:
            try:
                schema_msg = ConversationMessage(
                    id=str(msg.id),
                    role=ConversationRole(msg.role),
                    content=msg.content,
                    message_type=MessageType(msg.message_type),
                    timestamp=msg.created_at,
                    agent_type=msg.agent_type,
                    agent_name=msg.agent_name,
                    metadata=msg.metadata or {},
                    requires_user_input=msg.requires_user_input,
                    expected_input_type=msg.expected_input_type,
                    progress_percentage=msg.progress_percentage
                )
                recent_messages.append(schema_msg)
            except Exception as e:
                logger.warning(f"Failed to convert message {msg.id}: {str(e)}")
                continue
        
        # Determine available actions
        available_actions = []
        if thread.waiting_for_user:
            if thread.expected_user_input == "file_upload":
                available_actions.extend(["upload_file", "send_message"])
            elif thread.expected_user_input == "approval_decision":
                available_actions.extend(["approve", "reject", "modify"])
            else:
                available_actions.append("send_message")
        
        if thread.status.value == "active":
            available_actions.extend(["pause", "get_help"])
        
        response = ConversationStatusResponse(
            thread_id=thread_id,
            current_stage=thread.current_stage,
            progress_percentage=thread.progress_percentage,
            waiting_for_user=thread.waiting_for_user,
            expected_input=thread.expected_user_input,
            last_activity=thread.last_activity_at,
            can_continue=thread.status.value == "active",
            recent_messages=recent_messages,
            available_actions=available_actions,
            has_errors=thread.error_count > 0,
            error_messages=[thread.last_error_message] if thread.last_error_message else []
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Status retrieval failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get conversation status: {str(e)}"
        )


@router.get("/{thread_id}/messages")
async def get_conversation_messages(
    thread_id: str,
    limit: int = 50,
    offset: int = 0,
    include_system: bool = True,
    conversation_service: ConversationService = Depends(get_conversation_service)
):
    """Get conversation message history."""
    
    try:
        messages = await conversation_service.get_conversation_messages(
            thread_id=thread_id,
            limit=limit,
            offset=offset,
            include_system=include_system
        )
        
        # Convert to API format
        api_messages = []
        for msg in messages:
            api_messages.append({
                "id": str(msg.id),
                "role": msg.role,
                "content": msg.content,
                "message_type": msg.message_type,
                "timestamp": msg.created_at.isoformat(),
                "agent_type": msg.agent_type,
                "agent_name": msg.agent_name,
                "metadata": msg.metadata,
                "requires_user_input": msg.requires_user_input,
                "expected_input_type": msg.expected_input_type,
                "progress_percentage": msg.progress_percentage
            })
        
        return {
            "thread_id": thread_id,
            "messages": api_messages,
            "total_count": len(api_messages),
            "has_more": len(api_messages) == limit
        }
        
    except Exception as e:
        logger.error(f"Message retrieval failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get messages: {str(e)}"
        )


@router.post("/{thread_id}/approve", response_model=ConversationMessageResponse)
async def approve_changes(
    thread_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationMessageResponse:
    """Approve pending changes in conversation."""
    
    try:
        # Send approval message
        approval_request = ConversationMessageRequestAPI(
            content="✅ 同意应用所有建议的修改",
            message_type=MessageType.TEXT,
            metadata={"action": "approve_all"}
        )
        
        return await send_message(thread_id, approval_request, conversation_service)
        
    except Exception as e:
        logger.error(f"Change approval failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to approve changes: {str(e)}"
        )


@router.post("/{thread_id}/reject", response_model=ConversationMessageResponse)
async def reject_changes(
    thread_id: str,
    reason: Optional[str] = None,
    conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationMessageResponse:
    """Reject pending changes in conversation."""
    
    try:
        content = "❌ 拒绝当前的修改建议"
        if reason:
            content += f"，原因：{reason}"
        
        rejection_request = ConversationMessageRequestAPI(
            content=content,
            message_type=MessageType.TEXT,
            metadata={"action": "reject_all", "reason": reason}
        )
        
        return await send_message(thread_id, rejection_request, conversation_service)
        
    except Exception as e:
        logger.error(f"Change rejection failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reject changes: {str(e)}"
        )


@router.post("/{thread_id}/pause")
async def pause_conversation(
    thread_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service)
):
    """Pause conversation workflow."""
    
    try:
        success = await conversation_service.update_conversation_status(
            thread_id=thread_id,
            status=ConversationStatus.PAUSED
        )
        
        if success:
            return {"status": "paused", "message": "对话已暂停"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversation pause failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to pause conversation: {str(e)}"
        )


@router.post("/{thread_id}/resume")
async def resume_conversation(
    thread_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service)
):
    """Resume paused conversation."""
    
    try:
        success = await conversation_service.update_conversation_status(
            thread_id=thread_id,
            status=ConversationStatus.ACTIVE
        )
        
        if success:
            return {"status": "resumed", "message": "对话已恢复"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversation resume failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to resume conversation: {str(e)}"
        )


@router.delete("/{thread_id}")
async def delete_conversation(
    thread_id: str,
    user_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service)
):
    """Delete conversation thread."""
    
    try:
        success = await conversation_service.delete_conversation_thread(
            thread_id=thread_id,
            user_id=user_id
        )
        
        if success:
            return {"status": "deleted", "message": "对话已删除"}
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversation deletion failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete conversation: {str(e)}"
        )


@router.get("/user/{user_id}/conversations")
async def list_user_conversations(
    user_id: str,
    limit: int = 20,
    offset: int = 0,
    status_filter: Optional[str] = None,
    conversation_service: ConversationService = Depends(get_conversation_service)
):
    """List conversations for a user."""
    
    try:
        from ...models.conversation import ConversationStatus as DBConversationStatus
        
        status_enum = None
        if status_filter:
            try:
                status_enum = DBConversationStatus(status_filter)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status filter: {status_filter}"
                )
        
        conversations = await conversation_service.list_user_conversations(
            user_id=user_id,
            limit=limit,
            offset=offset,
            status_filter=status_enum
        )
        
        # Convert to API format
        api_conversations = []
        for conv in conversations:
            api_conversations.append({
                "thread_id": conv.langgraph_thread_id.replace("conv_", ""),
                "title": conv.title,
                "description": conv.description,
                "status": conv.status.value,
                "current_stage": conv.current_stage,
                "progress_percentage": conv.progress_percentage,
                "message_count": conv.message_count,
                "created_at": conv.created_at.isoformat(),
                "last_activity_at": conv.last_activity_at.isoformat(),
                "completed_at": conv.completed_at.isoformat() if conv.completed_at else None,
                "duration_minutes": conv.duration_minutes
            })
        
        return {
            "conversations": api_conversations,
            "total_count": len(api_conversations),
            "has_more": len(api_conversations) == limit
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Conversation listing failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list conversations: {str(e)}"
        )


# Background task helpers
async def _start_conversation_workflow(
    thread_id: str,
    user_id: str,
    initial_state: Dict[str, Any]
):
    """Background task to start conversation workflow."""
    
    try:
        master = await get_conversation_master()
        await master.start_conversation(
            thread_id=thread_id,
            user_id=user_id,
            initial_state=initial_state
        )
        
        logger.info(f"Conversation workflow started for thread {thread_id}")
        
    except Exception as e:
        logger.error(f"Failed to start conversation workflow: {str(e)}")
        
        # Update conversation status to failed
        try:
            service = ConversationService(
                checkpointer=await get_langgraph_checkpointer(),
                # store=await get_conversation_store(),  # TODO: Add when Store is available
                db_session=None  # This is not ideal, but for background task
            )
            await service.update_conversation_status(
                thread_id=thread_id,
                status=ConversationStatus.FAILED,
                error_message=str(e)
            )
        except Exception as cleanup_e:
            logger.error(f"Failed to update failed conversation status: {str(cleanup_e)}")


# Health check endpoint
@router.get("/health")
async def conversation_health_check():
    """Health check for conversation service."""
    
    try:
        # Test basic services
        master = await get_conversation_master()
        
        return {
            "status": "healthy",
            "service": "conversation",
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "conversation_master": "ok",
                "langgraph": "ok",
                "postgres_saver": "ok"
            }
        }
        
    except Exception as e:
        logger.error(f"Conversation health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Conversation service unhealthy: {str(e)}"
        )