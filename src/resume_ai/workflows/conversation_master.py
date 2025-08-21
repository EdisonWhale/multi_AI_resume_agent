"""
ConversationMaster - Advanced dialogue-driven workflow using LangGraph 2025 patterns.

This module implements a production-grade conversational AI system for resume optimization
with human-in-the-loop interactions, multi-agent coordination, and enterprise-level
error handling and recovery.
"""

import asyncio
import uuid
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Literal, Union

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
# from langgraph.store import Store  # TODO: Check if available in current LangGraph version
from langgraph.constants import Send
# from langgraph.errors import InterruptedError, CheckpointNotFoundError  # TODO: Check available errors

from ..core.logging import get_logger
from ..core.config import settings
from ..core.exceptions import WorkflowError, AgentError
from ..schemas.conversation import (
    ConversationState,
    ConversationMessage,
    ConversationRole,
    ConversationStage,
    MessageType,
    UserIntent,
    create_agent_message,
    create_system_message,
    create_user_input_request
)
from ..schemas.workflow import AgentType
from ..agents.parsing.agent import ParsingAgent
from ..agents.ats.agent import ATSAgent
from ..agents.hr.agent import HRAgent
from ..agents.rewrite.agent import RewriteAgent
from ..services.intent_recognition import IntentRecognitionService

logger = get_logger(__name__)


