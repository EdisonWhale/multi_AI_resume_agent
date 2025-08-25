"""
Thread schemas for v1.2 compliant dialogue system.
Updated to follow LangGraph official recommendations for context management.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union, Annotated
from typing_extensions import TypedDict

from pydantic import BaseModel, Field, validator

# Import LangGraph reducers and official message types
try:
    from operator import add
    from langgraph.graph.message import add_messages
    from langgraph.graph import MessagesState
    from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
except ImportError:
    # Fallback if LangGraph not available
    def add_messages(x: list, y: list) -> list:
        return x + y
    def add(x: list, y: list) -> list:
        return x + y
    
    # Fallback message types
    class BaseMessage:
        pass
    class MessagesState(TypedDict):
        messages: Annotated[List[BaseMessage], add_messages]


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


# v1.2 ThreadState schema - Updated to follow LangGraph official recommendations
class ThreadState(MessagesState):
    """
    v1.2 ThreadState schema for LangGraph following official recommendations.
    
    Extends MessagesState for proper message handling with LangChain message types.
    Uses official LangGraph patterns for context management.
    """
    # Core identifiers
    thread_id: str
    user_id: str
    
    # Current processing status
    current_stage: str  # Simplified from enum to string for serialization
    progress_percentage: float
    waiting_for_user: bool
    expected_user_input: Optional[str]
    
    # Human-in-the-Loop (HITL) interrupt handling
    interrupted: bool
    interrupt_reason: Optional[str]
    pending_approval: Optional[Dict[str, Any]]
    
    # Document references (following LangGraph recommendation to externalize large content)
    document_refs: Annotated[List[Dict[str, Any]], add]  # External document references
    large_content_refs: Dict[str, str]  # Map of content_id -> storage_location
    
    # Resume content references (externalized following LangGraph recommendations)
    original_resume_ref: Optional[str]  # Reference to externalized resume
    current_resume_ref: Optional[str]   # Reference to current resume version  
    final_resume_ref: Optional[str]     # Reference to final resume
    job_description_ref: Optional[str]  # Reference to externalized job description
    
    # ATS optimization data (lightweight references)
    ats_score: Optional[float]
    ats_feedback_ref: Optional[str]  # Reference to externalized feedback
    optimization_suggestions: Annotated[List[Dict[str, Any]], add]  # Using reducer
    applied_changes: Annotated[List[Dict[str, Any]], add]  # Using reducer
    
    # Tool execution tracking (following ToolNode pattern)
    active_tools: List[str]  # Currently executing tools
    tool_results: Annotated[List[Dict[str, Any]], add]  # Tool execution results
    failed_tool_calls: Annotated[List[Dict[str, Any]], add]  # Failed tool executions
    
    # Worker states - Simplified for official ToolNode integration
    active_worker: Optional[str]
    worker_states: Dict[str, Dict[str, Any]]
    last_command: Optional[str]
    command_history: Annotated[List[Dict[str, Any]], add]
    
    # User preferences and configuration
    user_preferences: Dict[str, Any]
    workflow_config: Dict[str, Any]
    
    # Error handling and debugging
    error_count: int
    last_error: Optional[str]
    debug_info: Dict[str, Any]
    
    # Availability and actions
    available_actions: Annotated[List[str], add]  # Using reducer
    can_export: bool
    
    # Timing and metadata - Using ISO strings for datetime serialization
    created_at: str  # ISO datetime string
    last_activity_at: str  # ISO datetime string
    completed_at: Optional[str]  # ISO datetime string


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
    command_hint: Optional[str] = Field(None, description="Optional command hint for Supervisor")  # Changed to str for API compatibility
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
    now_iso = now.isoformat()
    
    # Initialize worker states - simplified structure
    worker_states = {}
    for worker_type in WorkerType:
        worker_states[worker_type.value] = {
            "worker_type": worker_type.value,
            "is_active": False,
            "last_result": None,
            "error_count": 0,
            "last_error": None,
            "execution_time_ms": 0,
            "total_executions": 0
        }
    
    # Create initial system message using LangChain types
    initial_langchain_message = create_langchain_system_message(
        content="线程已初始化，等待用户上传简历或发送消息开始优化流程",
        metadata={
            "source": "initialization",
            "timestamp": now_iso
        }
    )

    return ThreadState(
        # Core identifiers
        thread_id=thread_id,
        user_id=user_id,
        
        # Processing status
        current_stage=ThreadStage.INITIALIZED.value,
        progress_percentage=0.0,
        waiting_for_user=True,
        expected_user_input="resume_upload_or_message",
        
        # HITL handling
        interrupted=False,
        interrupt_reason=None,
        pending_approval=None,
        
        # Messages - Using LangChain message types (MessagesState)
        messages=[initial_langchain_message],
        
        # Document references (LangGraph official pattern)
        document_refs=[],
        large_content_refs={},
        
        # Resume content references (externalized)
        original_resume_ref=None,
        current_resume_ref=None,
        final_resume_ref=None,
        job_description_ref=None,
        
        # ATS optimization data (lightweight references)
        ats_score=None,
        ats_feedback_ref=None,
        optimization_suggestions=[],
        applied_changes=[],
        
        # Tool execution tracking (ToolNode pattern)
        active_tools=[],
        tool_results=[],
        failed_tool_calls=[],
        
        # Worker management - simplified for ToolNode integration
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
        
        # Timestamps - ISO strings for serialization
        created_at=now_iso,
        last_activity_at=now_iso,
        completed_at=None
    )


def create_user_message(
    content: str,
    attachments: Optional[List[MessageAttachment]] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Create a user message in simplified format for LangGraph state."""
    return {
        "id": str(uuid.uuid4()),
        "role": MessageRole.USER.value,
        "content": content,
        "timestamp": datetime.utcnow().isoformat(),
        "metadata": metadata or {},
        "worker_type": None,
        "command_type": None,
        "attachments": [att.dict() if hasattr(att, 'dict') else att for att in (attachments or [])],
        "requires_user_input": False,
        "expected_input_type": None
    }


