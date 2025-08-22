"""Workflow state and configuration schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class AgentType(str, Enum):
    """Available agent types."""
    PARSING = "parsing"
    ATS = "ats"
    HR = "hr" 
    REWRITE = "rewrite"
    FACTCHECK = "factcheck"
    MASTER = "master"


class MessageRole(str, Enum):
    """Message roles in the workflow."""
    USER = "user"
    SYSTEM = "system"
    AGENT = "agent"
    HUMAN = "human"


class WorkflowStatus(str, Enum):
    """Workflow execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    WAITING_FOR_USER = "waiting_for_user"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentMessage(BaseModel):
    """Message exchanged between agents and users."""
    
    id: str = Field(..., description="Unique message identifier")
    role: MessageRole = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    agent_type: Optional[AgentType] = Field(None, description="Source agent type")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class WorkflowConfig(BaseModel):
    """Configuration for workflow execution."""
    
    # User preferences
    auto_apply_patches: bool = Field(False, description="Auto-apply suggested patches")
    target_job_description: Optional[str] = Field(None, description="Target job description")
    optimization_focus: List[str] = Field(
        default_factory=lambda: ["ats_score", "readability"],
        description="Areas to focus optimization on"
    )
    
    # Agent settings
    parsing_ocr_enabled: bool = Field(True, description="Enable OCR for parsing")
    ats_include_semantic: bool = Field(True, description="Include semantic analysis in ATS")
    hr_detail_level: str = Field("standard", description="Detail level for HR review")
    rewrite_creativity: float = Field(0.3, description="Creativity level for rewriting")
    
    # Workflow settings
    max_iterations: int = Field(3, description="Maximum workflow iterations")
    timeout_minutes: int = Field(30, description="Workflow timeout")
    require_human_approval: bool = Field(True, description="Require human approval for changes")
    
    # Model settings
    model_name: str = Field("gpt-4o", description="LLM model to use")
    temperature: float = Field(0.1, description="LLM temperature")
    max_tokens: int = Field(1000, description="Maximum tokens per LLM call")