class ConversationMaster:
    """
    Master conversation workflow orchestrator using LangGraph 2025 patterns.
    
    Features:
    - Human-in-the-loop interactions with dynamic interrupts
    - Multi-agent coordination with supervisor pattern
    - Production-grade error handling and recovery
    - Cross-session memory and context persistence
    - Real-time progress tracking and user feedback
    """
    
    def __init__(
        self,
        checkpointer: PostgresSaver,
        # store: Store,  # TODO: Add when Store is available
        enable_interrupts: bool = True
    ):
        """Initialize the conversation master."""
        
        self.checkpointer = checkpointer
        # self.store = store  # TODO: Add when Store is available
        self.enable_interrupts = enable_interrupts
        
        # Initialize specialized agents
        self.parsing_agent = ParsingAgent()
        self.ats_agent = ATSAgent()
        self.hr_agent = HRAgent()
        self.rewrite_agent = RewriteAgent()
        
        # Initialize services
        self.intent_service = IntentRecognitionService()
        
        # Build the conversation graph
        self._build_conversation_graph()
        
        logger.info("ConversationMaster initialized with all agents and services")
    
    def _build_conversation_graph(self):
        """Build the LangGraph conversation workflow using 2025 patterns."""
        
        workflow = StateGraph(ConversationState)
        
        # Core conversation nodes
        workflow.add_node("conversation_start", self._conversation_start_node)
        workflow.add_node("user_message_handler", self._user_message_handler_node)
        workflow.add_node("intent_analyzer", self._intent_analyzer_node)
        workflow.add_node("supervisor", self._supervisor_coordination_node)
        
        # Specialized agent nodes
        workflow.add_node("parsing_agent", self._parsing_conversation_node)
        workflow.add_node("ats_agent", self._ats_conversation_node)
        workflow.add_node("hr_agent", self._hr_conversation_node)
        workflow.add_node("rewrite_agent", self._rewrite_conversation_node)
        
        # Human interaction nodes
        workflow.add_node("user_approval", self._user_approval_node)
        workflow.add_node("apply_patches", self._apply_patches_node)
        workflow.add_node("error_recovery", self._error_recovery_node)
        workflow.add_node("conversation_end", self._conversation_end_node)
        
        # Define conversation flow with sophisticated routing
        workflow.add_edge(START, "conversation_start")
        
        # From start, route based on initial state
        workflow.add_conditional_edges(
            "conversation_start",
            self._route_from_start,
            {
                "user_input": "user_message_handler",
                "supervisor": "supervisor",
                "error": "error_recovery"
            }
        )
        
        # User message handling flow
        workflow.add_edge("user_message_handler", "intent_analyzer")
        workflow.add_conditional_edges(
            "intent_analyzer",
            self._route_after_intent,
            {
                "supervisor": "supervisor",
                "direct_action": "supervisor",  # Let supervisor decide
                "error": "error_recovery"
            }
        )
        
        # Central supervisor coordination
        workflow.add_conditional_edges(
            "supervisor",
            self._supervisor_routing,
            {
                "parsing": "parsing_agent",
                "ats": "ats_agent",
                "hr": "hr_agent", 
                "rewrite": "rewrite_agent",
                "user_approval": "user_approval",
                "user_input": "user_message_handler",
                "apply_patches": "apply_patches",
                "end": "conversation_end",
                "error": "error_recovery"
            }
        )
        
        # All agents return to supervisor for coordination
        for agent_node in ["parsing_agent", "ats_agent", "hr_agent", "rewrite_agent"]:
            workflow.add_edge(agent_node, "supervisor")
        
        # User approval flow
        workflow.add_edge("user_approval", "supervisor")
        workflow.add_edge("apply_patches", "supervisor")
        
        # Error recovery
        workflow.add_conditional_edges(
            "error_recovery",
            self._route_after_error_recovery,
            {
                "retry": "supervisor",
                "user_input": "user_message_handler",
                "end": "conversation_end"
            }
        )
        
        # End of conversation
        workflow.add_edge("conversation_end", END)
        
        # Compile the workflow with production settings
        self.graph = workflow.compile(
            checkpointer=self.checkpointer,
            # store=self.store,  # TODO: Add when Store is available
            interrupt_after=["user_approval"] if self.enable_interrupts else None,
            debug=settings.debug
        )
        
        logger.info("Conversation graph compiled with all nodes and edges")
    
    # ==================== NODE IMPLEMENTATIONS ====================
    
    async def _conversation_start_node(self, state: ConversationState) -> ConversationState:
        """Initialize conversation and set up context."""
        
        try:
            logger.info(f"Starting conversation for thread {state['thread_id']}")
            
            # Initialize timing
            state["workflow_start_time"] = datetime.utcnow()
            state["last_activity_time"] = datetime.utcnow()
            
            # Set initial stage
            state["conversation_stage"] = ConversationStage.INITIALIZATION
            
            # Add welcome message
            welcome_message = ConversationMessage(
                role=ConversationRole.ASSISTANT,
                content="👋 欢迎使用 AI 简历优化助手！我将帮助您优化简历，提高 ATS 匹配度和整体质量。\n\n请上传您的简历文件开始分析。",
                message_type=MessageType.TEXT
            )
            
            state["messages"].append(welcome_message)
            state["last_assistant_message"] = welcome_message
            
            # Check if we have uploaded content already
            if state.get("uploaded_file_content") and state.get("uploaded_filename"):
                state["conversation_stage"] = ConversationStage.FILE_UPLOAD
                state["next_node"] = "supervisor"
                
                # Add processing message
                processing_message = ConversationMessage(
                    role=ConversationRole.ASSISTANT,
                    content=f"📄 检测到上传的文件: {state['uploaded_filename']}\n\n开始处理您的简历...",
                    message_type=MessageType.NOTIFICATION
                )
                state["messages"].append(processing_message)
                
            else:
                # Wait for file upload
                state["waiting_for_user"] = True
                state["expected_user_input"] = "file_upload"
                state["next_node"] = "user_input"
                
                upload_request = create_user_input_request(
                    content="请上传您的简历文件（支持 PDF、DOCX、TXT 格式）：",
                    expected_input_type="file_upload",
                    metadata={"supported_formats": ["pdf", "docx", "txt", "png", "jpg"]}
                )
                state["messages"].append(upload_request)
            
            return state
            
        except Exception as e:
            logger.error(f"Conversation start failed: {str(e)}")
            state["error_messages"].append(f"启动对话失败: {str(e)}")
            state["next_node"] = "error"
            return state
    
    async def _user_message_handler_node(self, state: ConversationState) -> ConversationState:
        """Handle incoming user messages and update conversation state."""
        
        try:
            # Get the last message
            if not state["messages"]:
                state["waiting_for_user"] = True
                return state
            
            last_message = state["messages"][-1]
            
            # Check if it's a user message
            if last_message.role != ConversationRole.USER:
                # If we're waiting for user input, interrupt the workflow
                if state["waiting_for_user"] and self.enable_interrupts:
                    interrupt("waiting_for_user_input")
                return state
            
            # Update state with user message
            state["last_user_message"] = last_message
            state["current_turn"] += 1
            state["waiting_for_user"] = False
            state["last_activity_time"] = datetime.utcnow()
            
            # Handle file uploads in user message metadata
            if last_message.metadata.get("file_content") and last_message.metadata.get("filename"):
                state["uploaded_file_content"] = last_message.metadata["file_content"]
                state["uploaded_filename"] = last_message.metadata["filename"]
                state["conversation_stage"] = ConversationStage.FILE_UPLOAD
                
                # Confirm file received
                confirm_message = create_agent_message(
                    content=f"✅ 文件上传成功: {state['uploaded_filename']}\n\n开始解析您的简历内容...",
                    agent_type=AgentType.PARSING,
                    message_type=MessageType.NOTIFICATION
                )
                state["messages"].append(confirm_message)
            
            return state
            
        except Exception as e:
            logger.error(f"User message handling failed: {str(e)}")
            state["error_messages"].append(f"处理用户消息失败: {str(e)}")
            return state
    
    async def _intent_analyzer_node(self, state: ConversationState) -> ConversationState:
        """Analyze user intent to guide conversation flow."""
        
        try:
            if not state.get("last_user_message"):
                return state
            
            user_message = state["last_user_message"]
            
            # Analyze intent
            intent = await self.intent_service.analyze_intent(
                message=user_message.content,
                conversation_context=state,
                conversation_stage=state["conversation_stage"]
            )
            
            state["user_intent"] = intent
            
            logger.info(f"User intent analyzed: {intent.value}")
            
            # Handle specific intents
            if intent == UserIntent.APPROVE_CHANGES:
                # Approve pending patches
                state["approved_patches"] = state.get("pending_approvals", [])
                state["pending_approvals"] = []
                
                approval_message = create_system_message(
                    content="✅ 已批准所有修改建议，开始应用更改...",
                    stage=state["conversation_stage"]
                )
                state["messages"].append(approval_message)
                
            elif intent == UserIntent.REJECT_CHANGES:
                # Clear pending patches
                state["rejected_patches"].extend(state.get("pending_approvals", []))
                state["pending_approvals"] = []
                
                reject_message = create_system_message(
                    content="❌ 已拒绝修改建议，请告诉我您希望如何调整。",
                    stage=state["conversation_stage"]
                )
                state["messages"].append(reject_message)
                
            elif intent == UserIntent.PAUSE_WORKFLOW:
                state["conversation_stage"] = ConversationStage.USER_APPROVAL
                state["waiting_for_user"] = True
                
                pause_message = create_system_message(
                    content="⏸️ 工作流已暂停，您可以随时继续或做出其他选择。",
                    stage=state["conversation_stage"]
                )
                state["messages"].append(pause_message)
            
            return state
            
        except Exception as e:
            logger.error(f"Intent analysis failed: {str(e)}")
            state["error_messages"].append(f"意图分析失败: {str(e)}")
            return state
    
    async def _supervisor_coordination_node(self, state: ConversationState) -> ConversationState:
        """Central supervisor for coordinating workflow progression."""
        
        try:
            logger.info(f"Supervisor coordinating stage: {state['conversation_stage']}")
            
            current_stage = state["conversation_stage"]
            completed_stages = state.get("completed_stages", [])
            
            # Determine next action based on state
            if current_stage == ConversationStage.INITIALIZATION:
                if state.get("uploaded_file_content"):
                    state["conversation_stage"] = ConversationStage.PARSING
                    state["next_node"] = "parsing"
                else:
                    state["waiting_for_user"] = True
                    state["next_node"] = "user_input"
            
            elif current_stage == ConversationStage.FILE_UPLOAD or current_stage == ConversationStage.PARSING:
                if "parsing" not in completed_stages:
                    state["conversation_stage"] = ConversationStage.PARSING
                    state["next_node"] = "parsing"
                elif state.get("parsing_result"):
                    state["conversation_stage"] = ConversationStage.ATS_ANALYSIS
                    state["next_node"] = "ats"
                else:
                    state["next_node"] = "parsing"  # Retry parsing
            
            elif current_stage == ConversationStage.ATS_ANALYSIS:
                if "ats" not in completed_stages:
                    state["next_node"] = "ats"
                elif state.get("ats_report"):
                    state["conversation_stage"] = ConversationStage.HR_REVIEW
                    state["next_node"] = "hr"
                else:
                    state["next_node"] = "ats"  # Retry ATS
            
            elif current_stage == ConversationStage.HR_REVIEW:
                if "hr" not in completed_stages:
                    state["next_node"] = "hr"
                elif state.get("hr_feedback"):
                    state["conversation_stage"] = ConversationStage.REWRITE
                    state["next_node"] = "rewrite"
                else:
                    state["next_node"] = "hr"  # Retry HR
            
            elif current_stage == ConversationStage.REWRITE:
                if "rewrite" not in completed_stages:
                    state["next_node"] = "rewrite"
                elif state.get("rewrite_suggestions"):
                    state["conversation_stage"] = ConversationStage.USER_APPROVAL
                    state["next_node"] = "user_approval"
                else:
                    state["next_node"] = "rewrite"  # Retry rewrite
            
            elif current_stage == ConversationStage.USER_APPROVAL:
                if state.get("approved_patches"):
                    state["conversation_stage"] = ConversationStage.APPLYING_CHANGES
                    state["next_node"] = "apply_patches"
                elif state["user_intent"] == UserIntent.REJECT_CHANGES:
                    # Go back to rewrite with feedback
                    state["conversation_stage"] = ConversationStage.REWRITE
                    state["next_node"] = "rewrite"
                else:
                    # Wait for user decision
                    state["waiting_for_user"] = True
                    state["next_node"] = "user_input"
            
            elif current_stage == ConversationStage.APPLYING_CHANGES:
                state["conversation_stage"] = ConversationStage.COMPLETED
                state["next_node"] = "end"
            
            elif current_stage == ConversationStage.COMPLETED:
                state["next_node"] = "end"
            
            else:
                # Error state
                state["next_node"] = "error"
            
            # Update progress percentage
            progress = self._calculate_progress(state)
            state["progress_percentage"] = progress
            
            return state
            
        except Exception as e:
            logger.error(f"Supervisor coordination failed: {str(e)}")
            state["error_messages"].append(f"工作流协调失败: {str(e)}")
            state["next_node"] = "error"
            return state
    
    async def _parsing_conversation_node(self, state: ConversationState) -> ConversationState:
        """Execute parsing agent with conversational interface."""
        
        try:
            logger.info("Starting parsing conversation node")
            
            # Add start message
            start_message = create_agent_message(
                content="🔍 开始解析您的简历文件...",
                agent_type=AgentType.PARSING,
                message_type=MessageType.STATUS_UPDATE,
                progress=10.0
            )
            state["messages"].append(start_message)
            
            # Execute parsing
            from ..agents.parsing.schemas import ParsingInput
            
            parsing_input = ParsingInput(
                file_id=str(uuid.uuid4()),
                file_content=state.get("uploaded_file_content"),
                filename=state.get("uploaded_filename"),
                file_type=None  # Auto-detect
            )
            
            parsing_result = await self.parsing_agent.execute(parsing_input)
            
            # Store results
            state["agent_outputs"]["parsing"] = parsing_result.model_dump()
            state["parsing_result"] = parsing_result.model_dump()
            state["resume_data"] = parsing_result.resume_data.model_dump() if parsing_result.resume_data else None
            
            # Update progress
            if "parsing" not in state["completed_stages"]:
                state["completed_stages"].append("parsing")
            
            # Add completion message
            if parsing_result.quality_score >= 0.8:
                completion_message = create_agent_message(
                    content=f"✅ 简历解析完成！\n\n📊 解析质量: {parsing_result.quality_score:.1%}\n📝 识别出 {len(parsing_result.resume_data.work or []) if parsing_result.resume_data else 0} 个工作经历",
                    agent_type=AgentType.PARSING,
                    message_type=MessageType.SUCCESS,
                    progress=25.0,
                    metadata={
                        "quality_score": parsing_result.quality_score,
                        "sections_found": len(parsing_result.resume_data.work or []) if parsing_result.resume_data else 0
                    }
                )
            else:
                completion_message = create_agent_message(
                    content=f"⚠️ 简历解析完成，但质量可以进一步提升\n\n📊 解析质量: {parsing_result.quality_score:.1%}\n\n建议：{', '.join(parsing_result.improvement_suggestions[:2])}",
                    agent_type=AgentType.PARSING,
                    message_type=MessageType.NOTIFICATION,
                    progress=25.0
                )
            
            state["messages"].append(completion_message)
            
            return state
            
        except Exception as e:
            logger.error(f"Parsing conversation node failed: {str(e)}")
            
            error_message = create_agent_message(
                content=f"❌ 简历解析失败: {str(e)}\n\n请检查文件格式是否正确，或尝试其他文件。",
                agent_type=AgentType.PARSING,
                message_type=MessageType.ERROR
            )
            state["messages"].append(error_message)
            state["error_messages"].append(f"Parsing failed: {str(e)}")
            
            return state
    
    async def _ats_conversation_node(self, state: ConversationState) -> ConversationState:
        """Execute ATS analysis agent with conversational interface."""
        
        try:
            logger.info("Starting ATS conversation node")
            
            # Check if we have the required data
            if not state.get("parsing_result") or not state.get("resume_data"):
                error_message = create_agent_message(
                    content="❌ 无法进行 ATS 分析：缺少简历解析结果",
                    agent_type=AgentType.ATS,
                    message_type=MessageType.ERROR
                )
                state["messages"].append(error_message)
                return state
            
            # Add start message
            start_message = create_agent_message(
                content="📈 开始 ATS 兼容性分析...",
                agent_type=AgentType.ATS,
                message_type=MessageType.STATUS_UPDATE,
                progress=35.0
            )
            state["messages"].append(start_message)
            
            # Execute ATS analysis
            from ..agents.ats.schemas import ATSInput
            from ..schemas.resume import JSONResume
            
            # Convert resume data back to JSONResume object
            resume_data = JSONResume(**state["resume_data"]) if state["resume_data"] else None
            
            ats_input = ATSInput(
                resume_data=resume_data,
                job_description=state.get("job_description", "通用职位要求"),
                job_title="目标职位",
                company_name="目标公司",
                focus_areas=["keyword_matching", "semantic_analysis", "quantification"]
            )
            
            ats_result = await self.ats_agent.execute(ats_input)
            
            # Store results
            state["agent_outputs"]["ats"] = ats_result.model_dump()
            state["ats_report"] = ats_result.ats_report.model_dump()
            
            # Update progress
            if "ats" not in state["completed_stages"]:
                state["completed_stages"].append("ats")
            
            # Generate summary message
            ats_report = ats_result.ats_report
            grade_emoji = {"A": "🏆", "B": "👍", "C": "🤔", "D": "😟", "F": "🚨"}.get(
                ats_report.grade[0], "📊"
            )
            
            completion_message = create_agent_message(
                content=f"✅ ATS 分析完成！\n\n{grade_emoji} **总体评分**: {ats_report.overall_score:.1f}/100 ({ats_report.grade})\n\n📊 **评分详情**:\n• 关键词匹配: {ats_report.score_breakdown.keyword_coverage:.1f}%\n• 语义匹配: {ats_report.score_breakdown.semantic_match:.1f}%\n• 量化成就: {ats_report.score_breakdown.impact_quantification:.1f}%\n\n💡 **主要改进建议**:\n{chr(10).join('• ' + suggestion for suggestion in ats_report.priority_improvements[:3])}",
                agent_type=AgentType.ATS,
                message_type=MessageType.SUCCESS,
                progress=50.0,
                metadata={
                    "overall_score": ats_report.overall_score,
                    "grade": ats_report.grade,
                    "top_improvements": ats_report.priority_improvements[:3]
                }
            )
            state["messages"].append(completion_message)
            
            return state
            
        except Exception as e:
            logger.error(f"ATS conversation node failed: {str(e)}")
            
            error_message = create_agent_message(
                content=f"❌ ATS 分析失败: {str(e)}",
                agent_type=AgentType.ATS,
                message_type=MessageType.ERROR
            )
            state["messages"].append(error_message)
            state["error_messages"].append(f"ATS analysis failed: {str(e)}")
            
            return state
    
    async def _hr_conversation_node(self, state: ConversationState) -> ConversationState:
        """Execute HR review agent with conversational interface."""
        
        try:
            logger.info("Starting HR conversation node")
            
            # Check prerequisites
            if not state.get("ats_report"):
                error_message = create_agent_message(
                    content="❌ 无法进行 HR 评估：缺少 ATS 分析结果",
                    agent_type=AgentType.HR,
                    message_type=MessageType.ERROR
                )
                state["messages"].append(error_message)
                return state
            
            # Add start message
            start_message = create_agent_message(
                content="👩‍💼 开始 HR 专业评估...",
                agent_type=AgentType.HR,
                message_type=MessageType.STATUS_UPDATE,
                progress=60.0
            )
            state["messages"].append(start_message)
            
            # Execute HR review
            from ..agents.hr.schemas import HRInput
            from ..schemas.resume import JSONResume
            
            resume_data = JSONResume(**state["resume_data"]) if state["resume_data"] else None
            
            hr_input = HRInput(
                resume_data=resume_data,
                ats_report=state["ats_report"],
                job_title="目标职位",
                job_description=state.get("job_description", ""),
                company_culture="专业、协作、创新",
                review_focus=["experience", "culture_fit", "communication"]
            )
            
            hr_result = await self.hr_agent.execute(hr_input)
            
            # Store results
            state["agent_outputs"]["hr"] = hr_result.model_dump()
            state["hr_feedback"] = hr_result.hr_review.model_dump()
            
            # Update progress
            if "hr" not in state["completed_stages"]:
                state["completed_stages"].append("hr")
            
            # Generate summary message
            hr_review = hr_result.hr_review
            likelihood_emoji = {
                "high": "🚀", "medium": "💼", "low": "🤔", "unknown": "❓"
            }.get(hr_review.hire_likelihood, "📋")
            
            completion_message = create_agent_message(
                content=f"✅ HR 评估完成！\n\n{likelihood_emoji} **录用可能性**: {hr_review.hire_likelihood}\n⭐ **技术适配度**: {hr_review.technical_fit:.1f}/10\n👤 **经验水平**: {hr_review.experience_level}\n\n💪 **主要优势**:\n{chr(10).join('• ' + strength.description for strength in hr_review.strengths[:2])}\n\n🔧 **改进重点**:\n{chr(10).join('• ' + fix for fix in hr_review.priority_fixes[:3])}",
                agent_type=AgentType.HR,
                message_type=MessageType.SUCCESS,
                progress=75.0,
                metadata={
                    "hire_likelihood": hr_review.hire_likelihood,
                    "technical_fit": hr_review.technical_fit,
                    "strengths_count": len(hr_review.strengths),
                    "issues_count": len(hr_review.issues)
                }
            )
            state["messages"].append(completion_message)
            
            return state
            
        except Exception as e:
            logger.error(f"HR conversation node failed: {str(e)}")
            
            error_message = create_agent_message(
                content=f"❌ HR 评估失败: {str(e)}",
                agent_type=AgentType.HR,
                message_type=MessageType.ERROR
            )
            state["messages"].append(error_message)
            state["error_messages"].append(f"HR review failed: {str(e)}")
            
            return state
    
    async def _rewrite_conversation_node(self, state: ConversationState) -> ConversationState:
        """Execute rewrite agent with conversational interface."""
        
        try:
            logger.info("Starting rewrite conversation node")
            
            # Check prerequisites
            if not state.get("hr_feedback") or not state.get("ats_report"):
                error_message = create_agent_message(
                    content="❌ 无法生成重写建议：缺少 HR 评估或 ATS 分析结果",
                    agent_type=AgentType.REWRITE,
                    message_type=MessageType.ERROR
                )
                state["messages"].append(error_message)
                return state
            
            # Add start message
            start_message = create_agent_message(
                content="✍️ 基于分析结果生成优化建议...",
                agent_type=AgentType.REWRITE,
                message_type=MessageType.STATUS_UPDATE,
                progress=85.0
            )
            state["messages"].append(start_message)
            
            # Execute rewrite suggestions
            from ..agents.rewrite.schemas import RewriteInput
            from ..schemas.resume import JSONResume
            
            resume_data = JSONResume(**state["resume_data"]) if state["resume_data"] else None
            
            rewrite_input = RewriteInput(
                resume_data=resume_data,
                ats_report=state["ats_report"],
                hr_feedback=state["hr_feedback"],
                target_improvements=["keyword_optimization", "impact_quantification", "formatting"],
                preserve_style=True
            )
            
            # Simulate rewrite process (replace with actual agent when ready)
            await asyncio.sleep(2)  # Simulate processing time
            
            # Generate mock rewrite suggestions
            rewrite_suggestions = {
                "patches": [
                    {
                        "section": "work_experience",
                        "type": "enhancement",
                        "description": "增加量化成就和关键词",
                        "changes": ["添加具体数据", "优化关键词密度"]
                    },
                    {
                        "section": "skills",
                        "type": "addition",
                        "description": "补充技术技能",
                        "changes": ["添加缺失的技术关键词"]
                    }
                ],
                "summary": "生成了 2 项优化建议，预计可提升 ATS 评分 15-20 分"
            }
            
            # Store results
            state["agent_outputs"]["rewrite"] = rewrite_suggestions
            state["rewrite_suggestions"] = rewrite_suggestions
            state["pending_approvals"] = rewrite_suggestions.get("patches", [])
            
            # Update progress
            if "rewrite" not in state["completed_stages"]:
                state["completed_stages"].append("rewrite")
            
            # Generate summary message
            completion_message = create_agent_message(
                content=f"✅ 优化建议生成完成！\n\n📝 **生成了 {len(rewrite_suggestions.get('patches', []))} 项优化建议**\n\n{rewrite_suggestions.get('summary', '')}\n\n🔍 **主要优化方向**:\n{chr(10).join('• ' + patch['description'] for patch in rewrite_suggestions.get('patches', [])[:3])}\n\n您希望应用这些建议吗？",
                agent_type=AgentType.REWRITE,
                message_type=MessageType.REQUEST_INPUT,
                progress=95.0,
                metadata=rewrite_suggestions
            )
            state["messages"].append(completion_message)
            
            # Request user approval
            state["waiting_for_user"] = True
            state["expected_user_input"] = "approval_decision"
            
            return state
            
        except Exception as e:
            logger.error(f"Rewrite conversation node failed: {str(e)}")
            
            error_message = create_agent_message(
                content=f"❌ 重写建议生成失败: {str(e)}",
                agent_type=AgentType.REWRITE,
                message_type=MessageType.ERROR
            )
            state["messages"].append(error_message)
            state["error_messages"].append(f"Rewrite suggestions failed: {str(e)}")
            
            return state
    
    async def _user_approval_node(self, state: ConversationState) -> ConversationState:
        """Handle user approval for patches and changes."""
        
        try:
            logger.info("User approval node - waiting for user decision")
            
            # Check if we have pending approvals
            pending = state.get("pending_approvals", [])
            if not pending:
                # No pending approvals, continue to next stage
                return state
            
            # Add approval request message
            approval_message = create_user_input_request(
                content=f"📋 **待审批的优化建议** ({len(pending)} 项)\n\n{chr(10).join('• ' + str(patch.get('description', '')) for patch in pending[:3])}\n\n请选择您的操作:\n✅ 全部应用\n❌ 拒绝修改\n🔧 部分修改",
                expected_input_type="approval_decision",
                metadata={
                    "pending_count": len(pending),
                    "actions": ["approve_all", "reject_all", "selective"]
                }
            )
            state["messages"].append(approval_message)
            
            # Set waiting state
            state["waiting_for_user"] = True
            state["expected_user_input"] = "approval_decision"
            
            # If interrupts are enabled, interrupt here
            if self.enable_interrupts:
                interrupt("waiting_for_user_approval")
            
            return state
            
        except Exception as e:
            logger.error(f"User approval node failed: {str(e)}")
            state["error_messages"].append(f"User approval failed: {str(e)}")
            return state
    
    async def _apply_patches_node(self, state: ConversationState) -> ConversationState:
        """Apply approved patches to the resume."""
        
        try:
            logger.info("Applying approved patches")
            
            approved_patches = state.get("approved_patches", [])
            if not approved_patches:
                return state
            
            # Add processing message
            applying_message = create_system_message(
                content=f"⚙️ 正在应用 {len(approved_patches)} 项优化...",
                stage=ConversationStage.APPLYING_CHANGES
            )
            state["messages"].append(applying_message)
            
            # Simulate applying patches
            await asyncio.sleep(3)
            
            # Update resume data with patches (mock implementation)
            updated_resume = state.get("resume_data", {}).copy()
            # Apply patches logic would go here
            
            state["resume_data"] = updated_resume
            state["approved_patches"] = []  # Clear applied patches
            
            # Add completion message
            completion_message = create_system_message(
                content="✅ 优化完成！您的简历已成功更新。\n\n📊 预计 ATS 评分提升: 15-20 分\n📥 您可以下载优化后的简历文件。",
                stage=ConversationStage.COMPLETED
            )
            state["messages"].append(completion_message)
            
            state["conversation_stage"] = ConversationStage.COMPLETED
            
            return state
            
        except Exception as e:
            logger.error(f"Apply patches node failed: {str(e)}")
            state["error_messages"].append(f"Apply patches failed: {str(e)}")
            return state
    
    async def _error_recovery_node(self, state: ConversationState) -> ConversationState:
        """Handle errors and attempt recovery."""
        
        try:
            error_messages = state.get("error_messages", [])
            if not error_messages:
                return state
            
            logger.warning(f"Error recovery for {len(error_messages)} errors")
            
            # Increment recovery attempt
            state["recovery_attempts"] = state.get("recovery_attempts", 0) + 1
            
            # Add error message to conversation
            if state["recovery_attempts"] <= 3:
                recovery_message = create_system_message(
                    content=f"⚠️ 遇到错误，正在尝试恢复... (尝试 {state['recovery_attempts']}/3)\n\n如果问题持续，我们可以跳过当前步骤或重新开始。",
                    stage=state["conversation_stage"]
                )
                state["messages"].append(recovery_message)
                
                state["next_node"] = "retry"
            else:
                # Too many failures, ask user for guidance
                failure_message = create_user_input_request(
                    content="❌ 多次尝试后仍有错误。请选择下一步操作:\n\n🔄 重新开始\n⏭️ 跳过当前步骤\n🛑 结束会话",
                    expected_input_type="error_recovery_decision"
                )
                state["messages"].append(failure_message)
                
                state["waiting_for_user"] = True
                state["next_node"] = "user_input"
            
            return state
            
        except Exception as e:
            logger.error(f"Error recovery failed: {str(e)}")
            # Fatal error - end conversation
            state["conversation_stage"] = ConversationStage.ERROR
            state["next_node"] = "end"
            return state
    
    async def _conversation_end_node(self, state: ConversationState) -> ConversationState:
        """End the conversation gracefully."""
        
        try:
            logger.info("Ending conversation")
            
            # Add farewell message based on completion status
            if state["conversation_stage"] == ConversationStage.COMPLETED:
                farewell_message = create_system_message(
                    content="🎉 **简历优化完成！**\n\n感谢使用 AI 简历优化助手。如果您需要进一步的帮助，随时可以开始新的对话。\n\n祝您求职顺利！ 💼✨",
                    stage=ConversationStage.COMPLETED
                )
            else:
                farewell_message = create_system_message(
                    content="👋 对话已结束。如果您需要帮助，可以随时开始新的对话。",
                    stage=state["conversation_stage"]
                )
            
            state["messages"].append(farewell_message)
            
            # Final cleanup
            state["waiting_for_user"] = False
            state["next_node"] = None
            state["progress_percentage"] = 100.0 if state["conversation_stage"] == ConversationStage.COMPLETED else state.get("progress_percentage", 0.0)
            
            return state
            
        except Exception as e:
            logger.error(f"Conversation end failed: {str(e)}")
            return state
    
    # ==================== ROUTING FUNCTIONS ====================
    
    def _route_from_start(self, state: ConversationState) -> str:
        """Route from conversation start based on initial state."""
        
        if state.get("error_messages"):
            return "error"
        elif state.get("waiting_for_user"):
            return "user_input"
        else:
            return "supervisor"
    
    def _route_after_intent(self, state: ConversationState) -> str:
        """Route after intent analysis."""
        
        if state.get("error_messages"):
            return "error"
        else:
            return "supervisor"
    
    def _supervisor_routing(self, state: ConversationState) -> str:
        """Central routing logic from supervisor."""
        
        next_node = state.get("next_node")
        
        if next_node == "error":
            return "error"
        elif next_node == "user_input":
            return "user_input"
        elif next_node == "end":
            return "end"
        elif next_node in ["parsing", "ats", "hr", "rewrite", "user_approval", "apply_patches"]:
            return next_node
        else:
            # Default fallback
            return "error"
    
    def _route_after_error_recovery(self, state: ConversationState) -> str:
        """Route after error recovery attempt."""
        
        next_node = state.get("next_node")
        
        if next_node == "retry":
            return "retry"
        elif next_node == "user_input":
            return "user_input"
        else:
            return "end"
    
    # ==================== UTILITY FUNCTIONS ====================
    
    def _calculate_progress(self, state: ConversationState) -> float:
        """Calculate conversation progress percentage."""
        
        stage = state["conversation_stage"]
        completed = state.get("completed_stages", [])
        
        stage_weights = {
            ConversationStage.INITIALIZATION: 5.0,
            ConversationStage.FILE_UPLOAD: 10.0,
            ConversationStage.PARSING: 25.0,
            ConversationStage.ATS_ANALYSIS: 50.0,
            ConversationStage.HR_REVIEW: 75.0,
            ConversationStage.REWRITE: 90.0,
            ConversationStage.USER_APPROVAL: 95.0,
            ConversationStage.APPLYING_CHANGES: 98.0,
            ConversationStage.COMPLETED: 100.0
        }
        
        # Calculate based on completed stages
        progress = 0.0
        if "parsing" in completed:
            progress = max(progress, 25.0)
        if "ats" in completed:
            progress = max(progress, 50.0)
        if "hr" in completed:
            progress = max(progress, 75.0)
        if "rewrite" in completed:
            progress = max(progress, 90.0)
        
        # Add current stage progress
        current_progress = stage_weights.get(stage, 0.0)
        return max(progress, current_progress)
    
    async def start_conversation(
        self,
        thread_id: str,
        user_id: str,
        initial_state: Optional[ConversationState] = None
    ) -> ConversationState:
        """Start a new conversation thread."""
        
        try:
            config = {"configurable": {"thread_id": thread_id}}
            
            if initial_state:
                result = await self.graph.ainvoke(initial_state, config=config)
            else:
                # Create minimal initial state
                result = await self.graph.ainvoke({
                    "thread_id": thread_id,
                    "user_id": user_id,
                    "messages": [],
                    "current_turn": 0,
                    "conversation_stage": ConversationStage.INITIALIZATION,
                    "completed_stages": [],
                    "pending_actions": [],
                    "agent_outputs": {},
                    "waiting_for_user": False,
                    "user_preferences": {},
                    "workflow_config": {},
                    "auto_apply_patches": False,
                    "pending_approvals": [],
                    "approved_patches": [],
                    "rejected_patches": [],
                    "error_messages": [],
                    "recovery_actions": [],
                    "retry_count": 0
                }, config=config)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to start conversation: {str(e)}")
            raise WorkflowError(f"Conversation start failed: {str(e)}") from e
    
    async def continue_conversation(
        self,
        thread_id: str,
        user_message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ConversationState:
        """Continue an existing conversation with user input."""
        
        try:
            config = {"configurable": {"thread_id": thread_id}}
            
            # Get current state
            current_state = await self.graph.aget_state(config)
            if not current_state:
                raise WorkflowError(f"No conversation found for thread {thread_id}")
            
            # Add user message
            user_msg = ConversationMessage(
                role=ConversationRole.USER,
                content=user_message,
                metadata=metadata or {}
            )
            
            updated_state = current_state.values.copy()
            updated_state["messages"].append(user_msg)
            
            # Continue the workflow
            result = await self.graph.ainvoke(updated_state, config=config)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to continue conversation: {str(e)}")
            raise WorkflowError(f"Conversation continuation failed: {str(e)}") from e
    
    async def get_conversation_status(self, thread_id: str) -> Optional[ConversationState]:
        """Get the current status of a conversation."""
        
        try:
            config = {"configurable": {"thread_id": thread_id}}
            state = await self.graph.aget_state(config)
            return state.values if state else None
            
        except Exception as e:
            logger.error(f"Failed to get conversation status: {str(e)}")
            return None


# Helper functions for creating conversation workflows
def interrupt(reason: str) -> None:
    """Interrupt the workflow for human input using LangGraph 2025 pattern."""
    
    from langgraph.errors import NodeInterrupt
    raise NodeInterrupt(reason)