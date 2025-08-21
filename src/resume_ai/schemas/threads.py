"""Thread schemas for v1.2 compliant dialogue system."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from typing_extensions import TypedDict

from pydantic import BaseModel, Field, validator


class ThreadStage(str, Enum):
    """Thread processing stages."""
    INITIALIZED = "initialized"
    WAITING_FOR_RESUME = "waiting_for_resume"
    PARSING_RESUME = "parsing_resume"
    ANALYZING_CONTENT = "analyzing_content"
    GENERATING_SUGGESTIONS = "generating_suggestions"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    APPLYING_CHANGES = "applying_changes"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


class MessageRole(str, Enum):
    """Message roles in thread conversation."""
    USER = "user"
    ASSISTANT = "assistant"
    SUPERVISOR = "supervisor"
    WORKER = "worker"
    SYSTEM = "system"


class WorkerType(str, Enum):
    """Types of worker agents available."""
    BULLET_POLISHER = "bullet_polisher"
    ATS_MATCHER = "ats_matcher"
    JD_PARSER = "jd_parser"
    CRITIC = "critic"
    EXPORT_FORMATTER = "export_formatter"


class CommandType(str, Enum):
    """Command types for Supervisor routing."""
    PARSE_RESUME = "parse_resume"
    POLISH_BULLETS = "polish_bullets"
    MATCH_ATS = "match_ats"
    PARSE_JD = "parse_jd"
    CRITIQUE_CONTENT = "critique_content"
    FORMAT_EXPORT = "format_export"
    GENERAL_CHAT = "general_chat"


class MessageAttachment(BaseModel):
    """File attachment for messages."""
    filename: str = Field(..., description="Original filename")
    content_type: str = Field(..., description="MIME content type")
    size_bytes: int = Field(..., description="File size in bytes")
    content: Optional[bytes] = Field(None, description="File content (if small)")
    storage_path: Optional[str] = Field(None, description="Storage path for larger files")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ThreadMessage(BaseModel):
    """Message within a thread conversation."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Message ID")
    role: MessageRole = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    worker_type: Optional[WorkerType] = Field(None, description="Worker type if from worker")
    command_type: Optional[CommandType] = Field(None, description="Command type if routed")
    attachments: List[MessageAttachment] = Field(default_factory=list, description="File attachments")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    requires_user_input: bool = Field(False, description="Message requires user response")
    expected_input_type: Optional[str] = Field(None, description="Expected input type")


class WorkerState(BaseModel):
    """State for individual worker agents."""
    worker_type: WorkerType = Field(..., description="Worker type")
    is_active: bool = Field(False, description="Whether worker is currently active")
    last_result: Optional[Dict[str, Any]] = Field(None, description="Last execution result")
    error_count: int = Field(0, description="Number of errors encountered")
    last_error: Optional[str] = Field(None, description="Last error message")
    execution_time_ms: int = Field(0, description="Last execution time in milliseconds")
    total_executions: int = Field(0, description="Total number of executions")


# v1.2 ThreadState schema - must be TypedDict for LangGraph compatibility
class ThreadState(TypedDict, total=False):
    """
    v1.2 ThreadState schema for LangGraph.
    
    Simplified, PostgreSQL-only state management.
    Compatible with LangGraph v0.6 type requirements.
    """
    # Core identifiers
    thread_id: str
    user_id: str
    
    # Current processing status
    current_stage: ThreadStage
    progress_percentage: float
    waiting_for_user: bool
    expected_user_input: Optional[str]
    
    # Human-in-the-Loop (HITL) interrupt handling
    interrupted: bool
    interrupt_reason: Optional[str]
    pending_approval: Optional[Dict[str, Any]]
    
    # Message history
    messages: List[ThreadMessage]
    assistant_messages: List[ThreadMessage]  # Recent assistant responses for API
    
    # Resume content and optimization
    original_resume: Optional[Dict[str, Any]]
    current_resume: Optional[Dict[str, Any]]
    final_resume: Optional[Dict[str, Any]]
    job_description: Optional[str]
    
    # ATS optimization data
    ats_score: Optional[float]
    ats_feedback: Optional[Dict[str, Any]]
    optimization_suggestions: List[Dict[str, Any]]
    applied_changes: List[Dict[str, Any]]
    
    # Worker states
    active_worker: Optional[WorkerType]
    worker_states: Dict[WorkerType, WorkerState]
    last_command: Optional[CommandType]
    command_history: List[Dict[str, Any]]
    
    # User preferences and configuration
    user_preferences: Dict[str, Any]
    workflow_config: Dict[str, Any]
    
    # Error handling and debugging
    error_count: int
    last_error: Optional[str]
    debug_info: Dict[str, Any]
    
    # Availability and actions
    available_actions: List[str]
    can_export: bool
    
    # Timing and metadata
    created_at: datetime
    last_activity_at: datetime
    completed_at: Optional[datetime]


# API Request/Response models
class ThreadCreateRequest(BaseModel):
    """Request to create new thread."""
    user_id: str = Field(..., description="User identifier")
    initial_message: Optional[str] = Field(None, description="Optional initial message")
    job_description: Optional[str] = Field(None, description="Job description for ATS optimization")
    user_preferences: Optional[Dict[str, Any]] = Field(None, description="User preferences")
    workflow_config: Optional[Dict[str, Any]] = Field(None, description="Workflow configuration")


