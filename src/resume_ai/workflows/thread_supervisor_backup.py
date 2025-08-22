"""
ThreadSupervisor for v1.2 compliant LangGraph workflow.

Implements Supervisor + Workers pattern with Command routing.
Single entry point for all thread interactions with automatic checkpointing.
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Union

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.store.base import BaseStore
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.runnables import RunnableConfig

from ..core.logging import get_logger
from ..services.simple_llm import get_simple_llm_service
from ..schemas.threads import (
    ThreadState,
    ThreadStage,
    MessageRole,
    WorkerType,
    CommandType,
    ThreadMessage,
    create_user_message,
    create_assistant_message,
    create_supervisor_message
)
from ..agents.bullet_polisher.agent import BulletPolisherAgent
from ..agents.ats.simple_agent import ATSMatcherAgent
from ..agents.parsing.simple_agent import ParsingAgent
from ..core.exceptions import WorkflowError

logger = get_logger(__name__)


class ThreadSupervisor:
    """
    v1.2 ThreadSupervisor implementing Supervisor + Workers pattern.
    
    Features:
    - Single dialogue entry point via process_message()
    - Intent analysis and Command routing to specialized Workers
    - Automatic checkpointing after every step
    - Human-in-the-Loop (HITL) interrupt support
    - PostgreSQL-only storage via PostgresSaver + PostgresStore
    """
    
    def __init__(
        self,
        checkpointer: BaseCheckpointSaver,
        store: Optional[BaseStore] = None,
        enable_human_in_loop: bool = True,
        interrupt_before: Optional[List[str]] = None
    ):
        self.checkpointer = checkpointer
        self.store = store
        self.enable_human_in_loop = enable_human_in_loop
        self.interrupt_before = interrupt_before or ["human_approval"]
        
        # Initialize workers
        self.workers = {}
        self._initialize_workers()
        
        # Build and compile LangGraph workflow immediately
        try:
            self.workflow_graph = self._build_workflow_graph()
            self.compiled_graph = self._compile_workflow()
            logger.info("ThreadSupervisor initialized with PostgreSQL-only architecture")
        except Exception as e:
            logger.error(f"Failed to initialize ThreadSupervisor: {str(e)}")
            raise WorkflowError(f"ThreadSupervisor initialization failed: {str(e)}")
    
    def _initialize_workers(self):
        """Initialize specialized worker agents."""
        try:
            # Core workers for v1.2
            self.workers[WorkerType.BULLET_POLISHER] = BulletPolisherAgent()
            self.workers[WorkerType.ATS_MATCHER] = ATSMatcherAgent()
            self.workers[WorkerType.JD_PARSER] = ParsingAgent(document_type="job_description")
            
            # Additional workers can be added
            # self.workers[WorkerType.CRITIC] = CriticAgent()
            # self.workers[WorkerType.EXPORT_FORMATTER] = ExportFormatterAgent()
            
            logger.info(f"Initialized {len(self.workers)} worker agents")
            
        except Exception as e:
            logger.error(f"Worker initialization failed: {str(e)}")
            raise WorkflowError(f"Failed to initialize workers: {str(e)}")
    
    def _build_workflow_graph(self) -> StateGraph:
        """Build LangGraph workflow with Supervisor + Workers pattern."""
        
        # Create StateGraph with ThreadState
        workflow = StateGraph(ThreadState)
        
        # Add nodes
        workflow.add_node("supervisor", self._supervisor_node)
        workflow.add_node("bullet_polisher", self._bullet_polisher_node)
        workflow.add_node("ats_matcher", self._ats_matcher_node)
        workflow.add_node("jd_parser", self._jd_parser_node)
        workflow.add_node("human_approval", self._human_approval_node)
        workflow.add_node("finalize", self._finalize_node)
        
        # Set entry point
        workflow.set_entry_point("supervisor")
        
        # Add conditional edges from supervisor
        workflow.add_conditional_edges(
            "supervisor",
            self._route_to_worker,
            {
                "bullet_polisher": "bullet_polisher",
                "ats_matcher": "ats_matcher", 
                "jd_parser": "jd_parser",
                "human_approval": "human_approval",
                "finalize": "finalize",
                "end": END
            }
        )
        
        # Worker nodes return to supervisor
        workflow.add_edge("bullet_polisher", "supervisor")
        workflow.add_edge("ats_matcher", "supervisor")
        workflow.add_edge("jd_parser", "supervisor")
        
        # Human approval flows
        workflow.add_edge("human_approval", "supervisor")
        workflow.add_edge("finalize", END)
        
        return workflow
    
    def _compile_workflow(self):
        """Compile the workflow graph with proper configuration."""
        try:
            # Compile the workflow with production settings
            compiled = self.workflow_graph.compile(
                checkpointer=self.checkpointer,
                interrupt_before=self.interrupt_before if self.enable_human_in_loop else None,
                debug=False  # Set to True for debugging
            )
            
            logger.info("LangGraph workflow compiled successfully")
            return compiled
            
        except Exception as e:
            logger.error(f"Failed to compile workflow: {str(e)}")
            raise WorkflowError(f"Workflow compilation failed: {str(e)}")
    
    async def initialize_thread(
        self,
        thread_id: str,
        initial_state: ThreadState
    ) -> ThreadState:
        """Initialize new thread with LangGraph workflow."""
        try:
            # Ensure the graph is compiled
            if not self.compiled_graph:
                raise WorkflowError("Workflow graph not compiled. ThreadSupervisor initialization failed.")
            
            # Create RunnableConfig with thread_id
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Initialize thread state in LangGraph
            result = await self.compiled_graph.ainvoke(
                initial_state,
                config=config
            )
            
            logger.info(f"Thread {thread_id} initialized successfully")
            return result
            
        except Exception as e:
            logger.error(f"Thread initialization failed for {thread_id}: {str(e)}")
            raise WorkflowError(f"Failed to initialize thread: {str(e)}")
    
    async def process_message(
        self,
        thread_id: str,
        message: str,
        attachments: List[Any],
        command_hint: Optional[CommandType] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ThreadState:
        """
        Process user message - single dialogue entry point.
        
        Supervisor analyzes intent and routes to appropriate Worker.
        """
        try:
            # Create RunnableConfig
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Create user message
            user_msg = create_user_message(
                content=message,
                attachments=attachments,
                metadata={
                    **(metadata or {}),
                    "command_hint": command_hint.value if command_hint else None,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
            # Prepare input for continuation
            input_data = {
                "messages": [user_msg],
                "last_activity_at": datetime.utcnow(),
                "waiting_for_user": False
            }
            
            # Continue workflow execution
            result = await self.compiled_graph.ainvoke(
                input_data,
                config=config
            )
            
            logger.info(f"Message processed for thread {thread_id}")
            return result
            
        except Exception as e:
            logger.error(f"Message processing failed for thread {thread_id}: {str(e)}")
            raise WorkflowError(f"Failed to process message: {str(e)}")
    
    async def process_confirmation(
        self,
        thread_id: str,
        action: str,
        feedback: Optional[str] = None,
        modifications: Optional[Dict[str, Any]] = None
    ) -> ThreadState:
        """Process HITL confirmation and resume workflow."""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Create confirmation message
            confirmation_msg = create_user_message(
                content=f"User confirmation: {action}",
                metadata={
                    "action_type": "confirmation",
                    "action": action,
                    "feedback": feedback,
                    "modifications": modifications or {},
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
            # Resume from interruption
            input_data = {
                "messages": [confirmation_msg],
                "interrupted": False,
                "interrupt_reason": None,
                "pending_approval": None,
                "waiting_for_user": False,
                "last_activity_at": datetime.utcnow()
            }
            
            result = await self.compiled_graph.ainvoke(
                input_data,
                config=config
            )
            
            logger.info(f"Confirmation processed for thread {thread_id}: {action}")
            return result
            
        except Exception as e:
            logger.error(f"Confirmation processing failed: {str(e)}")
            raise WorkflowError(f"Failed to process confirmation: {str(e)}")
    
    async def get_thread_state(self, thread_id: str) -> ThreadState:
        """Get current thread state from checkpointer."""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Get latest checkpoint
            checkpoint = await self.checkpointer.aget_tuple(config)
            if checkpoint and checkpoint.checkpoint:
                return checkpoint.checkpoint.get("channel_values", {})
            
            raise WorkflowError(f"Thread {thread_id} not found in checkpointer")
            
        except Exception as e:
            logger.error(f"Failed to get thread state: {str(e)}")
            raise WorkflowError(f"Failed to retrieve thread state: {str(e)}")
    
    async def cleanup_thread(self, thread_id: str) -> bool:
        """Clean up thread data from checkpointer and store."""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Clean up checkpointer data
            # Note: BaseCheckpointSaver doesn't have delete method in current version
            # This would need to be implemented based on specific checkpointer
            
            # Clean up store data if using PostgresStore
            if hasattr(self.store, 'adelete'):
                await self.store.adelete(("threads", thread_id))
            
            logger.info(f"Thread {thread_id} cleanup completed")
            return True
            
        except Exception as e:
            logger.error(f"Thread cleanup failed: {str(e)}")
            return False
    
    # Node implementations
    async def _supervisor_node(self, state: ThreadState) -> Dict[str, Any]:
        """
        Supervisor node - analyzes intent and decides routing.
        
        Core intelligence for command routing and workflow orchestration.
        """
        try:
            logger.debug(f"Supervisor processing thread {state['thread_id']}")
            
            # Get last user message
            messages = state.get("messages", [])
            if not messages:
                return {"current_stage": "waiting_for_resume"}
            
            last_message = messages[-1]
            if last_message.get("role") != MessageRole.USER.value:
                return state  # No action needed
            
            # Analyze intent and determine command
            command = await self._analyze_intent(last_message, state)
            
            # Update state with supervisor decision
            supervisor_msg = create_supervisor_message(
                content=f"Intent analyzed: {command.value}. Routing to appropriate worker.",
                command_type=command,
                metadata={"intent_analysis": True, "routing_decision": command.value}
            )
            
            updated_messages = messages + [supervisor_msg]
            
            return {
                "messages": updated_messages,
                "last_command": command.value,
                "active_worker": self._command_to_worker(command).value if self._command_to_worker(command) else None,
                "current_stage": ThreadStage.ANALYZING_CONTENT.value,
                "progress_percentage": min(state.get("progress_percentage", 0) + 10, 90)
            }
            
        except Exception as e:
            logger.error(f"Supervisor node error: {str(e)}")
            return {
                "error_count": state.get("error_count", 0) + 1,
                "last_error": str(e),
                "current_stage": ThreadStage.FAILED.value
            }
    
    async def _bullet_polisher_node(self, state: ThreadState) -> Dict[str, Any]:
        """BulletPolisher worker node - core v1.2 requirement."""
        try:
            logger.debug(f"BulletPolisher processing thread {state['thread_id']}")
            
            worker = self.workers[WorkerType.BULLET_POLISHER]
            
            # Execute BulletPolisher
            result = await worker.execute(
                resume_data=state.get("current_resume"),
                job_description=state.get("job_description"),
                user_preferences=state.get("user_preferences", {})
            )
            
            # Create worker response message
            worker_msg = create_assistant_message(
                content=f"简历要点优化完成。优化了 {len(result.get('polished_bullets', []))} 个要点。",
                worker_type=WorkerType.BULLET_POLISHER,
                command_type=CommandType.POLISH_BULLETS,
                metadata={
                    "execution_result": result,
                    "polished_count": len(result.get("polished_bullets", []))
                }
            )
            
            # Update worker state
            worker_states = state.get("worker_states", {})
            if WorkerType.BULLET_POLISHER in worker_states:
                worker_states[WorkerType.BULLET_POLISHER].is_active = False
                worker_states[WorkerType.BULLET_POLISHER].last_result = result
                worker_states[WorkerType.BULLET_POLISHER].total_executions += 1
            
            return {
                "messages": state.get("messages", []) + [worker_msg],
                "assistant_messages": [worker_msg],
                "current_resume": result.get("updated_resume", state.get("current_resume")),
                "optimization_suggestions": result.get("suggestions", []),
                "worker_states": worker_states,
                "active_worker": None,
                "current_stage": ThreadStage.GENERATING_SUGGESTIONS,
                "progress_percentage": min(state.get("progress_percentage", 0) + 20, 90),
                "available_actions": ["apply_suggestions", "modify_suggestions", "reject_suggestions"]
            }
            
        except Exception as e:
            logger.error(f"BulletPolisher error: {str(e)}")
            return {
                "error_count": state.get("error_count", 0) + 1,
                "last_error": f"BulletPolisher failed: {str(e)}",
                "active_worker": None
            }
    
    async def _ats_matcher_node(self, state: ThreadState) -> Dict[str, Any]:
        """ATS Matcher worker node."""
        try:
            logger.debug(f"ATSMatcher processing thread {state['thread_id']}")
            
            worker = self.workers[WorkerType.ATS_MATCHER]
            
            result = await worker.execute(
                resume_data=state.get("current_resume"),
                job_description=state.get("job_description")
            )
            
            worker_msg = create_assistant_message(
                content=f"ATS分析完成。匹配得分: {result.get('ats_score', 0):.1f}%",
                worker_type=WorkerType.ATS_MATCHER,
                command_type=CommandType.MATCH_ATS,
                metadata={"ats_analysis": result}
            )
            
            return {
                "messages": state.get("messages", []) + [worker_msg],
                "assistant_messages": [worker_msg],
                "ats_score": result.get("ats_score"),
                "ats_feedback": result.get("feedback"),
                "active_worker": None,
                "current_stage": ThreadStage.ANALYZING_CONTENT,
                "progress_percentage": min(state.get("progress_percentage", 0) + 15, 90)
            }
            
        except Exception as e:
            logger.error(f"ATS Matcher error: {str(e)}")
            return {
                "error_count": state.get("error_count", 0) + 1,
                "last_error": f"ATS Matcher failed: {str(e)}",
                "active_worker": None
            }
    
    async def _jd_parser_node(self, state: ThreadState) -> Dict[str, Any]:
        """Job Description Parser worker node."""
        try:
            logger.debug(f"JD Parser processing thread {state['thread_id']}")
            
            worker = self.workers[WorkerType.JD_PARSER]
            
            # Get job description from user message or state
            jd_content = state.get("job_description")
            if not jd_content:
                messages = state.get("messages", [])
                for msg in reversed(messages):
                    if msg.role == MessageRole.USER and "职位" in msg.content:
                        jd_content = msg.content
                        break
            
            if jd_content:
                result = await worker.execute(document_content=jd_content)
                
                worker_msg = create_assistant_message(
                    content="职位描述解析完成。已提取关键要求和技能点。",
                    worker_type=WorkerType.JD_PARSER,
                    command_type=CommandType.PARSE_JD,
                    metadata={"parsing_result": result}
                )
                
                return {
                    "messages": state.get("messages", []) + [worker_msg],
                    "assistant_messages": [worker_msg],
                    "job_description": result.get("structured_jd", jd_content),
                    "active_worker": None,
                    "progress_percentage": min(state.get("progress_percentage", 0) + 10, 90)
                }
            else:
                return {
                    "messages": state.get("messages", []) + [
                        create_assistant_message(
                            content="未找到职位描述内容。请提供职位描述以便进行ATS优化。",
                            worker_type=WorkerType.JD_PARSER
                        )
                    ],
                    "active_worker": None,
                    "waiting_for_user": True,
                    "expected_user_input": "job_description"
                }
                
        except Exception as e:
            logger.error(f"JD Parser error: {str(e)}")
            return {
                "error_count": state.get("error_count", 0) + 1,
                "last_error": f"JD Parser failed: {str(e)}",
                "active_worker": None
            }
    
    async def _human_approval_node(self, state: ThreadState) -> Dict[str, Any]:
        """Human approval node for HITL workflow."""
        try:
            logger.debug(f"Human approval node for thread {state['thread_id']}")
            
            # Check if we have suggestions that need approval
            suggestions = state.get("optimization_suggestions", [])
            if suggestions:
                approval_msg = create_assistant_message(
                    content=f"建议优化 {len(suggestions)} 项内容。请确认是否应用这些修改？",
                    metadata={
                        "requires_approval": True,
                        "suggestions_count": len(suggestions),
                        "approval_options": ["approve", "reject", "modify"]
                    }
                )
                
                return {
                    "messages": state.get("messages", []) + [approval_msg],
                    "assistant_messages": [approval_msg],
                    "interrupted": True,
                    "interrupt_reason": "pending_user_approval",
                    "pending_approval": {"suggestions": suggestions},
                    "waiting_for_user": True,
                    "expected_user_input": "approval_decision",
                    "current_stage": ThreadStage.WAITING_FOR_APPROVAL,
                    "available_actions": ["approve", "reject", "modify", "preview"]
                }
            
            # No approval needed, continue
            return {
                "current_stage": ThreadStage.FINALIZING,
                "progress_percentage": 95
            }
            
        except Exception as e:
            logger.error(f"Human approval error: {str(e)}")
            return {
                "error_count": state.get("error_count", 0) + 1,
                "last_error": f"Human approval failed: {str(e)}"
            }
    
    async def _finalize_node(self, state: ThreadState) -> Dict[str, Any]:
        """Finalize processing and prepare for export."""
        try:
            logger.debug(f"Finalizing thread {state['thread_id']}")
            
            # Apply approved changes
            current_resume = state.get("current_resume", {})
            applied_changes = state.get("applied_changes", [])
            
            # Create final resume (simplified for now)
            final_resume = current_resume.copy() if current_resume else {}
            
            finalize_msg = create_assistant_message(
                content="简历优化完成！您可以导出优化后的简历。",
                metadata={
                    "finalization_complete": True,
                    "changes_applied": len(applied_changes)
                }
            )
            
            return {
                "messages": state.get("messages", []) + [finalize_msg],
                "assistant_messages": [finalize_msg],
                "final_resume": final_resume,
                "current_stage": ThreadStage.COMPLETED,
                "progress_percentage": 100,
                "waiting_for_user": False,
                "can_export": True,
                "available_actions": ["export", "review_changes", "start_new"],
                "completed_at": datetime.utcnow()
            }
            
        except Exception as e:
            logger.error(f"Finalization error: {str(e)}")
            return {
                "error_count": state.get("error_count", 0) + 1,
                "last_error": f"Finalization failed: {str(e)}",
                "current_stage": ThreadStage.FAILED
            }
    
    # Helper methods
    def _route_to_worker(self, state: ThreadState) -> str:
        """Route to appropriate worker based on supervisor analysis."""
        try:
            current_stage = state.get("current_stage")
            last_command = state.get("last_command")
            active_worker = state.get("active_worker")
            
            # Route based on command
            if last_command == CommandType.POLISH_BULLETS:
                return "bullet_polisher"
            elif last_command == CommandType.MATCH_ATS:
                return "ats_matcher"
            elif last_command == CommandType.PARSE_JD:
                return "jd_parser"
            
            # Route based on stage
            if current_stage == ThreadStage.WAITING_FOR_APPROVAL:
                return "human_approval"
            elif current_stage == ThreadStage.FINALIZING:
                return "finalize"
            elif current_stage == ThreadStage.COMPLETED:
                return "end"
            
            # Default routing logic
            if state.get("optimization_suggestions"):
                return "human_approval"
            elif state.get("current_resume") and not state.get("ats_score"):
                return "ats_matcher"
            elif not state.get("optimization_suggestions"):
                return "bullet_polisher"
            
            return "finalize"
            
        except Exception as e:
            logger.error(f"Routing error: {str(e)}")
            return "end"
    
    async def _analyze_intent(self, message: Dict[str, Any], state: ThreadState) -> CommandType:
        """Analyze user message intent and determine appropriate command."""
        try:
            content = message.get("content", "").lower()
            attachments = message.get("attachments", [])
            
            # Check for explicit command hint
            command_hint = message.get("metadata", {}).get("command_hint")
            if command_hint:
                return CommandType(command_hint)
            
            # File upload intent
            if attachments and any(att.get("filename", "").endswith(('.pdf', '.docx', '.doc')) for att in attachments):
                return CommandType.PARSE_RESUME
            
            # Intent analysis based on content
            if any(keyword in content for keyword in ["解析", "分析", "职位", "工作描述"]):
                return CommandType.PARSE_JD
            elif any(keyword in content for keyword in ["优化", "润色", "改进", "要点"]):
                return CommandType.POLISH_BULLETS
            elif any(keyword in content for keyword in ["ats", "匹配", "得分", "适配"]):
                return CommandType.MATCH_ATS
            elif any(keyword in content for keyword in ["审查", "检查", "评估"]):
                return CommandType.CRITIQUE_CONTENT
            elif any(keyword in content for keyword in ["导出", "下载", "保存"]):
                return CommandType.FORMAT_EXPORT
            
            # Default to general chat
            return CommandType.GENERAL_CHAT
            
        except Exception as e:
            logger.error(f"Intent analysis error: {str(e)}")
            return CommandType.GENERAL_CHAT
    
    def _command_to_worker(self, command: CommandType) -> Optional[WorkerType]:
        """Map command to worker type."""
        mapping = {
            CommandType.PARSE_RESUME: WorkerType.JD_PARSER,
            CommandType.POLISH_BULLETS: WorkerType.BULLET_POLISHER,
            CommandType.MATCH_ATS: WorkerType.ATS_MATCHER,
            CommandType.PARSE_JD: WorkerType.JD_PARSER,
            CommandType.CRITIQUE_CONTENT: WorkerType.CRITIC,
            CommandType.FORMAT_EXPORT: WorkerType.EXPORT_FORMATTER
        }
        return mapping.get(command)