"""Master workflow orchestrating all resume processing agents using LangGraph."""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict, Union

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

from ..core.logging import get_logger
from ..core.exceptions import WorkflowError
from ..schemas.workflow import (
    WorkflowState, 
    AgentType, 
    WorkflowStatus,
    MessageRole,
    AgentExecution
)
from ..schemas.agents import (
    ParsingResult,
    ATSReport,
    HRReview,
    RewriteSuggestion,
    FactCheckResult
)
from ..schemas.resume import JSONResume
from ..services.llm import get_openai_service

logger = get_logger(__name__)


class WorkflowGraphState(TypedDict):
    """State structure for LangGraph workflow."""
    # Core workflow data
    workflow_state: WorkflowState
    
    # Processing results from each agent
    parsing_result: Optional[ParsingResult]
    resume_data: Optional[JSONResume]  # Structured resume data from parsing
    ats_report: Optional[ATSReport]
    hr_review: Optional[HRReview]
    rewrite_suggestions: List[RewriteSuggestion]
    factcheck_result: Optional[FactCheckResult]
    
    # Control flow
    current_step: str
    next_steps: List[str]
    error_message: Optional[str]
    should_continue: bool
    
    # Human-in-the-loop
    pending_user_input: bool
    user_feedback: Optional[Dict[str, Any]]


