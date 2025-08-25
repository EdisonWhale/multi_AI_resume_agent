"""Thread API routes for v1.2 compliant dialogue system."""

import uuid
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    BackgroundTasks,
    Request,
    status
)
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from ...core.logging import get_logger
from ...core.dependencies import (
    get_database_session,
    get_langgraph_checkpointer
    # get_conversation_store removed - Thread API uses PostgresSaver only
)
from ...core.exceptions import DatabaseError, ValidationError
from ...schemas.threads import (
    ThreadCreateRequest,
    ThreadChatRequest as ThreadChatRequestAPI,  # Use main schema definition
    ThreadResponse,
    ThreadStatusResponse,
    ThreadChatResponse,
    MessageAttachment,
    create_initial_thread_state
)
from ...workflows.modern_thread_supervisor import create_modern_thread_supervisor
from ...services.thread_manager import ThreadManager, get_thread_manager
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)
router = APIRouter(prefix="/threads", tags=["threads"])


# Request/Response models for v1.2 API
class ThreadCreateRequestAPI(BaseModel):
    """API request for creating new thread."""
    user_id: str = Field(..., description="User identifier")
    initial_message: Optional[str] = Field(None, description="Optional initial message")
    job_description: Optional[str] = Field(None, description="Job description for ATS optimization")
    user_preferences: Optional[Dict[str, Any]] = Field(None, description="User preferences")
    workflow_config: Optional[Dict[str, Any]] = Field(None, description="Workflow configuration")


# ThreadChatRequestAPI now imported from schemas.threads

class ThreadConfirmRequestAPI(BaseModel):
    """API request for confirming HITL actions."""
    action: str = Field(..., description="Confirmation action: approve/reject/modify")
    feedback: Optional[str] = Field(None, description="Optional feedback for modifications")
    modifications: Optional[Dict[str, Any]] = Field(None, description="Specific modifications requested")


async def get_thread_supervisor():
    """Get thread-safe thread supervisor instance."""
    checkpointer = await get_langgraph_checkpointer()
    # Store removed - Thread API uses PostgresSaver only for persistence  
    store = None
    
    # Create new instance for thread safety instead of global singleton
    return create_modern_thread_supervisor(
        checkpointer=checkpointer,
        store=store,
        enable_human_in_loop=True
    )


@router.get("", response_model=Dict[str, Any])
async def list_threads(
    user_id: str = "default_user", 
    db_session: AsyncSession = Depends(get_database_session)
) -> Dict[str, Any]:
    """
    List threads for a user.
    
    Returns paginated list of threads.
    """
    try:
        # For now, return empty list since we need to implement the service method
        return {
            "threads": [],
            "total": 0,
            "page": 1,
            "per_page": 20
        }
        
    except Exception as e:
        logger.error(f"Failed to list threads: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list threads: {str(e)}"
        )