class AgentExecution(BaseModel):
    """Agent execution details."""
    
    agent_type: AgentType = Field(..., description="Agent type")
    status: str = Field(..., description="Execution status")
    started_at: Optional[datetime] = Field(None, description="Start time")
    completed_at: Optional[datetime] = Field(None, description="Completion time")
    duration_ms: Optional[int] = Field(None, description="Execution duration in milliseconds")
    
    # Input/Output
    input_data: Dict[str, Any] = Field(default_factory=dict, description="Agent input")
    output_data: Dict[str, Any] = Field(default_factory=dict, description="Agent output") 
    
    # LLM usage
    tokens_used: Optional[int] = Field(None, description="Total tokens used")
    cost_usd: Optional[float] = Field(None, description="Cost in USD")
    
    # Error handling
    error_message: Optional[str] = Field(None, description="Error message if failed")
    retry_count: int = Field(0, description="Number of retries")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class WorkflowState(BaseModel):
    """Complete state of the workflow execution."""
    
    # Workflow metadata
    workflow_id: str = Field(..., description="Unique workflow identifier")
    user_id: str = Field("demo_user", description="User identifier (demo mode)")
    status: WorkflowStatus = Field(WorkflowStatus.PENDING, description="Current status")
    
    # Configuration
    config: WorkflowConfig = Field(default_factory=WorkflowConfig)
    
    # Input data
    resume_file_id: Optional[str] = Field(None, description="Uploaded resume file ID")
    job_description: Optional[str] = Field(None, description="Target job description")
    
    # File upload data
    file_content: Optional[bytes] = Field(None, description="Raw file content for parsing")
    filename: Optional[str] = Field(None, description="Original filename")
    content_type: Optional[str] = Field(None, description="MIME content type")
    raw_text: Optional[str] = Field(None, description="Pre-extracted text content")
    
    # User preferences  
    user_preferences: Dict[str, Any] = Field(default_factory=dict, description="User preferences and settings")
    
    # Messages and communication
    messages: List[AgentMessage] = Field(default_factory=list, description="Thread message history")
    
    # Agent executions
    executions: List[AgentExecution] = Field(default_factory=list, description="Agent execution history")
    current_agent: Optional[AgentType] = Field(None, description="Currently executing agent")
    
    # Workflow data (passed between agents)
    resume_data: Optional[Dict[str, Any]] = Field(None, description="Parsed resume data")
    ats_report: Optional[Dict[str, Any]] = Field(None, description="ATS analysis report")
    hr_feedback: Optional[Dict[str, Any]] = Field(None, description="HR review feedback")
    rewrite_suggestions: List[Dict[str, Any]] = Field(default_factory=list, description="Rewrite suggestions")
    applied_patches: List[Dict[str, Any]] = Field(default_factory=list, description="Applied patches")
    
    # Progress tracking
    progress_percentage: float = Field(0.0, description="Completion percentage")
    current_step: str = Field("initialization", description="Current workflow step")
    next_step: Optional[str] = Field(None, description="Next planned step")
    
    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(None, description="Workflow start time")
    completed_at: Optional[datetime] = Field(None, description="Workflow completion time")
    last_updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Human interaction
    waiting_for_user: bool = Field(False, description="Whether waiting for user input")
    user_action_required: Optional[str] = Field(None, description="Required user action")
    pending_approvals: List[Dict[str, Any]] = Field(
        default_factory=list, 
        description="Patches waiting for user approval"
    )
    
    # Results
    final_resume_version_id: Optional[str] = Field(None, description="Final resume version ID")
    improvement_summary: Optional[Dict[str, Any]] = Field(None, description="Summary of improvements")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def add_message(
        self,
        content: str,
        role: MessageRole,
        agent_type: Optional[AgentType] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add a message to the workflow."""
        import uuid
        
        message = AgentMessage(
            id=str(uuid.uuid4()),
            role=role,
            content=content,
            agent_type=agent_type,
            metadata=metadata or {}
        )
        
        self.messages.append(message)
        self.last_updated_at = datetime.utcnow()
    
    def start_agent_execution(self, agent_type: AgentType, input_data: Dict[str, Any]) -> None:
        """Start agent execution."""
        execution = AgentExecution(
            agent_type=agent_type,
            status="running",
            started_at=datetime.utcnow(),
            input_data=input_data
        )
        
        self.executions.append(execution)
        self.current_agent = agent_type
        self.last_updated_at = datetime.utcnow()
    
    def complete_agent_execution(
        self,
        agent_type: AgentType,
        output_data: Dict[str, Any],
        tokens_used: Optional[int] = None,
        cost_usd: Optional[float] = None
    ) -> None:
        """Complete agent execution."""
        # Find the running execution for this agent
        for execution in reversed(self.executions):
            if execution.agent_type == agent_type and execution.status == "running":
                execution.status = "completed"
                execution.completed_at = datetime.utcnow()
                execution.output_data = output_data
                execution.tokens_used = tokens_used
                execution.cost_usd = cost_usd
                
                if execution.started_at:
                    duration = execution.completed_at - execution.started_at
                    execution.duration_ms = int(duration.total_seconds() * 1000)
                
                break
        
        self.current_agent = None
        self.last_updated_at = datetime.utcnow()
    
    def fail_agent_execution(self, agent_type: AgentType, error_message: str) -> None:
        """Mark agent execution as failed."""
        for execution in reversed(self.executions):
            if execution.agent_type == agent_type and execution.status == "running":
                execution.status = "failed"
                execution.completed_at = datetime.utcnow()
                execution.error_message = error_message
                
                if execution.started_at:
                    duration = execution.completed_at - execution.started_at
                    execution.duration_ms = int(duration.total_seconds() * 1000)
                
                break
        
        self.current_agent = None
        self.status = WorkflowStatus.FAILED
        self.last_updated_at = datetime.utcnow()
    
    def update_progress(self, percentage: float, step: str) -> None:
        """Update workflow progress."""
        self.progress_percentage = max(0.0, min(100.0, percentage))
        self.current_step = step
        self.last_updated_at = datetime.utcnow()
    
    def pause_for_user_input(self, action_required: str) -> None:
        """Pause workflow for user input."""
        self.status = WorkflowStatus.WAITING_FOR_USER
        self.waiting_for_user = True
        self.user_action_required = action_required
        self.last_updated_at = datetime.utcnow()
    
    def resume_after_user_input(self) -> None:
        """Resume workflow after user input."""
        self.status = WorkflowStatus.RUNNING
        self.waiting_for_user = False
        self.user_action_required = None
        self.last_updated_at = datetime.utcnow()
    
    def get_total_cost(self) -> float:
        """Get total cost for all executions."""
        return sum(
            execution.cost_usd or 0.0
            for execution in self.executions
        )
    
    def get_total_tokens(self) -> int:
        """Get total tokens used for all executions."""
        return sum(
            execution.tokens_used or 0
            for execution in self.executions
        )
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get execution summary."""
        completed_agents = [
            execution.agent_type.value
            for execution in self.executions
            if execution.status == "completed"
        ]
        
        failed_agents = [
            execution.agent_type.value
            for execution in self.executions
            if execution.status == "failed"
        ]
        
        total_duration = sum(
            execution.duration_ms or 0
            for execution in self.executions
        )
        
        return {
            "completed_agents": completed_agents,
            "failed_agents": failed_agents,
            "total_duration_ms": total_duration,
            "total_cost_usd": self.get_total_cost(),
            "total_tokens": self.get_total_tokens(),
            "message_count": len(self.messages)
        }