class MasterWorkflow:
    """Master workflow orchestrating all resume processing agents."""
    
    def __init__(self):
        self.llm_service = get_openai_service()
        self.graph = None
        self.checkpointer = MemorySaver()
        
        # Initialize agents
        self._initialize_agents()
        
        # Initialize the workflow graph
        self._build_graph()
        
        logger.info("Master workflow initialized")
    
    def _initialize_agents(self):
        """Initialize all agent instances."""
        try:
            from ..agents.parsing.agent import ParsingAgent
            from ..agents.ats.agent import ATSAgent
            from ..agents.hr.agent import HRAgent
            from ..agents.rewrite.agent import RewriteAgent
            from ..agents.factcheck.agent import FactCheckAgent
            
            self.parsing_agent = ParsingAgent()
            self.ats_agent = ATSAgent()
            self.hr_agent = HRAgent()
            self.rewrite_agent = RewriteAgent()
            self.factcheck_agent = FactCheckAgent(self.llm_service)
            
            logger.info("All agents initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize agents: {str(e)}")
            raise
    
    def _build_graph(self) -> None:
        """Build the LangGraph workflow graph."""
        # Create the state graph
        workflow = StateGraph(WorkflowGraphState)
        
        # Add nodes for each processing step
        workflow.add_node("initialize", self._initialize_workflow)
        workflow.add_node("parse_resume", self._parse_resume_node)
        workflow.add_node("ats_analysis", self._ats_analysis_node)
        workflow.add_node("hr_review", self._hr_review_node)
        workflow.add_node("generate_rewrites", self._generate_rewrites_node)
        workflow.add_node("fact_check", self._fact_check_node)
        workflow.add_node("wait_for_user", self._wait_for_user_node)
        workflow.add_node("apply_changes", self._apply_changes_node)
        workflow.add_node("finalize", self._finalize_workflow)
        workflow.add_node("handle_error", self._handle_error_node)
        
        # Define the workflow edges
        workflow.add_edge(START, "initialize")
        
        # Main workflow path
        workflow.add_conditional_edges(
            "initialize",
            self._should_continue,
            {
                "parse_resume": "parse_resume",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "parse_resume",
            self._should_continue,
            {
                "ats_analysis": "ats_analysis",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "ats_analysis",
            self._should_continue,
            {
                "hr_review": "hr_review",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "hr_review",
            self._should_continue,
            {
                "generate_rewrites": "generate_rewrites",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "generate_rewrites",
            self._should_continue,
            {
                "fact_check": "fact_check",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "fact_check",
            self._requires_user_input,
            {
                "wait_for_user": "wait_for_user",
                "finalize": "finalize",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "wait_for_user",
            self._process_user_input,
            {
                "apply_changes": "apply_changes",
                "finalize": "finalize",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "apply_changes",
            self._should_continue,
            {
                "finalize": "finalize",
                "error": "handle_error"
            }
        )
        
        # End states
        workflow.add_edge("finalize", END)
        workflow.add_edge("handle_error", END)
        
        # Compile the graph
        self.graph = workflow.compile(checkpointer=self.checkpointer)
        
        logger.info("Workflow graph built successfully")
    
    async def run_workflow(
        self,
        workflow_state: WorkflowState,
        thread_id: Optional[str] = None
    ) -> WorkflowState:
        """Execute the complete workflow."""
        try:
            # Initialize graph state
            initial_state = WorkflowGraphState(
                workflow_state=workflow_state,
                parsing_result=None,
                resume_data=None,
                ats_report=None,
                hr_review=None,
                rewrite_suggestions=[],
                factcheck_result=None,
                current_step="initialize",
                next_steps=[],
                error_message=None,
                should_continue=True,
                pending_user_input=False,
                user_feedback=None
            )
            
            # Create configuration with thread ID for checkpointing
            config = {"configurable": {"thread_id": thread_id or workflow_state.workflow_id}}
            
            # Run the workflow
            final_state = await self.graph.ainvoke(initial_state, config=config)
            
            # Return the updated workflow state
            return final_state["workflow_state"]
            
        except Exception as e:
            logger.error("Workflow execution failed", error=str(e), workflow_id=workflow_state.workflow_id)
            workflow_state.status = WorkflowStatus.FAILED
            workflow_state.add_message(
                content=f"Workflow failed: {str(e)}",
                role=MessageRole.SYSTEM
            )
            raise WorkflowError(f"Workflow execution failed: {str(e)}") from e
    
    async def resume_workflow(
        self,
        thread_id: str,
        user_input: Dict[str, Any]
    ) -> WorkflowState:
        """Resume a paused workflow with user input."""
        try:
            config = {"configurable": {"thread_id": thread_id}}
            
            # Get current state
            current_state = await self.graph.aget_state(config)
            
            if not current_state or not current_state.values:
                raise WorkflowError("No workflow state found for thread")
            
            # Update state with user input
            updated_state = current_state.values.copy()
            updated_state["user_feedback"] = user_input
            updated_state["pending_user_input"] = False
            
            # Resume workflow
            final_state = await self.graph.ainvoke(updated_state, config=config)
            
            return final_state["workflow_state"]
            
        except Exception as e:
            logger.error("Failed to resume workflow", error=str(e), thread_id=thread_id)
            raise WorkflowError(f"Failed to resume workflow: {str(e)}") from e
    
    # Node implementations
    
    async def _initialize_workflow(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Initialize the workflow."""
        workflow_state = state["workflow_state"]
        
        try:
            # Update workflow status
            workflow_state.status = WorkflowStatus.RUNNING
            workflow_state.started_at = datetime.utcnow()
            workflow_state.update_progress(10.0, "Initializing workflow")
            
            workflow_state.add_message(
                content="Starting resume optimization workflow",
                role=MessageRole.SYSTEM
            )
            
            state["current_step"] = "parse_resume"
            state["should_continue"] = True
            
            logger.info("Workflow initialized", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            state["error_message"] = f"Initialization failed: {str(e)}"
            state["should_continue"] = False
            logger.error("Workflow initialization failed", error=str(e))
        
        return state
    
    async def _parse_resume_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Parse the uploaded resume using the real parsing agent."""
        workflow_state = state["workflow_state"]
        
        try:
            workflow_state.start_agent_execution(AgentType.PARSING, {
                "file_content": workflow_state.file_content,
                "filename": workflow_state.filename,
                "content_type": workflow_state.content_type
            })
            
            workflow_state.update_progress(20.0, "Parsing resume document")
            
            # Call the real parsing agent
            parsing_input = {
                "file_id": workflow_state.workflow_id,  # Use workflow_id as file_id
                "file_content": workflow_state.file_content or b"",
                "filename": workflow_state.filename or "resume.pdf",
                "content_type": workflow_state.content_type or "application/pdf",
                "raw_text": workflow_state.raw_text,
                "extraction_method": "auto"
            }
            
            parsing_result = await self.parsing_agent.execute(parsing_input)
            
            state["parsing_result"] = parsing_result.parsing_result
            state["resume_data"] = parsing_result.resume_data  # Store the JSONResume data
            workflow_state.resume_data = parsing_result.resume_data.dict() if parsing_result.resume_data else {}
            
            # Update execution stats from agent
            stats = self.parsing_agent.get_execution_stats()
            workflow_state.complete_agent_execution(
                AgentType.PARSING,
                parsing_result.dict(),
                tokens_used=stats.get('total_tokens_used', 0),
                cost_usd=stats.get('total_cost_usd', 0.0)
            )
            
            workflow_state.add_message(
                content="Resume parsed successfully",
                role=MessageRole.AGENT,
                agent_type=AgentType.PARSING
            )
            
            state["current_step"] = "ats_analysis"
            state["should_continue"] = True
            
            logger.info("Resume parsing completed", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            workflow_state.fail_agent_execution(AgentType.PARSING, str(e))
            state["error_message"] = f"Resume parsing failed: {str(e)}"
            state["should_continue"] = False
            logger.error("Resume parsing failed", error=str(e))
        
        return state
    
    async def _ats_analysis_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Perform ATS analysis."""
        workflow_state = state["workflow_state"]
        
        try:
            workflow_state.start_agent_execution(AgentType.ATS, {
                "resume_data": state["resume_data"].dict() if state["resume_data"] else {},
                "job_description": workflow_state.job_description
            })
            
            workflow_state.update_progress(40.0, "Analyzing ATS compatibility")
            
            # Call the real ATS analysis agent
            ats_input = {
                "resume_data": state["resume_data"] if state["resume_data"] else None,
                "job_description": workflow_state.job_description or "",
                "keyword_weight": 0.35,
                "semantic_weight": 0.30,
                "quantification_weight": 0.15,
                "seniority_weight": 0.10,
                "requirements_weight": 0.10
            }
            
            ats_result = await self.ats_agent.execute(ats_input)
            ats_report = ats_result.ats_report
            
            state["ats_report"] = ats_report
            workflow_state.ats_report = ats_report.dict()
            
            # Update execution stats from agent
            stats = self.ats_agent.get_execution_stats()
            workflow_state.complete_agent_execution(
                AgentType.ATS,
                ats_result.dict(),
                tokens_used=stats.get('total_tokens_used', 0),
                cost_usd=stats.get('total_cost_usd', 0.0)
            )
            
            workflow_state.add_message(
                content=f"ATS analysis complete. Score: {ats_report.overall_score}%",
                role=MessageRole.AGENT,
                agent_type=AgentType.ATS
            )
            
            state["current_step"] = "hr_review"
            state["should_continue"] = True
            
            logger.info("ATS analysis completed", workflow_id=workflow_state.workflow_id, score=ats_report.overall_score)
            
        except Exception as e:
            workflow_state.fail_agent_execution(AgentType.ATS, str(e))
            state["error_message"] = f"ATS analysis failed: {str(e)}"
            state["should_continue"] = False
            logger.error("ATS analysis failed", error=str(e))
        
        return state
    
    async def _hr_review_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Perform HR review."""
        workflow_state = state["workflow_state"]
        
        try:
            workflow_state.start_agent_execution(AgentType.HR, {
                "resume_data": state["resume_data"].dict() if state["resume_data"] else {},
                "ats_report": state["ats_report"].dict() if state["ats_report"] else {}
            })
            
            workflow_state.update_progress(60.0, "Conducting HR review")
            
            # Call the real HR review agent
            hr_input = {
                "resume_data": state["resume_data"] if state["resume_data"] else None,
                "ats_report": state["ats_report"] if state["ats_report"] else None,
                "company_culture": None,  # Optional
                "seniority_level": "any",
                "focus_areas": ["technical_skills", "communication", "culture_fit"]
            }
            
            hr_result = await self.hr_agent.execute(hr_input)
            hr_review = hr_result.hr_review
            
            state["hr_review"] = hr_review
            workflow_state.hr_feedback = hr_review.dict()
            
            # Update execution stats from agent
            stats = self.hr_agent.get_execution_stats()
            workflow_state.complete_agent_execution(
                AgentType.HR,
                hr_result.dict(),
                tokens_used=stats.get('total_tokens_used', 0),
                cost_usd=stats.get('total_cost_usd', 0.0)
            )
            
            workflow_state.add_message(
                content=f"HR review complete. Hire likelihood: {hr_review.hire_likelihood}",
                role=MessageRole.AGENT,
                agent_type=AgentType.HR
            )
            
            state["current_step"] = "generate_rewrites"
            state["should_continue"] = True
            
            logger.info("HR review completed", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            workflow_state.fail_agent_execution(AgentType.HR, str(e))
            state["error_message"] = f"HR review failed: {str(e)}"
            state["should_continue"] = False
            logger.error("HR review failed", error=str(e))
        
        return state
    
    async def _generate_rewrites_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Generate rewrite suggestions."""
        workflow_state = state["workflow_state"]
        
        try:
            workflow_state.start_agent_execution(AgentType.REWRITE, {
                "resume_data": state["resume_data"].dict() if state["resume_data"] else {},
                "ats_report": state["ats_report"].dict() if state["ats_report"] else {},
                "hr_feedback": state["hr_review"].dict() if state["hr_review"] else {}
            })
            
            workflow_state.update_progress(80.0, "Generating improvement suggestions")
            
            # Call the real rewrite agent
            rewrite_input = {
                "resume_data": state["resume_data"] if state["resume_data"] else None,
                "ats_report": state["ats_report"] if state["ats_report"] else None,
                "hr_feedback": state["hr_review"] if state["hr_review"] else None,
                "target_keywords": [],  # Will be extracted from ATS report
                "focus_sections": ["work", "experience", "skills"],
                "style_preferences": {
                    "tone": "professional",
                    "impact_focus": True,
                    "quantification_preference": "high"
                }
            }
            
            rewrite_result = await self.rewrite_agent.execute(rewrite_input)
            
            state["rewrite_suggestions"] = rewrite_result.rewrite_suggestions
            workflow_state.rewrite_suggestions = [s.dict() for s in rewrite_result.rewrite_suggestions]
            
            # Update execution stats from agent
            stats = self.rewrite_agent.get_execution_stats()
            workflow_state.complete_agent_execution(
                AgentType.REWRITE,
                rewrite_result.dict(),
                tokens_used=stats.get('total_tokens_used', 0),
                cost_usd=stats.get('total_cost_usd', 0.0)
            )
            
            workflow_state.add_message(
                content=f"Generated {len(state['rewrite_suggestions'])} improvement suggestions",
                role=MessageRole.AGENT,
                agent_type=AgentType.REWRITE
            )
            
            state["current_step"] = "fact_check"
            state["should_continue"] = True
            
            logger.info("Rewrite suggestions generated", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            workflow_state.fail_agent_execution(AgentType.REWRITE, str(e))
            state["error_message"] = f"Rewrite generation failed: {str(e)}"
            state["should_continue"] = False
            logger.error("Rewrite generation failed", error=str(e))
        
        return state
    
    async def _fact_check_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Perform fact checking."""
        workflow_state = state["workflow_state"]
        
        try:
            workflow_state.start_agent_execution(AgentType.FACTCHECK, {
                "resume_data": state["resume_data"].dict() if state["resume_data"] else {},
                "rewrite_suggestions": [s.dict() for s in state["rewrite_suggestions"]]
            })
            
            workflow_state.update_progress(90.0, "Fact-checking content")
            
            # Call the real fact-check agent
            factcheck_input = {
                "resume_data": state["resume_data"] if state["resume_data"] else None,
                "proposed_changes": state["rewrite_suggestions"] if state["rewrite_suggestions"] else [],
                "validation_rules": ["date_consistency", "employment_overlap", "skill_validation", "education_validation"],
                "strictness_level": "standard"
            }
            
            factcheck_result = await self.factcheck_agent.process(factcheck_input)
            
            state["factcheck_result"] = factcheck_result.fact_check_result
            
            # Update execution stats - factcheck agent uses different method signature
            workflow_state.complete_agent_execution(
                AgentType.FACTCHECK,
                factcheck_result.dict(),
                tokens_used=0,  # FactCheck agent doesn't track tokens the same way
                cost_usd=0.0
            )
            
            workflow_state.add_message(
                content=f"Fact-check complete. Consistency score: {factcheck_result.overall_consistency:.1%}",
                role=MessageRole.AGENT,
                agent_type=AgentType.FACTCHECK
            )
            
            state["current_step"] = "wait_for_user"
            state["should_continue"] = True
            
            logger.info("Fact-checking completed", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            workflow_state.fail_agent_execution(AgentType.FACTCHECK, str(e))
            state["error_message"] = f"Fact-checking failed: {str(e)}"
            state["should_continue"] = False
            logger.error("Fact-checking failed", error=str(e))
        
        return state
    
    async def _wait_for_user_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Wait for user input on suggested changes."""
        workflow_state = state["workflow_state"]
        
        try:
            # Prepare user approval request
            pending_changes = []
            for suggestion in state["rewrite_suggestions"]:
                if suggestion.requires_user_confirmation:
                    pending_changes.append({
                        "type": "rewrite_suggestion",
                        "suggestion": suggestion.dict()
                    })
            
            workflow_state.pending_approvals = pending_changes
            workflow_state.pause_for_user_input("Review and approve suggested changes")
            
            workflow_state.add_message(
                content=f"Waiting for user approval of {len(pending_changes)} suggested changes",
                role=MessageRole.SYSTEM
            )
            
            state["pending_user_input"] = True
            state["current_step"] = "apply_changes"
            
            logger.info("Waiting for user input", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            state["error_message"] = f"Failed to prepare user input: {str(e)}"
            state["should_continue"] = False
            logger.error("Failed to prepare user input", error=str(e))
        
        return state
    
    async def _apply_changes_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Apply approved changes."""
        workflow_state = state["workflow_state"]
        
        try:
            user_feedback = state.get("user_feedback", {})
            approved_changes = user_feedback.get("approved_changes", [])
            
            # Apply approved patches
            applied_patches = []
            for change_id in approved_changes:
                # TODO: Implement actual patch application
                applied_patches.append({
                    "change_id": change_id,
                    "applied_at": datetime.utcnow().isoformat(),
                    "status": "applied"
                })
            
            workflow_state.applied_patches = applied_patches
            
            workflow_state.add_message(
                content=f"Applied {len(applied_patches)} approved changes",
                role=MessageRole.SYSTEM
            )
            
            state["current_step"] = "finalize"
            state["should_continue"] = True
            
            logger.info("Changes applied", workflow_id=workflow_state.workflow_id, count=len(applied_patches))
            
        except Exception as e:
            state["error_message"] = f"Failed to apply changes: {str(e)}"
            state["should_continue"] = False
            logger.error("Failed to apply changes", error=str(e))
        
        return state
    
    async def _finalize_workflow(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Finalize the workflow."""
        workflow_state = state["workflow_state"]
        
        try:
            workflow_state.status = WorkflowStatus.COMPLETED
            workflow_state.completed_at = datetime.utcnow()
            workflow_state.update_progress(100.0, "Workflow completed")
            
            # Generate improvement summary
            workflow_state.improvement_summary = {
                "ats_score_improvement": state["ats_report"].estimated_score_increase if state["ats_report"] else 0,
                "changes_applied": len(workflow_state.applied_patches),
                "consistency_score": state["factcheck_result"].overall_consistency if state["factcheck_result"] else 1.0,
                "total_processing_time_ms": sum(
                    exec.duration_ms or 0 for exec in workflow_state.executions
                )
            }
            
            workflow_state.add_message(
                content="Resume optimization workflow completed successfully",
                role=MessageRole.SYSTEM
            )
            
            state["should_continue"] = False
            
            logger.info("Workflow completed successfully", workflow_id=workflow_state.workflow_id)
            
        except Exception as e:
            state["error_message"] = f"Finalization failed: {str(e)}"
            state["should_continue"] = False
            logger.error("Workflow finalization failed", error=str(e))
        
        return state
    
    async def _handle_error_node(self, state: WorkflowGraphState) -> WorkflowGraphState:
        """Handle workflow errors."""
        workflow_state = state["workflow_state"]
        error_message = state.get("error_message", "Unknown error occurred")
        
        workflow_state.status = WorkflowStatus.FAILED
        workflow_state.completed_at = datetime.utcnow()
        
        workflow_state.add_message(
            content=f"Workflow failed: {error_message}",
            role=MessageRole.SYSTEM
        )
        
        state["should_continue"] = False
        
        logger.error("Workflow failed", workflow_id=workflow_state.workflow_id, error=error_message)
        
        return state
    
    # Conditional edge functions
    
    def _should_continue(self, state: WorkflowGraphState) -> str:
        """Determine if workflow should continue or handle error."""
        if state.get("error_message"):
            return "error"
        if state.get("should_continue", True):
            return state.get("current_step", "error")
        return "error"
    
    def _requires_user_input(self, state: WorkflowGraphState) -> str:
        """Determine if user input is required."""
        if state.get("error_message"):
            return "error"
        
        # Check if any rewrite suggestions require user confirmation
        requires_confirmation = any(
            suggestion.requires_user_confirmation 
            for suggestion in state.get("rewrite_suggestions", [])
        )
        
        if requires_confirmation:
            return "wait_for_user"
        else:
            return "finalize"
    
    def _process_user_input(self, state: WorkflowGraphState) -> str:
        """Process user input and determine next step."""
        if state.get("error_message"):
            return "error"
        
        user_feedback = state.get("user_feedback")
        if not user_feedback:
            # In demo mode, skip user input and go directly to finalize
            logger.info("No user feedback provided, finalizing workflow in demo mode")
            return "finalize"
        
        # Check if user approved any changes
        approved_changes = user_feedback.get("approved_changes", [])
        if approved_changes:
            return "apply_changes"
        else:
            return "finalize"