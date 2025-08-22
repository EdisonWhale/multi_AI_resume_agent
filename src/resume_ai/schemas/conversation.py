"""Conversation state and message schemas for dialogue-driven workflows."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Literal, TypedDict
from enum import Enum

from pydantic import BaseModel, Field

from .workflow import AgentType, WorkflowStatus


class ConversationRole(str, Enum):
    """Roles in conversation."""
    USER = "user"
    ASSISTANT = "assistant"
    AGENT = "agent"
    SYSTEM = "system"


class MessageType(str, Enum):
    """Types of conversation messages."""
    TEXT = "text"
    NOTIFICATION = "notification"
    STATUS_UPDATE = "status_update"
    REQUEST_INPUT = "request_input"
    APPROVAL_REQUEST = "approval_request"
    ERROR = "error"
    SUCCESS = "success"


class ConversationStage(str, Enum):
    """Stages in the conversation workflow."""
    INITIALIZATION = "initialization"
    FILE_UPLOAD = "file_upload"
    PARSING = "parsing"
    ATS_ANALYSIS = "ats_analysis"
    HR_REVIEW = "hr_review"
    REWRITE = "rewrite"
    USER_APPROVAL = "user_approval"
    APPLYING_CHANGES = "applying_changes"
    COMPLETED = "completed"
    ERROR = "error"


class ConversationMessage(BaseModel):
    """A single message in the conversation."""
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: ConversationRole
    content: str
    message_type: MessageType = MessageType.TEXT
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Agent information (if role is AGENT)
    agent_type: Optional[AgentType] = None
    agent_name: Optional[str] = None
    
    # Metadata for rich content
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    # User interaction flags
    requires_user_input: bool = False
    expected_input_type: Optional[str] = None
    
    # Progress indicators
    progress_percentage: Optional[float] = None
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class UserIntent(str, Enum):
    """Recognized user intents."""
    UPLOAD_FILE = "upload_file"
    START_ANALYSIS = "start_analysis"
    APPROVE_CHANGES = "approve_changes"
    REJECT_CHANGES = "reject_changes"
    REQUEST_MODIFICATIONS = "request_modifications"
    ASK_QUESTION = "ask_question"
    CONTINUE_WORKFLOW = "continue_workflow"
    PAUSE_WORKFLOW = "pause_workflow"
    RESTART_WORKFLOW = "restart_workflow"
    GET_STATUS = "get_status"
    UNKNOWN = "unknown"


class ConversationState(TypedDict, total=False):
    """Complete conversation state for LangGraph workflow.
    
    Using TypedDict for LangGraph compatibility while maintaining type hints.
    """
    
    # Identity and tracking
    thread_id: str
    user_id: str
    workflow_id: Optional[str]
    
    # Conversation history and context
    messages: List[ConversationMessage]
    current_turn: int
    last_user_message: Optional[ConversationMessage]
    last_assistant_message: Optional[ConversationMessage]
    
    # Workflow state
    conversation_stage: ConversationStage
    completed_stages: List[str]
    pending_actions: List[str]
    
    # Agent outputs and intermediate results
    agent_outputs: Dict[str, Any]  # AgentType -> output data
    parsing_result: Optional[Dict[str, Any]]
    ats_report: Optional[Dict[str, Any]]
    hr_feedback: Optional[Dict[str, Any]]
    rewrite_suggestions: Optional[Dict[str, Any]]
    
    # User interaction control
    waiting_for_user: bool
    expected_user_input: Optional[str]
    user_intent: Optional[UserIntent]
    
    # File and content management
    uploaded_file_content: Optional[bytes]
    uploaded_filename: Optional[str]
    resume_data: Optional[Dict[str, Any]]
    job_description: Optional[str]
    
    # Approval and patch management
    pending_approvals: List[Dict[str, Any]]
    approved_patches: List[Dict[str, Any]]
    rejected_patches: List[Dict[str, Any]]
    
    # User preferences and configuration
    user_preferences: Dict[str, Any]
    workflow_config: Dict[str, Any]
    auto_apply_patches: bool
    
    # Navigation and flow control
    next_node: Optional[str]
    previous_node: Optional[str]
    can_go_back: bool
    
    # Loop prevention and iteration tracking
    supervisor_iterations: int
    node_visit_count: Dict[str, int]
    max_iterations_per_node: int
    
    # Error handling and recovery
    error_messages: List[str]
    recovery_actions: List[str]
    retry_count: int
    
    # Performance and monitoring
    workflow_start_time: Optional[datetime]
    last_activity_time: Optional[datetime]
    total_tokens_used: int
    estimated_cost_usd: float


class ConversationContext(BaseModel):
    """Rich context information for conversation management."""
    
    # Session information
    session_id: str
    user_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_active: datetime = Field(default_factory=datetime.utcnow)
    
    # Current state
    current_stage: ConversationStage = ConversationStage.INITIALIZATION
    is_active: bool = True
    is_waiting_for_user: bool = False
    
    # Progress tracking
    progress_percentage: float = 0.0
    stages_completed: List[ConversationStage] = Field(default_factory=list)
    
    # Conversation statistics
    total_messages: int = 0
    user_messages: int = 0
    assistant_messages: int = 0
    agent_messages: int = 0
    
    # Quality metrics
    user_satisfaction_score: Optional[float] = None
    conversation_quality_score: Optional[float] = None
    
    # Metadata for personalization
    user_preferences: Dict[str, Any] = Field(default_factory=dict)
    conversation_style: str = "professional"  # professional, casual, detailed, brief
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ConversationStartRequest(BaseModel):
    """Request to start a new conversation."""
    
    user_id: str
    job_description: Optional[str] = None
    user_preferences: Optional[Dict[str, Any]] = None
    workflow_type: str = "resume_optimization"
    auto_apply_patches: bool = False


class ConversationMessageRequest(BaseModel):
    """Request to send a message to a conversation."""
    
    content: str
    message_type: MessageType = MessageType.TEXT
    metadata: Optional[Dict[str, Any]] = None
    file_content: Optional[bytes] = None
    filename: Optional[str] = None


class ConversationStatusResponse(BaseModel):
    """Response with current conversation status."""
    
    thread_id: str
    current_stage: ConversationStage
    progress_percentage: float
    waiting_for_user: bool
    expected_input: Optional[str]
    last_activity: datetime
    can_continue: bool
    
    # Recent messages
    recent_messages: List[ConversationMessage] = Field(default_factory=list)
    
    # Action options
    available_actions: List[str] = Field(default_factory=list)
    
    # Error information
    has_errors: bool = False
    error_messages: List[str] = Field(default_factory=list)


class ConversationMessageResponse(BaseModel):
    """Response after sending a message."""
    
    message_id: str
    assistant_messages: List[ConversationMessage] = Field(default_factory=list)
    conversation_status: ConversationStage
    waiting_for_user: bool
    expected_input: Optional[str]
    
    # Progress information
    progress_percentage: float = 0.0
    next_actions: List[str] = Field(default_factory=list)
    
    # File handling
    files_processed: List[str] = Field(default_factory=list)
    processing_status: Dict[str, Any] = Field(default_factory=dict)


class ConversationResponse(BaseModel):
    """General conversation response."""
    
    thread_id: str
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None


# Utility functions for conversation state management
def create_initial_conversation_state(
    thread_id: str,
    user_id: str,
    user_preferences: Optional[Dict[str, Any]] = None,
    workflow_config: Optional[Dict[str, Any]] = None
) -> ConversationState:
    """Create initial conversation state."""
    
    return ConversationState(
        # Identity
        thread_id=thread_id,
        user_id=user_id,
        workflow_id=None,
        
        # Conversation
        messages=[],
        current_turn=0,
        last_user_message=None,
        last_assistant_message=None,
        
        # Workflow state
        conversation_stage=ConversationStage.INITIALIZATION,
        completed_stages=[],
        pending_actions=[],
        
        # Agent outputs
        agent_outputs={},
        parsing_result=None,
        ats_report=None,
        hr_feedback=None,
        rewrite_suggestions=None,
        
        # Interaction control
        waiting_for_user=False,
        expected_user_input=None,
        user_intent=None,
        
        # Content
        uploaded_file_content=None,
        uploaded_filename=None,
        resume_data=None,
        job_description=None,
        
        # Approvals
        pending_approvals=[],
        approved_patches=[],
        rejected_patches=[],
        
        # Configuration
        user_preferences=user_preferences or {},
        workflow_config=workflow_config or {},
        auto_apply_patches=False,
        
        # Navigation
        next_node=None,
        previous_node=None,
        can_go_back=False,
        
        # Loop prevention
        supervisor_iterations=0,
        node_visit_count={},
        max_iterations_per_node=5,
        
        # Error handling
        error_messages=[],
        recovery_actions=[],
        retry_count=0,
        
        # Performance
        workflow_start_time=datetime.utcnow(),
        last_activity_time=datetime.utcnow(),
        total_tokens_used=0,
        estimated_cost_usd=0.0
    )


def create_system_message(content: str, stage: ConversationStage) -> ConversationMessage:
    """Create a system message for workflow transitions."""
    
    return ConversationMessage(
        role=ConversationRole.SYSTEM,
        content=content,
        message_type=MessageType.STATUS_UPDATE,
        metadata={"stage": stage.value}
    )


def create_agent_message(
    content: str,
    agent_type: AgentType,
    message_type: MessageType = MessageType.TEXT,
    metadata: Optional[Dict[str, Any]] = None,
    progress: Optional[float] = None
) -> ConversationMessage:
    """Create a message from an agent."""
    
    return ConversationMessage(
        role=ConversationRole.AGENT,
        content=content,
        message_type=message_type,
        agent_type=agent_type,
        agent_name=agent_type.value,
        metadata=metadata or {},
        progress_percentage=progress
    )


def create_user_input_request(
    content: str,
    expected_input_type: str,
    metadata: Optional[Dict[str, Any]] = None
) -> ConversationMessage:
    """Create a message requesting user input."""
    
    return ConversationMessage(
        role=ConversationRole.ASSISTANT,
        content=content,
        message_type=MessageType.REQUEST_INPUT,
        requires_user_input=True,
        expected_input_type=expected_input_type,
        metadata=metadata or {}
    )