def create_assistant_message(
    content: str,
    worker_type: Optional[WorkerType] = None,
    command_type: Optional[CommandType] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Create an assistant message in simplified format for LangGraph state."""
    return {
        "id": str(uuid.uuid4()),
        "role": MessageRole.ASSISTANT.value,
        "content": content,
        "timestamp": datetime.utcnow().isoformat(),
        "metadata": metadata or {},
        "worker_type": worker_type.value if worker_type else None,
        "command_type": command_type.value if command_type else None,
        "attachments": [],
        "requires_user_input": False,
        "expected_input_type": None
    }


def create_supervisor_message(
    content: str,
    command_type: Optional[CommandType] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Create a supervisor message in simplified format for LangGraph state."""
    return {
        "id": str(uuid.uuid4()),
        "role": MessageRole.SUPERVISOR.value,
        "content": content,
        "timestamp": datetime.utcnow().isoformat(),
        "metadata": metadata or {},
        "worker_type": None,
        "command_type": command_type.value if command_type else None,
        "attachments": [],
        "requires_user_input": False,
        "expected_input_type": None
    }


# LangGraph Official Message Creation Functions (LangChain Standard Types)
def create_langchain_human_message(
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> HumanMessage:
    """Create a HumanMessage using official LangChain types for LangGraph."""
    additional_kwargs = {}
    if metadata:
        additional_kwargs["metadata"] = metadata
        
    return HumanMessage(
        content=content,
        additional_kwargs=additional_kwargs,
        id=str(uuid.uuid4())
    )


def create_langchain_ai_message(
    content: str,
    tool_calls: Optional[List[Dict[str, Any]]] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> AIMessage:
    """Create an AIMessage using official LangChain types for LangGraph."""
    additional_kwargs = {}
    if metadata:
        additional_kwargs["metadata"] = metadata
    
    # Format tool calls for LangChain
    formatted_tool_calls = []
    if tool_calls:
        for tool_call in tool_calls:
            formatted_tool_calls.append({
                "id": tool_call.get("id", str(uuid.uuid4())),
                "name": tool_call.get("name"),
                "args": tool_call.get("args", {})
            })
        
    return AIMessage(
        content=content,
        additional_kwargs=additional_kwargs,
        tool_calls=formatted_tool_calls if formatted_tool_calls else [],
        id=str(uuid.uuid4())
    )


def create_langchain_tool_message(
    content: str,
    tool_call_id: str,
    name: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> ToolMessage:
    """Create a ToolMessage using official LangChain types for LangGraph."""
    additional_kwargs = {}
    if metadata:
        additional_kwargs["metadata"] = metadata
        
    return ToolMessage(
        content=content,
        tool_call_id=tool_call_id,
        name=name,
        additional_kwargs=additional_kwargs,
        id=str(uuid.uuid4())
    )


def create_langchain_system_message(
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> SystemMessage:
    """Create a SystemMessage using official LangChain types for LangGraph."""
    additional_kwargs = {}
    if metadata:
        additional_kwargs["metadata"] = metadata
        
    return SystemMessage(
        content=content,
        additional_kwargs=additional_kwargs,
        id=str(uuid.uuid4())
    )