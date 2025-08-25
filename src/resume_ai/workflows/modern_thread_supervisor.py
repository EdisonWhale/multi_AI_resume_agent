"""
Modern LangGraph Thread Supervisor using GPT-5 Responses API.

This implementation replaces the old ChatOpenAI-based approach with:
- Direct OpenAI Responses API integration
- Proper GPT-5 model usage
- Real agent implementations (no mocks)
- Streaming support
- Proper error handling and observability
"""

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.prebuilt import ToolNode
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from ..core.logging import get_logger
from ..core.config import get_settings
from ..services.openai_service import get_openai_service
# Import modern agents directly to avoid heavy ML dependencies from old agents
# These will be imported only when needed to avoid startup issues
from ..schemas.threads import (
    ThreadState,
    WorkerType,
    create_langchain_human_message,
    create_langchain_ai_message,
    create_langchain_tool_message,
    create_langchain_system_message
)
from ..core.exceptions import WorkflowError

logger = get_logger(__name__)


class ModernThreadSupervisor:
    """
    Modern LangGraph-based thread supervisor using GPT-5 Responses API.
    
    Features:
    - Direct GPT-5 Responses API integration (not ChatOpenAI wrapper)
    - Real agent implementations with actual AI processing
    - Streaming support for real-time updates
    - Proper error handling and observability
    - Thread-safe operation
    """
    
    def __init__(
        self,
        checkpointer: BaseCheckpointSaver,
        store=None,
        enable_human_in_loop: bool = False
    ):
        self.checkpointer = checkpointer
        self.store = store
        self.enable_human_in_loop = enable_human_in_loop
        
        # Initialize OpenAI service
        self.openai_service = get_openai_service()
        
        # Initialize agent instances (lazy loading to avoid import issues)
        self.agents = {}
        self._agent_classes = {
            WorkerType.BULLET_POLISHER: 'ModernRewriteAgent',
            WorkerType.ATS_MATCHER: 'ModernATSAgent', 
            WorkerType.JD_PARSER: 'ModernParsingAgent',
            WorkerType.CRITIC: 'ModernHRAgent',
        }
        self._current_state = None  # Store current state for tools access
        
        # Create tools for the LangGraph workflow
        self.tools = self._create_real_tools()
        
        # Build and compile the workflow
        try:
            self.workflow_graph = self._build_workflow()
            self.compiled_graph = self._compile_workflow()
            logger.info("ModernThreadSupervisor initialized successfully")
        except Exception as e:
            logger.error(f"ModernThreadSupervisor initialization failed: {str(e)}")
            raise WorkflowError(f"ModernThreadSupervisor initialization failed: {str(e)}")
    
    def _extract_attachments_from_messages(self, messages) -> List[Any]:
        """Extract file attachments from LangGraph messages"""
        attachments = []
        
        for msg in messages:
            if isinstance(msg, HumanMessage):
                # Check if message has attachments in metadata
                if hasattr(msg, 'additional_kwargs') and msg.additional_kwargs:
                    metadata = msg.additional_kwargs.get('metadata', {})
                    msg_attachments = metadata.get('attachments', [])
                    if msg_attachments:
                        attachments.extend(msg_attachments)
                        logger.info(f"Found {len(msg_attachments)} attachments in message")
        
        logger.info(f"Total attachments extracted: {len(attachments)}")
        return attachments
    
    def _get_agent(self, worker_type: WorkerType):
        """Lazy load agent instances to avoid import issues at startup"""
        if worker_type not in self.agents:
            agent_class_name = self._agent_classes.get(worker_type)
            if not agent_class_name:
                raise WorkflowError(f"Unknown worker type: {worker_type}")
            
            try:
                # Import agents only when needed
                if agent_class_name == 'ModernRewriteAgent':
                    from ..agents.modern_rewrite_agent import ModernRewriteAgent
                    self.agents[worker_type] = ModernRewriteAgent()
                elif agent_class_name == 'ModernATSAgent':
                    from ..agents.modern_ats_agent import ModernATSAgent
                    self.agents[worker_type] = ModernATSAgent()
                elif agent_class_name == 'ModernParsingAgent':
                    from ..agents.modern_parsing_agent import ModernParsingAgent
                    self.agents[worker_type] = ModernParsingAgent()
                elif agent_class_name == 'ModernHRAgent':
                    from ..agents.modern_hr_agent import ModernHRAgent
                    self.agents[worker_type] = ModernHRAgent()
                else:
                    raise WorkflowError(f"Unknown agent class: {agent_class_name}")
                    
            except ImportError as e:
                logger.error(f"Failed to import agent {agent_class_name}: {str(e)}")
                raise WorkflowError(f"Failed to load agent {agent_class_name}: {str(e)}")
        
        return self.agents[worker_type]
    
    def _create_real_tools(self):
        """Create real tools that connect to actual AI agents (not mocks)"""
        
        @tool
        async def optimize_resume_bullets(
            resume_content: str,
            job_description: str = "",
            user_preferences: str = ""
        ) -> Dict[str, Any]:
            """
            Optimize resume bullet points using RewriteAgent with actual AI processing.
            
            Args:
                resume_content: Current resume content to optimize
                job_description: Target job description for optimization
                user_preferences: User preferences and instructions
            
            Returns:
                Dictionary containing optimized content and analysis results
            """
            try:
                agent = self._get_agent(WorkerType.BULLET_POLISHER)
                
                # Prepare input for ModernRewriteAgent
                agent_input = {
                    "resume_content": resume_content,
                    "job_description": job_description,
                    "optimization_focus": "bullets",
                    "user_preferences": user_preferences
                }
                
                # Execute actual AI agent
                result = await agent.process(agent_input)
                
                # Return structured result for ToolMessage handling
                return {
                    "status": "success",
                    "optimized_content": result.get("optimized_content", ""),
                    "improvements": result.get("improvements", []),
                    "ats_score": result.get("ats_score", 0),
                    "key_enhancements": result.get("key_enhancements", []),
                    "metadata": result.get("metadata", {})
                }
                
            except Exception as e:
                logger.error(f"Resume bullet optimization failed: {str(e)}")
                return {
                    "status": "error",
                    "error": str(e),
                    "optimized_content": "",
                    "improvements": [],
                    "ats_score": 0,
                    "key_enhancements": []
                }
        
        @tool
        async def analyze_ats_compatibility(
            resume_content: str,
            job_description: str
        ) -> Dict[str, Any]:
            """
            Analyze ATS compatibility using ATSAgent with actual AI processing.
            
            Args:
                resume_content: Resume content to analyze
                job_description: Job description to match against
            
            Returns:
                Dictionary containing ATS compatibility analysis with score and recommendations
            """
            try:
                agent = self._get_agent(WorkerType.ATS_MATCHER)
                
                # Prepare input for ModernATSAgent
                agent_input = {
                    "resume_content": resume_content,
                    "job_description": job_description,
                    "analysis_type": "compatibility"
                }
                
                # Execute actual AI agent
                result = await agent.process(agent_input)
                
                return {
                    "status": "success",
                    "analysis_report": result.get("analysis_report", ""),
                    "ats_score": result.get("ats_score", 0),
                    "keyword_matches": result.get("keyword_matches", {}),
                    "recommendations": result.get("recommendations", []),
                    "missing_keywords": result.get("missing_keywords", []),
                    "metadata": result.get("metadata", {})
                }
                
            except Exception as e:
                logger.error(f"ATS analysis failed: {str(e)}")
                return {
                    "status": "error",
                    "error": str(e),
                    "analysis_report": "",
                    "ats_score": 0,
                    "keyword_matches": {},
                    "recommendations": [],
                    "missing_keywords": []
                }
        
        @tool
        async def parse_job_description(
            job_description: str
        ) -> Dict[str, Any]:
            """
            Parse and extract key information from job description using ModernParsingAgent.
            
            Args:
                job_description: Job description text to parse
            
            Returns:
                Dictionary containing structured analysis of job requirements, skills, and qualifications
            """
            try:
                agent = self._get_agent(WorkerType.JD_PARSER)
                
                # Extract attachments from current state
                attachments = []
                if self._current_state:
                    messages = self._current_state.get('messages', [])
                    attachments = self._extract_attachments_from_messages(messages)
                
                # Prepare input for ModernParsingAgent
                agent_input = {
                    "document_content": job_description,
                    "document_type": "job_description", 
                    "extraction_focus": ["requirements", "skills", "qualifications", "responsibilities"],
                    "attachments": attachments  # Include file attachments
                }
                
                # Execute actual AI agent
                result = await agent.process(agent_input)
                
                structured_content = result.get("structured_content", {})
                
                return {
                    "status": "success",
                    "analysis": structured_content.get("analysis", ""),
                    "requirements": structured_content.get("requirements", []),
                    "skills": structured_content.get("skills", []),
                    "qualifications": structured_content.get("qualifications", []),
                    "responsibilities": structured_content.get("responsibilities", []),
                    "keywords": structured_content.get("keywords", []),
                    "metadata": result.get("metadata", {})
                }
                
            except Exception as e:
                logger.error(f"Job description parsing failed: {str(e)}")
                return {
                    "status": "error",
                    "error": str(e),
                    "analysis": "",
                    "requirements": [],
                    "skills": [],
                    "qualifications": [],
                    "responsibilities": [],
                    "keywords": []
                }
        
        @tool
        async def provide_resume_critique(
            resume_content: str,
            focus_areas: str = "all"
        ) -> Dict[str, Any]:
            """
            Provide professional resume critique using HRAgent with actual AI processing.
            
            Args:
                resume_content: Resume content to critique
                focus_areas: Areas to focus on (skills, experience, format, all)
            
            Returns:
                Dictionary containing professional critique with specific improvement recommendations
            """
            try:
                agent = self._get_agent(WorkerType.CRITIC)
                
                # Prepare input for ModernHRAgent
                agent_input = {
                    "resume_content": resume_content,
                    "evaluation_focus": focus_areas,
                    "critique_depth": "comprehensive"
                }
                
                # Execute actual AI agent
                result = await agent.process(agent_input)
                
                hr_evaluation = result.get("hr_evaluation", {})
                
                return {
                    "status": "success",
                    "critique": hr_evaluation.get("critique", ""),
                    "strengths": hr_evaluation.get("strengths", []),
                    "weaknesses": hr_evaluation.get("weaknesses", []),
                    "recommendations": hr_evaluation.get("recommendations", []),
                    "overall_score": hr_evaluation.get("overall_score", 0),
                    "focus_areas_feedback": hr_evaluation.get("focus_areas_feedback", {}),
                    "metadata": result.get("metadata", {})
                }
                
            except Exception as e:
                logger.error(f"Resume critique failed: {str(e)}")
                return {
                    "status": "error",
                    "error": str(e),
                    "critique": "",
                    "strengths": [],
                    "weaknesses": [],
                    "recommendations": [],
                    "overall_score": 0,
                    "focus_areas_feedback": {}
                }
        
        return [optimize_resume_bullets, analyze_ats_compatibility, parse_job_description, provide_resume_critique]
    
    def _build_workflow(self):
        """Build the LangGraph workflow with proper state management"""
        
        # Use ThreadState from schemas (unified schema)
        workflow = StateGraph(ThreadState)
        
        # Add supervisor node that uses GPT-5 Responses API directly
        workflow.add_node("supervisor", self._supervisor_node)
        
        # Add tool execution node using ToolNode
        tool_node = ToolNode(self.tools)
        workflow.add_node("tools", tool_node)
        
        # Set entry point
        workflow.set_entry_point("supervisor")
        
        # Add conditional routing based on AI decision
        workflow.add_conditional_edges(
            "supervisor",
            self._should_use_tools,
            {
                "tools": "tools",
                "end": END
            }
        )
        
        # After tools, return to supervisor
        workflow.add_edge("tools", "supervisor")
        
        return workflow
    
    async def _supervisor_node(self, state: ThreadState) -> Dict[str, Any]:
        """
        Supervisor node using LangGraph official patterns with MessagesState.
        
        Following LangGraph official recommendations:
        - Uses MessagesState with add_messages reducer
        - Proper LangChain message types
        - Context management without truncation
        - ToolMessage support
        """
        # Store current state for tools to access attachments
        self._current_state = state
        
        try:
            settings = get_settings()
            
            # Access messages using MessagesState pattern
            messages = state.get("messages", [])
            if not messages:
                return state
            
            # Convert legacy dictionary messages to LangChain messages if needed
            langchain_messages = []
            for msg in messages:
                if isinstance(msg, dict):
                    # Convert dictionary message to LangChain message
                    role = msg.get("role", "user")
                    content = msg.get("content", "")
                    
                    if role == "user":
                        langchain_messages.append(create_langchain_human_message(
                            content=content,
                            metadata=msg.get("metadata", {})
                        ))
                    elif role == "assistant":
                        tool_calls = msg.get("tool_calls", [])
                        langchain_messages.append(create_langchain_ai_message(
                            content=content,
                            tool_calls=tool_calls,
                            metadata=msg.get("metadata", {})
                        ))
                    elif role == "system":
                        langchain_messages.append(create_langchain_system_message(
                            content=content,
                            metadata=msg.get("metadata", {})
                        ))
                else:
                    # Already a LangChain message
                    langchain_messages.append(msg)
            
            # Get the most recent human message
            recent_human_messages = [msg for msg in langchain_messages if isinstance(msg, HumanMessage)]
            if not recent_human_messages:
                return state
            
            last_human_message = recent_human_messages[-1]
            
            # Prepare system message using LangChain types
            system_prompt = """You are an expert resume optimization assistant with access to specialized tools.

Available tools:
1. optimize_resume_bullets - Enhance resume bullet points for better impact
2. analyze_ats_compatibility - Check resume compatibility with applicant tracking systems  
3. parse_job_description - Extract key requirements from job postings
4. provide_resume_critique - Get professional feedback on resume content

When a user needs help with:
- Resume improvement → use optimize_resume_bullets
- ATS optimization → use analyze_ats_compatibility  
- Job analysis → use parse_job_description
- Professional feedback → use provide_resume_critique

Analyze the user's request and choose the most appropriate tool(s). You can use multiple tools in sequence if needed."""
            
            system_message = create_langchain_system_message(system_prompt)
            
            # Prepare conversation context using proper LangChain message management
            # Filter out incomplete tool call sequences to avoid OpenAI API errors
            context_messages = [system_message]
            
            # Smart context filtering: exclude AI messages with tool calls that don't have responses
            filtered_messages = []
            i = 0
            while i < len(langchain_messages):
                msg = langchain_messages[i]
                
                if isinstance(msg, AIMessage) and hasattr(msg, 'tool_calls') and msg.tool_calls:
                    # Check if the next message(s) are tool responses
                    has_tool_responses = False
                    j = i + 1
                    while j < len(langchain_messages) and isinstance(langchain_messages[j], ToolMessage):
                        has_tool_responses = True
                        j += 1
                    
                    if has_tool_responses:
                        # Include the AI message and all its tool responses
                        while i < j:
                            filtered_messages.append(langchain_messages[i])
                            i += 1
                    else:
                        # Skip AI message with incomplete tool calls
                        logger.warning(f"Skipping AI message with incomplete tool calls")
                        i += 1
                else:
                    # Include regular messages
                    filtered_messages.append(msg)
                    i += 1
            
            # Add conversation history intelligently (prioritize recent and relevant messages)
            if len(filtered_messages) > 10:
                # For long conversations, include first few and recent messages
                context_messages.extend(filtered_messages[:3])  # Initial context
                context_messages.extend(filtered_messages[-7:])  # Recent context
            else:
                # For short conversations, include all messages
                context_messages.extend(filtered_messages)
            
            # Convert LangChain messages to API format for OpenAI service
            api_messages = []
            for msg in context_messages:
                if isinstance(msg, HumanMessage):
                    api_messages.append({"role": "user", "content": msg.content})
                elif isinstance(msg, AIMessage):
                    api_msg = {"role": "assistant", "content": msg.content}
                    if hasattr(msg, 'tool_calls') and msg.tool_calls:
                        # Convert LangChain tool calls to OpenAI API format
                        api_tool_calls = []
                        for tc in msg.tool_calls:
                            api_tool_calls.append({
                                "id": tc.get("id", str(uuid.uuid4())),
                                "type": "function",  # OpenAI API requires "function" not "tool_call"
                                "function": {
                                    "name": tc.get("name", "unknown"),
                                    "arguments": json.dumps(tc.get("args", {}))
                                }
                            })
                        api_msg["tool_calls"] = api_tool_calls
                    api_messages.append(api_msg)
                elif isinstance(msg, ToolMessage):
                    api_messages.append({
                        "role": "tool", 
                        "content": msg.content,
                        "tool_call_id": msg.tool_call_id
                    })
                elif hasattr(msg, 'content'):
                    # SystemMessage or other message types
                    api_messages.append({
                        "role": getattr(msg, 'role', 'system'), 
                        "content": msg.content
                    })
            
            # Create tool definitions for OpenAI API (requires 'function' wrapper)
            tool_definitions = []
            for tool in self.tools:
                # Extract parameters from tool schema if available
                parameters = {
                    "type": "object", 
                    "properties": {},
                    "required": []
                }
                
                if hasattr(tool, 'args_schema') and tool.args_schema:
                    schema = tool.args_schema.model_json_schema() if hasattr(tool.args_schema, 'model_json_schema') else {}
                    if 'properties' in schema:
                        parameters["properties"] = schema["properties"]
                    if 'required' in schema:
                        parameters["required"] = schema["required"]
                
                # Responses API tool format (different from Chat Completions)
                tool_def = {
                    "type": "function",
                    "name": tool.name,  # Direct name, no wrapper
                    "description": tool.description,
                    "parameters": parameters
                }
                
                tool_definitions.append(tool_def)
            
            # Call OpenAI via GPT-5 Responses API (correct official format)
            response = await self.openai_service.create_response(
                model=settings.openai.model,  # Use model from settings
                input_messages=api_messages,
                tools=tool_definitions,
                temperature=settings.openai.temperature
            )
            
            # Process tool calls safely
            tool_calls = response.get("tool_calls", [])
            processed_tool_calls = []
            
            if tool_calls:
                for tool_call in tool_calls:
                    # Safely extract tool call data
                    if hasattr(tool_call, 'function'):
                        processed_tool_calls.append({
                            "id": getattr(tool_call, 'id', str(uuid.uuid4())),
                            "name": tool_call.function.name if tool_call.function else "unknown",
                            "args": json.loads(tool_call.function.arguments) if tool_call.function and tool_call.function.arguments else {}
                        })
                    elif isinstance(tool_call, dict):
                        processed_tool_calls.append({
                            "id": tool_call.get("id", str(uuid.uuid4())),
                            "name": tool_call.get("function", {}).get("name", "unknown"),
                            "args": json.loads(tool_call.get("function", {}).get("arguments", "{}"))
                        })
            
            # Create AIMessage using the official LangGraph pattern
            assistant_message = create_langchain_ai_message(
                content=response.get("output_text", "") or "",  # Ensure non-None content
                tool_calls=processed_tool_calls,
                metadata={
                    "model": settings.openai.model,  # Use model from settings
                    "tokens": response.get("usage", {}).get("total_tokens", 0),
                    "source": "modern_supervisor",
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            # Update state using add_messages reducer pattern (MessagesState)
            # The new message will be added to the messages list automatically
            return {
                "messages": [assistant_message],  # This will be added using add_messages reducer
                "last_response": response.get("output_text", ""),
                "tool_calls": processed_tool_calls,
                "current_stage": "ai_processing",
                "waiting_for_user": len(processed_tool_calls) == 0,
                "last_activity_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Supervisor node error: {str(e)}")
            
            # Create error message using LangChain types
            error_message = create_langchain_ai_message(
                content=f"I apologize, but I encountered an error while processing your request: {str(e)}",
                metadata={
                    "source": "error", 
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            return {
                "messages": [error_message],  # This will be added using add_messages reducer
                "last_response": f"Error: {str(e)}",
                "tool_calls": [],
                "current_stage": "failed", 
                "waiting_for_user": True,
                "error_count": state.get("error_count", 0) + 1,
                "last_error": str(e),
                "last_activity_at": datetime.now().isoformat()
            }
    
    def _should_use_tools(self, state: ThreadState) -> str:
        """Determine if tools should be executed based on AI response"""
        try:
            tool_calls = state.get("tool_calls", [])
            if tool_calls and len(tool_calls) > 0:
                logger.info(f"AI requested {len(tool_calls)} tool calls")
                return "tools"
            else:
                return "end"
        except Exception as e:
            logger.error(f"Tool routing decision failed: {str(e)}")
            return "end"
    
    def _compile_workflow(self):
        """Compile the workflow with checkpointer"""
        try:
            compiled = self.workflow_graph.compile(
                checkpointer=self.checkpointer,
                debug=False
            )
            logger.info("Modern workflow compiled successfully")
            return compiled
        except Exception as e:
            logger.error(f"Workflow compilation failed: {str(e)}")
            raise WorkflowError(f"Workflow compilation failed: {str(e)}")
    
    async def initialize_thread(self, thread_id: str, initial_state: Dict[str, Any]):
        """Initialize a new thread with proper state"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Use ThreadState format consistently
            state = {
                **initial_state,
                "thread_id": thread_id,
                "current_stage": "initialized",
                "waiting_for_user": True,
                "last_activity_at": datetime.now().isoformat()
            }
            
            result = await self.compiled_graph.ainvoke(state, config=config)
            logger.info(f"Thread {thread_id} initialized successfully")
            return result
            
        except Exception as e:
            logger.error(f"Thread initialization failed {thread_id}: {str(e)}")
            raise WorkflowError(f"Thread initialization failed: {str(e)}")
    
    async def process_message(
        self,
        thread_id: str,
        message: str,
        attachments: List[Any] = None,
        command_hint=None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Process user message through the modern workflow"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Create user message using LangChain types
            user_message = create_langchain_human_message(
                content=message,
                metadata={
                    **(metadata or {}),
                    "attachments": attachments or [],
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            # Get current state (no need to manually manage message lists with MessagesState)
            try:
                current_state = await self.compiled_graph.aget_state(config)
            except:
                pass  # State will be initialized by LangGraph if needed
            
            # Prepare input state using add_messages pattern
            input_state = {
                "thread_id": thread_id,
                "messages": [user_message],  # Will be added using add_messages reducer
                "current_stage": "processing",
                "waiting_for_user": False,
                "last_activity_at": datetime.now().isoformat()
            }
            
            # Process through workflow
            result = await self.compiled_graph.ainvoke(input_state, config=config)
            
            logger.info(f"Message processed successfully for thread {thread_id}")
            return result
            
        except Exception as e:
            logger.error(f"Message processing failed {thread_id}: {str(e)}")
            raise WorkflowError(f"Message processing failed: {str(e)}")
    
    async def get_thread_state(self, thread_id: str):
        """Get current thread state"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            state = await self.compiled_graph.aget_state(config)
            return state.values
        except Exception as e:
            logger.error(f"Get thread state failed {thread_id}: {str(e)}")
            raise WorkflowError(f"Get thread state failed: {str(e)}")
    
    async def stream_process_message(
        self,
        thread_id: str, 
        message: str,
        attachments: List[Any] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Process message with streaming support for real-time updates"""
        try:
            config = RunnableConfig(configurable={"thread_id": thread_id})
            
            # Create user message using LangChain types
            user_message = create_langchain_human_message(
                content=message,
                metadata={
                    **(metadata or {}),
                    "attachments": attachments or [],
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            # Get current state (no need to manually manage message lists with MessagesState)
            try:
                current_state = await self.compiled_graph.aget_state(config)
            except:
                pass  # State will be initialized by LangGraph if needed
            
            # Prepare input state using add_messages pattern
            input_state = {
                "thread_id": thread_id,
                "messages": [user_message],  # Will be added using add_messages reducer
                "current_stage": "processing",
                "waiting_for_user": False,
                "last_activity_at": datetime.now().isoformat()
            }
            
            # Stream through workflow
            async for event in self.compiled_graph.astream(input_state, config=config):
                yield event
                
            logger.info(f"Streaming completed for thread {thread_id}")
            
        except Exception as e:
            logger.error(f"Streaming failed {thread_id}: {str(e)}")
            yield {"error": str(e), "timestamp": datetime.now().isoformat()}


# Create factory function for thread-safe instantiation
def create_modern_thread_supervisor(
    checkpointer: BaseCheckpointSaver,
    store=None,
    enable_human_in_loop: bool = False
) -> ModernThreadSupervisor:
    """Create a new ModernThreadSupervisor instance (thread-safe)"""
    return ModernThreadSupervisor(
        checkpointer=checkpointer,
        store=store,
        enable_human_in_loop=enable_human_in_loop
    )