"""
OpenAI Responses API service for GPT-5 integration.

This service implements the modern Responses API pattern as recommended
by OpenAI for GPT-5, replacing the older ChatOpenAI patterns.
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, AsyncGenerator, Union, Tuple
from contextlib import asynccontextmanager

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessage
from openai.types.chat.chat_completion import Choice

from ..core.logging import get_logger
from ..core.config import get_settings
from ..core.exceptions import ExternalServiceError, ValidationError

logger = get_logger(__name__)


class OpenAIResponsesService:
    """
    Modern OpenAI service using latest GPT models.
    
    Implements modern patterns with:
    - Latest GPT models (GPT-4o, GPT-4o-mini)
    - Streaming support with proper events
    - Structured outputs with JSON schema
    - Tool calling with proper error handling
    - Cost and token tracking
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.settings = get_settings()
        self._client = None
        self._api_key = api_key or self.settings.openai.api_key
        
        if not self._api_key:
            raise ValidationError("OpenAI API key not found in configuration")
    
    @property
    def client(self) -> AsyncOpenAI:
        """Lazy initialization of OpenAI client"""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self._api_key,
                timeout=self.settings.openai.timeout,
                max_retries=self.settings.openai.max_retries
            )
        return self._client
    
    async def create_response(
        self,
        model: str = "gpt-5",
        input_messages: List[Dict[str, Any]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a single response using OpenAI Responses API (modern pattern).
        
        Args:
            model: GPT model to use (gpt-5, o3)
            input_messages: List of messages in OpenAI format
            tools: Optional tool definitions for function calling
            response_format: Optional structured output format
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            metadata: Additional metadata for tracking
            conversation_id: Optional conversation ID for state management
            
        Returns:
            Processed response with text, usage, and tool calls
        """
        try:
            request_params = {
                "model": model,
                "messages": input_messages or [],
                "temperature": temperature
            }
            
            # Add optional parameters
            if tools:
                request_params["tools"] = tools
                request_params["tool_choice"] = "auto"
            if response_format:
                request_params["response_format"] = response_format
            if max_tokens:
                request_params["max_tokens"] = max_tokens
            
            start_time = datetime.utcnow()
            logger.info(f"Creating OpenAI response with model {model}, messages: {len(input_messages or [])}")
            
            # Use modern Responses API for GPT-5
            if model.startswith("gpt-5") or model.startswith("o3"):
                # Convert to Responses API format
                responses_params = {
                    "model": model,
                    "input": input_messages[-1].get("content", "") if input_messages else "",
                    "instructions": next((msg.get("content", "") for msg in input_messages if msg.get("role") == "system"), None),
                    "temperature": temperature
                }
                
                if tools:
                    responses_params["tools"] = tools
                if response_format:
                    responses_params["text"] = {"format": response_format}
                if max_tokens:
                    responses_params["max_output_tokens"] = max_tokens
                if conversation_id:
                    responses_params["conversation"] = conversation_id
                
                # Create response using Responses API
                response_data = await self._create_response_via_responses_api(responses_params)
                # Convert to ChatCompletion format for backward compatibility
                response = self._convert_responses_to_completion(response_data)
            else:
                # Fallback to Chat Completions API for older models
                response = await self.client.chat.completions.create(**request_params)
            
            # Process and structure the response
            processed_response = self._process_response(response, metadata)
            
            # Add performance metrics
            end_time = datetime.utcnow()
            duration_ms = (end_time - start_time).total_seconds() * 1000
            
            usage = processed_response.get('usage', {})
            logger.info(
                f"OpenAI response completed successfully - "
                f"Duration: {duration_ms:.1f}ms, "
                f"Tokens: {usage.get('total_tokens', 0)}, "
                f"Model: {model}"
            )
            
            # Add performance metadata
            processed_response['performance'] = {
                'duration_ms': duration_ms,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }
            
            return processed_response
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}")
            raise ExternalServiceError(f"OpenAI API call failed: {str(e)}")
    
    async def stream_response(
        self,
        model: str = "gpt-5",
        input_messages: List[Dict[str, Any]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        conversation_id: Optional[str] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream response using OpenAI Chat Completions API with streaming.
        
        Yields events like:
        - text_delta: Incremental text
        - tool_call_delta: Tool call arguments
        - stream_completed: Final completion event
        """
        try:
            request_params = {
                "model": model,
                "messages": input_messages or [],
                "temperature": temperature,
                "stream": True
            }
            
            # Add optional parameters
            if tools:
                request_params["tools"] = tools
                request_params["tool_choice"] = "auto"
            if response_format:
                request_params["response_format"] = response_format
            if max_tokens:
                request_params["max_tokens"] = max_tokens
            
            logger.info(f"Starting OpenAI response stream with model {model}")
            
            stream = await self.client.chat.completions.create(**request_params)
            async for chunk in stream:
                if chunk.choices:
                    choice = chunk.choices[0]
                    if choice.delta and choice.delta.content:
                        yield {
                            "type": "text_delta",
                            "delta": choice.delta.content,
                            "timestamp": datetime.utcnow().isoformat()
                        }
                
            yield {
                "type": "stream_completed",
                "timestamp": datetime.utcnow().isoformat()
            }
                
        except Exception as e:
            logger.error(f"OpenAI streaming failed: {str(e)}")
            yield {
                "type": "stream_error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def _process_response(self, response: ChatCompletion, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Process OpenAI response into standardized format"""
        try:
            choice = response.choices[0] if response.choices else None
            message = choice.message if choice else None
            
            processed = {
                "id": response.id,
                "model": response.model,
                "output_text": message.content if message else '',
                "usage": self._extract_usage(response),
                "tool_calls": [],
                "structured_output": None,
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": metadata or {}
            }
            
            # Extract tool calls
            if message and message.tool_calls:
                for tool_call in message.tool_calls:
                    processed["tool_calls"].append({
                        "id": tool_call.id,
                        "type": tool_call.type,
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": tool_call.function.arguments
                        }
                    })
            
            # For structured outputs, parse the content if it's JSON
            if message and message.content:
                try:
                    import json
                    parsed_content = json.loads(message.content)
                    processed["structured_output"] = parsed_content
                except (json.JSONDecodeError, TypeError):
                    pass
            
            return processed
            
        except Exception as e:
            logger.error(f"Response processing failed: {str(e)}")
            return {
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": metadata or {}
            }
    
    
    def _extract_usage(self, response) -> Dict[str, Any]:
        """Extract usage information from response"""
        try:
            if hasattr(response, 'usage') and response.usage:
                usage = response.usage
                return {
                    "input_tokens": getattr(usage, 'prompt_tokens', 0),
                    "output_tokens": getattr(usage, 'completion_tokens', 0),
                    "total_tokens": getattr(usage, 'total_tokens', 0)
                }
            return {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
        except Exception:
            return {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}
    
    async def _create_response_via_responses_api(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create response using modern Responses API endpoint"""
        try:
            import httpx
            
            headers = {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.openai.com/v1/responses",
                    json=params,
                    headers=headers,
                    timeout=self.settings.openai.timeout if hasattr(self.settings.openai, 'timeout') else 120.0
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Responses API call failed: {str(e)}")
            # Fallback to regular completion
            raise ExternalServiceError(f"Responses API call failed: {str(e)}")
    
    def _convert_responses_to_completion(self, response_data: Dict[str, Any]) -> Any:
        """Convert Responses API response to ChatCompletion format for compatibility"""
        try:
            # Extract the response content
            output = response_data.get("output", [])
            text_content = ""
            tool_calls = []
            
            for item in output:
                if item.get("type") == "message":
                    content = item.get("content", [])
                    for part in content:
                        if part.get("type") == "output_text":
                            text_content += part.get("text", "")
                        # Handle tool calls if present
                        elif part.get("type") == "tool_call":
                            tool_calls.append({
                                "id": part.get("id"),
                                "type": "function", 
                                "function": {
                                    "name": part.get("function", {}).get("name"),
                                    "arguments": part.get("function", {}).get("arguments")
                                }
                            })
            
            # Create a ChatCompletion-like object
            class MockChoice:
                def __init__(self, content, tool_calls):
                    self.message = MockMessage(content, tool_calls)
            
            class MockMessage:
                def __init__(self, content, tool_calls):
                    self.content = content
                    self.tool_calls = tool_calls
                    
            class MockCompletion:
                def __init__(self, response_data, text_content, tool_calls):
                    self.id = response_data.get("id", "resp_unknown")
                    self.model = response_data.get("model", "gpt-5")
                    self.choices = [MockChoice(text_content, tool_calls)]
                    self.usage = self._extract_usage_from_responses(response_data)
                    
                def _extract_usage_from_responses(self, data):
                    usage_data = data.get("usage", {})
                    class MockUsage:
                        def __init__(self, usage_data):
                            self.prompt_tokens = usage_data.get("input_tokens", 0)
                            self.completion_tokens = usage_data.get("output_tokens", 0)
                            self.total_tokens = usage_data.get("total_tokens", 0)
                    return MockUsage(usage_data)
            
            return MockCompletion(response_data, text_content, tool_calls)
            
        except Exception as e:
            logger.error(f"Response conversion failed: {str(e)}")
            # Return a minimal completion object
            class FailedCompletion:
                def __init__(self):
                    self.id = "failed"
                    self.model = "gpt-5"
                    self.choices = []
                    self.usage = None
            return FailedCompletion()


# Singleton instance for global use
_openai_service: Optional[OpenAIResponsesService] = None


def get_openai_service() -> OpenAIResponsesService:
    """Get or create OpenAI service singleton"""
    global _openai_service
    if _openai_service is None:
        _openai_service = OpenAIResponsesService()
    return _openai_service


async def create_structured_response(
    prompt: str,
    schema: Dict[str, Any],
    model: str = "gpt-5",
    system_prompt: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Convenience function for structured outputs with JSON schema.
    
    Args:
        prompt: User prompt
        schema: JSON schema for structured output
        model: GPT model to use (gpt-5, o3)
        system_prompt: Optional system prompt
        **kwargs: Additional parameters
        
    Returns:
        Response with structured output
    """
    service = get_openai_service()
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    
    response_format = {
        "type": "json_schema",
        "json_schema": {"name": "StructuredOutput", "schema": schema}
    }
    
    return await service.create_response(
        model=model,
        input_messages=messages,
        response_format=response_format,
        **kwargs
    )


async def create_tool_response(
    prompt: str,
    tools: List[Dict[str, Any]],
    model: str = "gpt-5",
    system_prompt: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Convenience function for tool calling.
    
    Args:
        prompt: User prompt
        tools: Tool definitions
        model: GPT model to use (gpt-5, o3)
        system_prompt: Optional system prompt
        **kwargs: Additional parameters
        
    Returns:
        Response with potential tool calls
    """
    service = get_openai_service()
    
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    
    return await service.create_response(
        model=model,
        input_messages=messages,
        tools=tools,
        **kwargs
    )