class ThreadChatRequest(BaseModel):
    """Request to send message to thread."""
    message: str = Field(..., min_length=1, max_length=10000, description="Message content")
    attachments: Optional[List[MessageAttachment]] = Field(None, description="File attachments")
    command_hint: Optional[CommandType] = Field(None, description="Optional command hint for Supervisor")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class ThreadResponse(BaseModel):
    """Response from thread creation."""
    thread_id: str = Field(..., description="Created thread ID")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="Creation timestamp")
    data: Dict[str, Any] = Field(..., description="Additional response data")


class ThreadChatResponse(BaseModel):
    """Response from thread chat interaction."""
    thread_id: str = Field(..., description="Thread ID")
    messages: List[ThreadMessage] = Field(..., description="Assistant response messages")
    current_stage: ThreadStage = Field(..., description="Current processing stage")
    waiting_for_user: bool = Field(..., description="Whether waiting for user input")
    expected_input: Optional[str] = Field(None, description="Expected input type")
    progress_percentage: float = Field(..., description="Processing progress percentage")
    is_interrupted: bool = Field(..., description="Whether thread is interrupted for HITL")
    interrupt_reason: Optional[str] = Field(None, description="Reason for interruption")
    timestamp: datetime = Field(..., description="Response timestamp")
    next_actions: List[str] = Field(..., description="Available next actions")


class ThreadStatusResponse(BaseModel):
    """Response with thread status information."""
    thread_id: str = Field(..., description="Thread ID")
    user_id: str = Field(..., description="User ID")
    current_stage: ThreadStage = Field(..., description="Current processing stage")
    progress_percentage: float = Field(..., description="Processing progress percentage")
    waiting_for_user: bool = Field(..., description="Whether waiting for user input")
    expected_input: Optional[str] = Field(None, description="Expected input type")
    is_interrupted: bool = Field(..., description="Whether thread is interrupted")
    interrupt_reason: Optional[str] = Field(None, description="Interruption reason")
    created_at: datetime = Field(..., description="Thread creation time")
    last_activity: datetime = Field(..., description="Last activity timestamp")
    message_count: int = Field(..., description="Total message count")
    recent_messages: List[ThreadMessage] = Field(..., description="Recent messages")
    available_actions: List[str] = Field(..., description="Available actions")
    has_errors: bool = Field(..., description="Whether thread has errors")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Error details if any")


# Utility functions
def create_initial_thread_state(
    thread_id: str,
    user_id: str,
    job_description: Optional[str] = None,
    user_preferences: Optional[Dict[str, Any]] = None,
    workflow_config: Optional[Dict[str, Any]] = None
) -> ThreadState:
    """Create initial ThreadState for new thread."""
    now = datetime.utcnow()
    
    # Initialize worker states
    worker_states = {}
    for worker_type in WorkerType:
        worker_states[worker_type] = WorkerState(
            worker_type=worker_type,
            is_active=False
        )
    
    return ThreadState(
        # Core identifiers
        thread_id=thread_id,
        user_id=user_id,
        
        # Processing status
        current_stage=ThreadStage.INITIALIZED,
        progress_percentage=0.0,
        waiting_for_user=True,
        expected_user_input="resume_upload_or_message",
        
        # HITL handling
        interrupted=False,
        interrupt_reason=None,
        pending_approval=None,
        
        # Messages
        messages=[
            ThreadMessage(
                role=MessageRole.SYSTEM,
                content="线程已初始化，等待用户上传简历或发送消息开始优化流程",
                timestamp=now,
                metadata={"source": "initialization"}
            )
        ],
        assistant_messages=[],
        
        # Resume data
        original_resume=None,
        current_resume=None,
        final_resume=None,
        job_description=job_description,
        
        # ATS data
        ats_score=None,
        ats_feedback=None,
        optimization_suggestions=[],
        applied_changes=[],
        
        # Worker management
        active_worker=None,
        worker_states=worker_states,
        last_command=None,
        command_history=[],
        
        # Configuration
        user_preferences=user_preferences or {},
        workflow_config=workflow_config or {},
        
        # Error handling
        error_count=0,
        last_error=None,
        debug_info={},
        
        # Actions
        available_actions=["upload_resume", "send_message", "get_help"],
        can_export=False,
        
        # Timestamps
        created_at=now,
        last_activity_at=now,
        completed_at=None
    )


def create_user_message(
    content: str,
    attachments: Optional[List[MessageAttachment]] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> ThreadMessage:
    """Create a user message."""
    return ThreadMessage(
        role=MessageRole.USER,
        content=content,
        attachments=attachments or [],
        metadata=metadata or {}
    )


def create_assistant_message(
    content: str,
    worker_type: Optional[WorkerType] = None,
    command_type: Optional[CommandType] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> ThreadMessage:
    """Create an assistant message."""
    return ThreadMessage(
        role=MessageRole.ASSISTANT,
        content=content,
        worker_type=worker_type,
        command_type=command_type,
        metadata=metadata or {}
    )


def create_supervisor_message(
    content: str,
    command_type: Optional[CommandType] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> ThreadMessage:
    """Create a supervisor message."""
    return ThreadMessage(
        role=MessageRole.SUPERVISOR,
        content=content,
        command_type=command_type,
        metadata=metadata or {}
    )