@router.post("", response_model=ThreadResponse, status_code=status.HTTP_201_CREATED)
async def create_thread(
    request: ThreadCreateRequestAPI,
    background_tasks: BackgroundTasks,
    db_session: AsyncSession = Depends(get_database_session)
) -> ThreadResponse:
    """
    Create a new thread.
    
    Returns thread_id for subsequent /threads/{id}/chat interactions.
    Follows v1.2 single dialogue entry point pattern.
    """
    try:
        logger.info(f"Creating new thread for user {request.user_id}")
        
        # Generate thread_id 
        thread_id = f"thread_{str(uuid.uuid4())}"
        
        # Create initial thread state according to v1.2 ThreadState schema
        initial_state = create_initial_thread_state(
            thread_id=thread_id,
            user_id=request.user_id,
            job_description=request.job_description,
            user_preferences=request.user_preferences or {},
            workflow_config=request.workflow_config or {}
        )
        
        # Create thread record in database using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        success = await thread_manager.create_thread_record(
            thread_id=thread_id,
            user_id=request.user_id,
            initial_state=initial_state
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create thread record"
            )
        
        # Initialize thread with ThreadSupervisor in background
        background_tasks.add_task(
            _initialize_thread_workflow,
            thread_id,
            initial_state,
            request.initial_message
        )
        
        return ThreadResponse(
            thread_id=thread_id,
            status="created",
            message="线程已创建，请使用 /threads/{thread_id}/chat 开始对话",
            created_at=datetime.utcnow(),
            data={
                "chat_endpoint": f"/threads/{thread_id}/chat",
                "status_endpoint": f"/threads/{thread_id}",
                "confirm_endpoint": f"/threads/{thread_id}/confirm",
                "export_endpoint": f"/threads/{thread_id}/export"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Thread creation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create thread: {str(e)}"
        )


@router.post("/{thread_id}/chat", response_model=ThreadChatResponse)
async def chat_with_thread(
    thread_id: str,
    request: Request,
    db_session: AsyncSession = Depends(get_database_session)
) -> ThreadChatResponse:
    """
    Send message to thread - single dialogue entry point.
    
    Supervisor analyzes intent and routes to appropriate Worker.
    Supports both JSON requests and FormData file uploads.
    """
    try:
        # Enhanced Content-Type detection with comprehensive logging
        content_type = request.headers.get("content-type", "").lower().strip()
        content_length = request.headers.get("content-length", "0")
        method = request.method
        url = str(request.url)
        
        logger.info(f"🎯 CHAT REQUEST RECEIVED - Method: {method}, URL: {url}")
        logger.info(f"Processing chat request - Thread: {thread_id}, "
                    f"Content-Type: '{content_type}', "
                    f"Content-Length: {content_length}")
        logger.info(f"Request headers: {dict(request.headers)}")
        
        # Pre-validate request structure
        if content_length == "0":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Request body is required"
            )
        
        # More robust multipart detection
        is_multipart = (
            content_type.startswith("multipart/form-data") or
            ("multipart" in content_type and "form-data" in content_type)
        )
        
        logger.info(f"Content-Type detection: multipart={is_multipart}, raw='{content_type}'")
        
        if is_multipart:
            # FormData请求处理
            form = await request.form()
            
            # 提取基本字段
            message_content = form.get("message")
            if not message_content:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Message content is required"
                )
            
            request_command_hint = form.get("command_hint")
            
            # 解析metadata
            metadata_str = form.get("metadata")
            try:
                request_metadata = json.loads(metadata_str) if metadata_str else {}
            except (json.JSONDecodeError, TypeError):
                request_metadata = {}
            
            # Enhanced file attachment processing with error handling
            request_attachments = []
            attachments = form.getlist("attachments")
            
            logger.info(f"Received {len(attachments)} file attachments for processing")
            
            for i, upload_file in enumerate(attachments):
                try:
                    # Validate file object
                    if not hasattr(upload_file, 'filename') or not upload_file.filename:
                        logger.warning(f"Skipping attachment {i}: missing filename")
                        continue
                        
                    if not hasattr(upload_file, 'size'):
                        logger.warning(f"Skipping attachment {i}: missing size attribute") 
                        continue
                        
                    file_size = getattr(upload_file, 'size', 0)
                    if file_size == 0:
                        logger.warning(f"Skipping attachment {i} '{upload_file.filename}': zero size")
                        continue
                        
                    # Read file content with validation
                    file_content = await upload_file.read()
                    
                    if not file_content or len(file_content) == 0:
                        logger.warning(f"Skipping attachment {i} '{upload_file.filename}': empty content after read")
                        continue
                        
                    # Create MessageAttachment with enhanced metadata
                    attachment = MessageAttachment(
                        filename=upload_file.filename,
                        content_type=getattr(upload_file, 'content_type', 'application/octet-stream'),
                        size_bytes=len(file_content),
                        content=file_content,
                        metadata={
                            "upload_index": i,
                            "original_size": file_size,
                            "processing_timestamp": datetime.utcnow().isoformat()
                        }
                    )
                    request_attachments.append(attachment)
                    logger.info(f"Successfully processed attachment {i}: '{upload_file.filename}' ({len(file_content)} bytes)")
                    
                except Exception as e:
                    logger.error(f"Failed to process attachment {i}: {str(e)}", exc_info=True)
                    # Continue processing other files instead of failing entirely
                    continue
                    
            if len(attachments) > 0 and len(request_attachments) == 0:
                logger.error("All file attachments failed to process")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No valid file attachments could be processed"
                )
                    
            logger.info(f"Processing FormData chat message for thread {thread_id}, "
                       f"{len(request_attachments)}/{len(attachments)} attachments processed successfully")
            
        elif content_type.startswith("application/json"):
            # JSON请求处理
            json_data = await request.json()
            
            # 解析JSON数据为ThreadChatRequestAPI
            try:
                chat_request = ThreadChatRequestAPI(**json_data)
                message_content = chat_request.message
                request_command_hint = chat_request.command_hint
                request_metadata = chat_request.metadata or {}
                request_attachments = chat_request.attachments or []
                
                logger.info(f"Processing JSON chat message for thread {thread_id}")
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid JSON request: {str(e)}"
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported content type: {content_type}"
            )
        
        # Validate thread exists using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        thread_record = await thread_manager.get_thread_record(thread_id)
        if not thread_record or not thread_record.get("is_active", False):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found or inactive"
            )
        
        # Get thread supervisor
        supervisor = await get_thread_supervisor()
        
        # Process message through Supervisor + Workers pattern
        result_state = await supervisor.process_message(
            thread_id=thread_id,
            message=message_content,
            attachments=request_attachments,
            command_hint=request_command_hint,
            metadata=request_metadata
        )
        
        # Update thread activity in database
        await thread_manager.update_thread_activity(thread_id, result_state)
        
        # Extract response data from updated state
        all_messages = result_state.get("messages", [])
        
        # Get only assistant messages from the recent thread interaction
        response_messages = []
        for msg in all_messages:
            # 处理不同格式的消息对象
            is_assistant_message = False
            if hasattr(msg, 'type') and msg.type == 'ai':
                # LangChain AIMessage object
                is_assistant_message = True
            elif isinstance(msg, dict) and msg.get("role") == "assistant":
                # 字典格式的消息
                is_assistant_message = True
            
            if is_assistant_message:
                # 将消息转换为ThreadMessage格式
                if hasattr(msg, 'type') and msg.type == 'ai':
                    # LangChain AIMessage - 转换为字典格式
                    converted_msg = {
                        "id": getattr(msg, 'id', str(uuid.uuid4())),
                        "role": "assistant",
                        "content": msg.content,
                        "timestamp": datetime.utcnow().isoformat(),
                        "worker_type": None,
                        "command_type": None,
                        "attachments": [],
                        "metadata": getattr(msg, 'metadata', {}),
                        "requires_user_input": False,
                        "expected_input_type": None
                    }
                    response_messages.append(converted_msg)
                else:
                    # 已经是字典格式
                    response_messages.append(msg)
        
        # Get the most recent assistant message for this response
        if response_messages:
            response_messages = response_messages[-1:]  # Only the latest assistant message
        
        # 确保current_stage是有效的ThreadStage值
        stage_value = result_state.get("current_stage", "initialized")
        valid_stages = ["initialized", "waiting_for_resume", "parsing_resume", "analyzing_content", 
                       "generating_suggestions", "waiting_for_approval", "applying_changes", 
                       "finalizing", "completed", "failed", "paused"]
        current_stage = stage_value if stage_value in valid_stages else "initialized"
        waiting_for_user = result_state.get("waiting_for_user", False)
        expected_input = result_state.get("expected_user_input")
        progress = result_state.get("progress_percentage", 0.0)
        
        # Determine if thread is interrupted (HITL)
        is_interrupted = result_state.get("interrupted", False)
        interrupt_reason = result_state.get("interrupt_reason")
        
        return ThreadChatResponse(
            thread_id=thread_id,
            messages=response_messages,
            current_stage=current_stage,
            waiting_for_user=waiting_for_user,
            expected_input=expected_input,
            progress_percentage=progress,
            is_interrupted=is_interrupted,
            interrupt_reason=interrupt_reason,
            timestamp=datetime.utcnow(),
            next_actions=result_state.get("available_actions", [])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat processing failed for thread {thread_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat message: {str(e)}"
        )


@router.post("/{thread_id}/chat/stream")
async def chat_with_thread_stream(
    thread_id: str,
    request: ThreadChatRequestAPI,
    db_session: AsyncSession = Depends(get_database_session)
):
    """
    Send message to thread with streaming response.
    
    Returns server-sent events for real-time AI response updates.
    """
    try:
        logger.info(f"Starting streaming chat for thread {thread_id}")
        
        # Validate thread exists using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        thread_record = await thread_manager.get_thread_record(thread_id)
        if not thread_record or not thread_record.get("is_active", False):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found or inactive"
            )
        
        # Get thread supervisor
        supervisor = await get_thread_supervisor()
        
        async def stream_generator():
            """Generate server-sent events for streaming response"""
            try:
                # Send initial event
                yield f"data: {json.dumps({'type': 'stream_started', 'thread_id': thread_id, 'timestamp': datetime.utcnow().isoformat()})}\n\n"
                
                # Process message with streaming
                async for event in supervisor.stream_process_message(
                    thread_id=thread_id,
                    message=request.message,
                    attachments=request.attachments or [],
                    metadata=request.metadata or {}
                ):
                    # Format event as server-sent event
                    event_data = {
                        "type": "workflow_event",
                        "data": event,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    yield f"data: {json.dumps(event_data)}\n\n"
                
                # Update thread activity in database
                try:
                    final_state = await supervisor.get_thread_state(thread_id)
                    await thread_manager.update_thread_activity(thread_id, final_state)
                except Exception as e:
                    logger.warning(f"Failed to update thread activity: {str(e)}")
                
                # Send completion event
                completion_event = {
                    "type": "stream_completed",
                    "thread_id": thread_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"data: {json.dumps(completion_event)}\n\n"
                
            except Exception as e:
                logger.error(f"Streaming error for thread {thread_id}: {str(e)}")
                error_event = {
                    "type": "stream_error",
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                }
                yield f"data: {json.dumps(error_event)}\n\n"
        
        return StreamingResponse(
            stream_generator(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Streaming setup failed for thread {thread_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to setup streaming: {str(e)}"
        )


@router.get("/{thread_id}", response_model=ThreadStatusResponse)
async def get_thread_status(
    thread_id: str,
    db_session: AsyncSession = Depends(get_database_session)
) -> ThreadStatusResponse:
    """
    Get current thread status and state.
    
    Returns thread metadata, progress, and recent activity.
    """
    try:
        # Get thread record from database using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        thread_record = await thread_manager.get_thread_record(thread_id)
        if not thread_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found"
            )
        
        # Get current state from ThreadSupervisor
        supervisor = await get_thread_supervisor()
        current_state = await supervisor.get_thread_state(thread_id)
        
        # Get recent messages
        recent_messages = await thread_manager.get_recent_messages(
            thread_id=thread_id,
            limit=10
        )
        
        # 确保current_stage是有效的ThreadStage值
        stage_value = current_state.get("current_stage", "initialized")
        valid_stages = ["initialized", "waiting_for_resume", "parsing_resume", "analyzing_content", 
                       "generating_suggestions", "waiting_for_approval", "applying_changes", 
                       "finalizing", "completed", "failed", "paused"]
        current_stage = stage_value if stage_value in valid_stages else "initialized"
        
        return ThreadStatusResponse(
            thread_id=thread_id,
            user_id=thread_record["user_id"],
            current_stage=current_stage,
            progress_percentage=current_state.get("progress_percentage", 0.0),
            waiting_for_user=current_state.get("waiting_for_user", False),
            expected_input=current_state.get("expected_user_input"),
            is_interrupted=current_state.get("interrupted", False),
            interrupt_reason=current_state.get("interrupt_reason"),
            created_at=thread_record["created_at"] if "created_at" in thread_record else datetime.utcnow(),
            last_activity=thread_record["last_activity_at"] if "last_activity_at" in thread_record else datetime.utcnow(),
            message_count=len(recent_messages),
            recent_messages=recent_messages[-5:] if recent_messages else [],
            available_actions=current_state.get("available_actions", []),
            has_errors=thread_record.get("error_count", 0) > 0,
            error_details={"last_error": thread_record.get("last_error_message")} if thread_record.get("last_error_message") else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Thread status retrieval failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get thread status: {str(e)}"
        )


@router.post("/{thread_id}/confirm", response_model=ThreadChatResponse)
async def confirm_thread_action(
    thread_id: str,
    request: ThreadConfirmRequestAPI,
    db_session: AsyncSession = Depends(get_database_session)
) -> ThreadChatResponse:
    """
    Confirm or reject HITL (Human-in-the-Loop) actions.
    
    Used when thread is interrupted waiting for user confirmation.
    Resumes workflow after user decision.
    """
    try:
        logger.info(f"Processing confirmation for thread {thread_id}: {request.action}")
        
        # Validate thread exists and is interrupted using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        thread_record = await thread_manager.get_thread_record(thread_id)
        if not thread_record or not thread_record.get("is_active", False):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found or inactive"
            )
        
        # Get supervisor and process confirmation
        supervisor = await get_thread_supervisor()
        
        # Check if thread is actually interrupted
        current_state = await supervisor.get_thread_state(thread_id)
        if not current_state.get("interrupted", False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Thread is not waiting for confirmation"
            )
        
        # Process confirmation through supervisor
        result_state = await supervisor.process_confirmation(
            thread_id=thread_id,
            action=request.action,
            feedback=request.feedback,
            modifications=request.modifications or {}
        )
        
        # Update thread activity in database
        await thread_manager.update_thread_activity(thread_id, result_state)
        
        return ThreadChatResponse(
            thread_id=thread_id,
            messages=result_state.get("assistant_messages", []),
            current_stage=result_state.get("current_stage", "processing"),
            waiting_for_user=result_state.get("waiting_for_user", False),
            expected_input=result_state.get("expected_user_input"),
            progress_percentage=result_state.get("progress_percentage", 0.0),
            is_interrupted=result_state.get("interrupted", False),
            interrupt_reason=result_state.get("interrupt_reason"),
            timestamp=datetime.utcnow(),
            next_actions=result_state.get("available_actions", [])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Confirmation processing failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process confirmation: {str(e)}"
        )


@router.post("/{thread_id}/export")
async def export_thread_result(
    thread_id: str,
    format: str = "json",
    db_session: AsyncSession = Depends(get_database_session)
):
    """
    Export final resume and thread artifacts.
    
    Generates downloadable files with optimized resume.
    """
    try:
        logger.info(f"Exporting thread result for {thread_id} in format {format}")
        
        # Validate thread exists using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        thread_record = await thread_manager.get_thread_record(thread_id)
        if not thread_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found"
            )
        
        # Get final state
        supervisor = await get_thread_supervisor()
        final_state = await supervisor.get_thread_state(thread_id)
        
        # Check if thread has completed processing
        if final_state.get("current_stage") not in ["completed", "exported"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Thread processing not complete - cannot export"
            )
        
        # Get final resume data
        final_resume = final_state.get("final_resume")
        if not final_resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No final resume available for export"
            )
        
        # Generate export based on format
        if format.lower() == "json":
            export_data = {
                "thread_id": thread_id,
                "exported_at": datetime.utcnow().isoformat(),
                "final_resume": final_resume,
                "optimization_summary": final_state.get("optimization_summary"),
                "ats_score": final_state.get("ats_score"),
                "applied_changes": final_state.get("applied_changes", [])
            }
            
            return JSONResponse(
                content=export_data,
                headers={"Content-Disposition": f"attachment; filename=resume_optimized_{thread_id}.json"}
            )
            
        elif format.lower() in ["pdf", "docx"]:
            # TODO: Implement document generation
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail=f"Export format '{format}' not yet implemented"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported export format: {format}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export failed for thread {thread_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export failed: {str(e)}"
        )


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread(
    thread_id: str,
    db_session: AsyncSession = Depends(get_database_session)
):
    """Delete thread and all associated data."""
    try:
        # Delete using ThreadManager
        thread_manager = await get_thread_manager(db_session)
        success = await thread_manager.delete_thread(thread_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Thread not found"
            )
            
        # Clean up LangGraph checkpoints and store data
        supervisor = await get_thread_supervisor()
        await supervisor.cleanup_thread(thread_id)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Thread deletion failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete thread: {str(e)}"
        )


# Background task helpers
async def _initialize_thread_workflow(
    thread_id: str,
    initial_state: Dict[str, Any],
    initial_message: Optional[str] = None
):
    """Initialize thread workflow in background."""
    try:
        supervisor = await get_thread_supervisor()
        await supervisor.initialize_thread(
            thread_id=thread_id,
            initial_state=initial_state
        )
        
        # Send initial message if provided
        if initial_message:
            await supervisor.process_message(
                thread_id=thread_id,
                message=initial_message,
                attachments=[],
                command_hint=None,
                metadata={"source": "initial_message"}
            )
        
        logger.info(f"Thread workflow initialized: {thread_id}")
        
    except Exception as e:
        logger.error(f"Thread workflow initialization failed: {str(e)}", exc_info=True)
        # TODO: Update thread status to failed


# Health check
@router.get("/health")
async def threads_health_check():
    """Health check for threads service."""
    try:
        supervisor = await get_thread_supervisor()
        return {
            "status": "healthy",
            "service": "threads",
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "thread_supervisor": "ok",
                "postgres_saver": "ok",
                "postgres_store": "ok"
            }
        }
    except Exception as e:
        logger.error(f"Threads health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Threads service unhealthy: {str(e)}"
        )