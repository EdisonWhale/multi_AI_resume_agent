"""
LangGraph-compatible LLM interface using GPT-5 Responses API.

This module provides a LangGraph-compatible LLM implementation that uses
the modern Responses API exclusively, supporting the invoke() and bind_tools()
patterns required by LangGraph agents.
"""

import asyncio
from typing import Any, Dict, List, Optional, Union
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langchain_core.runnables import RunnableConfig
from langchain_core.callbacks import CallbackManagerForLLMRun

from ..core.logging import get_logger
from ..core.config import get_settings
from ..core.exceptions import ExternalServiceError
from .openai_service import get_openai_service

logger = get_logger(__name__)


class LangGraphResponsesLLM(BaseLanguageModel):
    """
    LangGraph-compatible LLM using OpenAI Responses API.
    
    Implements the LangGraph interface patterns:
    - invoke() for single responses
    - bind_tools() for tool binding
    - stream() for streaming responses
    
    Uses ONLY the modern Responses API - no completions API fallbacks.
    """
    
    def __init__(
        self,
        model: str = "gpt-5",
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.settings = get_settings()
        self.model = model or self.settings.openai.model
        self.temperature = temperature
        self.max_tokens = max_tokens or self.settings.openai.max_tokens
        
        # Get the modern service
        self.openai_service = get_openai_service()
        self._bound_tools: List[Dict[str, Any]] = []
        
        logger.info(f"Initialized LangGraph Responses LLM with model {self.model}")
    
    @property
    def _llm_type(self) -> str:
        """Return type of language model."""
        return "langgraph_responses_llm"
    
    def invoke(
        self,
        input: Union[str, List[BaseMessage]],
        config: Optional[RunnableConfig] = None,
        **kwargs
    ) -> AIMessage:
        """
        Invoke the LLM with input using Responses API.
        
        Args:
            input: String prompt or list of messages
            config: Runnable configuration
            **kwargs: Additional parameters
            
        Returns:
            AIMessage with response content and tool calls if any
        """
        try:
            # Convert input to messages format
            messages = self._prepare_messages(input)
            
            # Run async method in sync context
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(self.ainvoke(input, config, **kwargs))
                return result
            finally:
                loop.close()
                
        except Exception as e:
            logger.error(f"LangGraph LLM invoke failed: {str(e)}")
            raise ExternalServiceError(f"LLM invoke failed: {str(e)}")
    
    async def ainvoke(
        self,
        input: Union[str, List[BaseMessage]],
        config: Optional[RunnableConfig] = None,
        **kwargs
    ) -> AIMessage:
        """
        Async invoke the LLM with input using Responses API.
        
        Args:
            input: String prompt or list of messages
            config: Runnable configuration
            **kwargs: Additional parameters
            
        Returns:
            AIMessage with response content and tool calls if any
        """
        try:
            # Convert input to messages format
            messages = self._prepare_messages(input)
            
            # Prepare request parameters
            request_params = {
                "model": self.model,
                "input_messages": messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                **kwargs
            }
            
            # Add tools if bound
            if self._bound_tools:
                request_params["tools"] = self._bound_tools
            
            # Call Responses API
            response = await self.openai_service.create_response(**request_params)
            
            # Convert to AIMessage
            return self._convert_to_ai_message(response)
            
        except Exception as e:
            logger.error(f"LangGraph LLM async invoke failed: {str(e)}")
            raise ExternalServiceError(f"LLM async invoke failed: {str(e)}")
    
    def bind_tools(self, tools: List[Union[Dict, BaseTool]], **kwargs) -> "LangGraphResponsesLLM":
        """
        Bind tools to the LLM for function calling.
        
        Args:
            tools: List of tools or tool definitions
            **kwargs: Additional binding parameters
            
        Returns:
            New instance with tools bound
        """
        # Convert tools to OpenAI format
        openai_tools = []
        for tool in tools:
            if isinstance(tool, BaseTool):
                # Convert LangChain tool to OpenAI format
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.args_schema.model_json_schema() if tool.args_schema else {}
                    }
                })
            elif isinstance(tool, dict):
                # Already in OpenAI format
                openai_tools.append(tool)
        
        # Create new instance with bound tools
        new_llm = LangGraphResponsesLLM(
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        new_llm._bound_tools = openai_tools
        
        logger.debug(f"Bound {len(openai_tools)} tools to LangGraph LLM")
        return new_llm
    
    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any
    ) -> str:
        """
        Legacy _call method for compatibility.
        """
        result = self.invoke(prompt, **kwargs)
        return result.content
    
    async def _acall(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any
    ) -> str:
        """
        Legacy async _call method for compatibility.
        """
        result = await self.ainvoke(prompt, **kwargs)
        return result.content
    
    def _prepare_messages(self, input: Union[str, List[BaseMessage]]) -> List[Dict[str, str]]:
        """Convert input to OpenAI messages format."""
        if isinstance(input, str):
            return [{"role": "user", "content": input}]
        
        messages = []
        for msg in input:
            if isinstance(msg, HumanMessage):
                messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                messages.append({"role": "assistant", "content": msg.content})
            elif isinstance(msg, SystemMessage):
                messages.append({"role": "system", "content": msg.content})
            elif isinstance(msg, ToolMessage):
                messages.append({
                    "role": "tool", 
                    "content": msg.content,
                    "tool_call_id": getattr(msg, "tool_call_id", "")
                })
        
        return messages
    
    def _convert_to_ai_message(self, response: Dict[str, Any]) -> AIMessage:
        """Convert Responses API response to AIMessage."""
        content = response.get("output_text", "")
        tool_calls = response.get("tool_calls", [])
        
        # Convert tool calls to LangChain format
        if tool_calls:
            # AIMessage with tool calls
            return AIMessage(
                content=content,
                tool_calls=[
                    {
                        "name": tc["function"]["name"],
                        "args": tc["function"]["arguments"] if isinstance(tc["function"]["arguments"], dict) 
                               else eval(tc["function"]["arguments"]),
                        "id": tc["id"]
                    }
                    for tc in tool_calls
                ]
            )
        else:
            # Regular AIMessage
            return AIMessage(content=content)


def create_langraph_llm(
    model: str = "gpt-5",
    temperature: float = 0.1,
    max_tokens: Optional[int] = None
) -> LangGraphResponsesLLM:
    """
    Create a LangGraph-compatible LLM instance.
    
    Args:
        model: Model name (gpt-5, o3)
        temperature: Sampling temperature
        max_tokens: Maximum tokens
        
    Returns:
        LangGraph-compatible LLM instance
    """
    return LangGraphResponsesLLM(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens
    )