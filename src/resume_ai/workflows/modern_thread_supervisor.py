"""
Modern LangGraph Thread Supervisor using GPT-5 Responses API.

This implementation replaces the old ChatOpenAI-based approach with:
- Direct OpenAI Responses API integration
- Proper GPT-5 model usage
- Real agent implementations (no mocks)
- Streaming support
- Proper error handling and observability
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.prebuilt import ToolNode
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from ..core.logging import get_logger
from ..services.openai_service import get_openai_service
# Import modern agents directly to avoid heavy ML dependencies from old agents
# These will be imported only when needed to avoid startup issues
from ..schemas.threads import (
    ThreadState,
    WorkerType,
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
        ) -> str:
            """
            Optimize resume bullet points using RewriteAgent with actual AI processing.
            
            Args:
                resume_content: Current resume content to optimize
                job_description: Target job description for optimization
                user_preferences: User preferences and instructions
            
            Returns:
                Optimized resume content with enhanced bullet points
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
                
                return result.get("optimized_content", "Optimization failed")
                
            except Exception as e:
                logger.error(f"Resume bullet optimization failed: {str(e)}")
                return f"Error optimizing bullets: {str(e)}"
        
        @tool
        async def analyze_ats_compatibility(
            resume_content: str,
            job_description: str
        ) -> str:
            """
            Analyze ATS compatibility using ATSAgent with actual AI processing.
            
            Args:
                resume_content: Resume content to analyze
                job_description: Job description to match against
            
            Returns:
                ATS compatibility analysis with score and recommendations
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
                
                return result.get("analysis_report", "ATS analysis failed")
                
            except Exception as e:
                logger.error(f"ATS analysis failed: {str(e)}")
                return f"Error analyzing ATS compatibility: {str(e)}"
        
        @tool
        async def parse_job_description(
            job_description: str
        ) -> str:
            """
            Parse and extract key information from job description using ModernParsingAgent.
            
            Args:
                job_description: Job description text to parse
            
            Returns:
                Structured analysis of job requirements, skills, and qualifications
            """
            try:
                agent = self._get_agent(WorkerType.JD_PARSER)
                
                # Prepare input for ModernParsingAgent
                agent_input = {
                    "document_content": job_description,
                    "document_type": "job_description",
                    "extraction_focus": ["requirements", "skills", "qualifications", "responsibilities"]
                }
                
                # Execute actual AI agent
                result = await agent.process(agent_input)
                
                return result.get("structured_content", {}).get("analysis", "Job parsing failed")
                
            except Exception as e:
                logger.error(f"Job description parsing failed: {str(e)}")
                return f"Error parsing job description: {str(e)}"
        
        @tool
        async def provide_resume_critique(
            resume_content: str,
            focus_areas: str = "all"
        ) -> str:
            """
            Provide professional resume critique using HRAgent with actual AI processing.
            
            Args:
                resume_content: Resume content to critique
                focus_areas: Areas to focus on (skills, experience, format, all)
            
            Returns:
                Professional critique with specific improvement recommendations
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
                
                return result.get("hr_evaluation", {}).get("critique", "Critique generation failed")
                
            except Exception as e:
                logger.error(f"Resume critique failed: {str(e)}")
                return f"Error generating critique: {str(e)}"
        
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
        Supervisor node using direct GPT-5 Responses API integration.
        
        This replaces the old ChatOpenAI approach with modern Responses API.
        """
        try:
            messages = state.get("messages", [])
            if not messages:
                return state
            
            # Get the most recent user message
            last_message = messages[-1] if messages else None
            if not last_message or last_message.get("role") != "user":
                return state
            
            # Prepare system prompt for resume optimization context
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
            
            # Prepare messages for Responses API
            api_messages = [
                {"role": "system", "content": system_prompt}
            ]
            
            # Add recent conversation history (last 5 messages for context)
            for msg in messages[-5:]:
                api_messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", "")
                })
            
            # Create tool definitions for Responses API
            tool_definitions = []
            for tool in self.tools:
                tool_def = {
                    "type": "function",
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
                
                # Extract parameters from tool schema if available
                if hasattr(tool, 'args_schema') and tool.args_schema:
                    schema = tool.args_schema.model_json_schema() if hasattr(tool.args_schema, 'model_json_schema') else {}
                    if 'properties' in schema:
                        tool_def["parameters"]["properties"] = schema["properties"]
                    if 'required' in schema:
                        tool_def["parameters"]["required"] = schema["required"]
                
                tool_definitions.append(tool_def)
            
            # Call GPT-5 via Responses API
            response = await self.openai_service.create_response(
                model="gpt-5",  # Latest GPT model for enhanced reasoning
                input_messages=api_messages,
                tools=tool_definitions,
                temperature=0.1
            )
            
            # Create assistant response message
            assistant_message = {
                "id": f"msg_{datetime.now(datetime.UTC).isoformat()}",
                "role": "assistant", 
                "content": response.get("output_text", ""),
                "timestamp": datetime.now(datetime.UTC).isoformat(),
                "metadata": {
                    "model": "gpt-5",
                    "tokens": response.get("usage", {}).get("total_tokens", 0),
                    "source": "modern_supervisor"
                }
            }
            
            # Handle tool calls
            tool_calls = response.get("tool_calls", [])
            if tool_calls:
                assistant_message["tool_calls"] = tool_calls
            
            # Update state
            updated_messages = messages + [assistant_message]
            
            return {
                "messages": updated_messages,
                "last_response": response.get("output_text", ""),
                "tool_calls": tool_calls,
                "current_stage": "ai_processing",
                "waiting_for_user": len(tool_calls) == 0,
                "last_activity_at": datetime.now(datetime.UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Supervisor node error: {str(e)}")
            error_message = {
                "id": f"msg_{datetime.now(datetime.UTC).isoformat()}",
                "role": "assistant",
                "content": f"I apologize, but I encountered an error while processing your request: {str(e)}",
                "timestamp": datetime.now(datetime.UTC).isoformat(),
                "metadata": {"source": "error", "error": str(e)}
            }
            
            return {
                "messages": state.get("messages", []) + [error_message],
                "last_response": f"Error: {str(e)}",
                "tool_calls": [],
                "current_stage": "failed", 
                "waiting_for_user": True,
                "error_count": state.get("error_count", 0) + 1,
                "last_error": str(e),
                "last_activity_at": datetime.now(datetime.UTC).isoformat()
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
                "last_activity_at": datetime.now(datetime.UTC).isoformat()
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
            
            # Create user message
            user_message = {
                "id": f"msg_{datetime.now(datetime.UTC).isoformat()}",
                "role": "user",
                "content": message,
                "timestamp": datetime.now(datetime.UTC).isoformat(),
                "metadata": metadata or {},
                "attachments": attachments or []
            }
            
            # Get current state
            try:
                current_state = await self.compiled_graph.aget_state(config)
                existing_messages = current_state.values.get("messages", [])
            except:
                existing_messages = []
            
            # Prepare input state
            input_state = {
                "thread_id": thread_id,
                "messages": existing_messages + [user_message],
                "current_stage": "processing",
                "waiting_for_user": False,
                "last_activity_at": datetime.now(datetime.UTC).isoformat()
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
            
            # Create user message
            user_message = {
                "id": f"msg_{datetime.now(datetime.UTC).isoformat()}",
                "role": "user",
                "content": message,
                "timestamp": datetime.now(datetime.UTC).isoformat(),
                "metadata": metadata or {},
                "attachments": attachments or []
            }
            
            # Get current state
            try:
                current_state = await self.compiled_graph.aget_state(config)
                existing_messages = current_state.values.get("messages", [])
            except:
                existing_messages = []
            
            # Prepare input state
            input_state = {
                "thread_id": thread_id,
                "messages": existing_messages + [user_message],
                "current_stage": "processing",
                "waiting_for_user": False,
                "last_activity_at": datetime.now(datetime.UTC).isoformat()
            }
            
            # Stream through workflow
            async for event in self.compiled_graph.astream(input_state, config=config):
                yield event
                
            logger.info(f"Streaming completed for thread {thread_id}")
            
        except Exception as e:
            logger.error(f"Streaming failed {thread_id}: {str(e)}")
            yield {"error": str(e), "timestamp": datetime.now(datetime.UTC).isoformat()}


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