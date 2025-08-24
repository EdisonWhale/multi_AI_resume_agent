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
            
            # Always use GPT-5 Responses API for all models according to official docs
            if model.startswith("gpt-5") or model.startswith("gpt-4") or model.startswith("o3"):
                # Convert to proper Responses API format according to official OpenAI docs
                
                # Extract user input from messages (last user message)
                user_input = ""
                instructions = ""
                
                for msg in input_messages:
                    if msg.get("role") == "system":
                        instructions = msg.get("content", "")
                    elif msg.get("role") == "user":
                        user_input = msg.get("content", "")  # Use the most recent user input
                
                responses_params = {
                    "model": model,
                    "input": user_input  # Single user input as per docs
                    # Note: GPT-5 does not support temperature parameter
                }
                
                # Add instructions if present
                if instructions:
                    responses_params["instructions"] = instructions
                
                # Add tools in correct format for Responses API
                if tools:
                    responses_params["tools"] = tools
                
                # Add structured output format
                if response_format:
                    responses_params["text"] = {"format": response_format}
                
                # Add token limit
                if max_tokens:
                    responses_params["max_output_tokens"] = max_tokens
                
                # Add conversation if provided
                if conversation_id:
                    responses_params["conversation"] = conversation_id
                
                # Create response using official Responses API
                response_data = await self._create_response_via_responses_api(responses_params)
                # Convert to standardized format for backward compatibility
                response = self._convert_responses_to_completion(response_data)
            else:
                raise ExternalServiceError(
                    message=f"Model {model} not supported - only GPT-5 and O3 models are supported with Responses API",
                    error_code="UNSUPPORTED_MODEL"
                )
            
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
            
            # NOTE: Responses API doesn't support streaming yet
            # For now, we'll simulate streaming by chunking a single response
            if model.startswith(("gpt-5", "gpt-4", "o3")):
                # Use Responses API for single response, then simulate streaming
                user_input = ""
                instructions = ""
                
                for msg in input_messages:
                    if msg.get("role") == "system":
                        instructions = msg.get("content", "")
                    elif msg.get("role") == "user":
                        user_input = msg.get("content", "")
                
                responses_params = {
                    "model": model,
                    "input": user_input
                }
                
                if instructions:
                    responses_params["instructions"] = instructions
                if tools:
                    responses_params["tools"] = tools
                if response_format:
                    responses_params["text"] = {"format": response_format}
                if max_tokens:
                    responses_params["max_output_tokens"] = max_tokens
                
                # Get single response and simulate streaming
                response_data = await self._create_response_via_responses_api(responses_params)
                output = response_data.get("output", [])
                
                # Extract text content
                text_content = ""
                for item in output:
                    if item.get("type") == "message":
                        content_parts = item.get("content", [])
                        for content_part in content_parts:
                            if content_part.get("type") == "output_text":
                                text_content += content_part.get("text", "")
                
                # Simulate streaming by chunking the text
                words = text_content.split(" ")
                for i, word in enumerate(words):
                    delta = word + (" " if i < len(words) - 1 else "")
                    yield {
                        "type": "text_delta",
                        "delta": delta,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
            else:
                raise ExternalServiceError(
                    message=f"Model {model} not supported - only GPT-5 and O3 models are supported",
                    error_code="UNSUPPORTED_MODEL"
                )
                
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
        """Create response using official GPT-5 Responses API endpoint"""
        try:
            import httpx
            
            headers = {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json"
            }
            
            # Log the request for debugging
            logger.debug(f"Responses API request: {params}")
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.openai.com/v1/responses",
                    json=params,
                    headers=headers,
                    timeout=self.settings.openai.timeout if hasattr(self.settings.openai, 'timeout') else 120.0
                )
                
                # Check response status
                if response.status_code != 200:
                    error_text = response.text
                    logger.error(f"Responses API failed with status {response.status_code}: {error_text}")
                    try:
                        error_data = response.json()
                        error_message = error_data.get('error', {}).get('message', error_text)
                        logger.error(f"Responses API error details: {error_message}")
                    except:
                        pass
                    response.raise_for_status()
                
                result = response.json()
                logger.debug(f"Responses API successful: {result.get('id', 'unknown')}")
                return result
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Responses API HTTP error: {e.response.status_code} - {e.response.text}")
            raise ExternalServiceError(f"Responses API HTTP error: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Responses API call failed: {str(e)}")
            raise ExternalServiceError(f"Responses API call failed: {str(e)}")
    
    def _convert_responses_to_completion(self, response_data: Dict[str, Any]) -> Any:
        """Convert Responses API response to ChatCompletion format based on official docs"""
        try:
            # According to official docs, output is an array of items
            output = response_data.get("output", [])
            text_content = ""
            tool_calls = []
            
            # Process each output item according to official response format
            for item in output:
                if item.get("type") == "message":  # No need to check role, it's implied
                    # Extract content from message according to actual response structure
                    content_parts = item.get("content", [])
                    for content_part in content_parts:
                        if content_part.get("type") == "output_text":
                            text_content += content_part.get("text", "")
                        elif content_part.get("type") == "tool_call":
                            # Handle tool calls according to official format
                            tool_calls.append({
                                "id": content_part.get("id", "tool_unknown"),
                                "type": "function",
                                "function": {
                                    "name": content_part.get("function", {}).get("name", "unknown"),
                                    "arguments": content_part.get("function", {}).get("arguments", "{}")
                                }
                            })
                # Skip reasoning items for now (they don't contain text output)
            
            # Create ChatCompletion-compatible object with proper tool call structure
            class ResponseChoice:
                def __init__(self, content, tool_calls):
                    self.message = ResponseMessage(content, tool_calls)
            
            class ResponseMessage:
                def __init__(self, content, tool_calls):
                    self.content = content
                    self.tool_calls = self._format_tool_calls(tool_calls)
                    
                def _format_tool_calls(self, tool_calls):
                    """Format tool calls for OpenAI API compatibility"""
                    if not tool_calls:
                        return []
                    
                    formatted = []
                    for tc in tool_calls:
                        class ToolCall:
                            def __init__(self, id, function_name, arguments):
                                self.id = id
                                self.type = "function"
                                self.function = ToolCallFunction(function_name, arguments)
                        
                        class ToolCallFunction:
                            def __init__(self, name, arguments):
                                self.name = name
                                self.arguments = arguments
                        
                        formatted.append(ToolCall(
                            tc.get("id", "tool_unknown"),
                            tc.get("function", {}).get("name", "unknown"),
                            tc.get("function", {}).get("arguments", "{}")
                        ))
                    
                    return formatted
            
            class ResponseCompletion:
                def __init__(self, response_data, text_content, tool_calls):
                    self.id = response_data.get("id", "resp_unknown")
                    self.model = response_data.get("model", "gpt-5")
                    self.choices = [ResponseChoice(text_content, tool_calls)]
                    self.usage = self._extract_usage_from_responses(response_data)
                    
                def _extract_usage_from_responses(self, data):
                    """Extract usage data from Responses API format"""
                    usage_data = data.get("usage", {})
                    
                    class ResponseUsage:
                        def __init__(self, usage_data):
                            self.prompt_tokens = usage_data.get("input_tokens", 0)
                            self.completion_tokens = usage_data.get("output_tokens", 0)  
                            self.total_tokens = usage_data.get("total_tokens", 0)
                    
                    return ResponseUsage(usage_data)
            
            return ResponseCompletion(response_data, text_content, tool_calls)
            
        except Exception as e:
            logger.error(f"Responses API response conversion failed: {str(e)}")
            # Return minimal completion for error handling
            class FailedCompletion:
                def __init__(self, error_msg):
                    self.id = "failed"
                    self.model = "gpt-5"
                    self.choices = []
                    self.usage = None
                    self.error = error_msg
            return FailedCompletion(str(e))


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