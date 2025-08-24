"""OpenAI LLM service with advanced features - Modern GPT-5 Responses API wrapper."""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Type, Union
from collections import deque
from functools import wraps

try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False
from openai.types.chat import ChatCompletion
from pydantic import BaseModel
from tenacity import (
    retry,
    wait_random_exponential,
    stop_after_attempt,
    retry_if_exception_type
)

from ..core.config import settings
from ..core.logging import get_logger, log_llm_call
from ..core.exceptions import ExternalServiceError

logger = get_logger(__name__)

# Import the modern OpenAI service
try:
    from .openai_service import get_openai_service
    MODERN_SERVICE_AVAILABLE = True
except ImportError:
    MODERN_SERVICE_AVAILABLE = False


class RateLimiter:
    """Rate limiter for OpenAI API calls."""
    
    def __init__(self, max_requests: int = 60, time_window: int = 60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = deque()
    
    def acquire(self) -> None:
        """Acquire permission to make a request."""
        now = time.time()
        
        # Clean expired requests
        while self.requests and self.requests[0] <= now - self.time_window:
            self.requests.popleft()
        
        # Check if we need to wait
        if len(self.requests) >= self.max_requests:
            sleep_time = self.time_window - (now - self.requests[0])
            if sleep_time > 0:
                logger.warning("Rate limit reached, sleeping", sleep_time=sleep_time)
                time.sleep(sleep_time)
        
        self.requests.append(now)


class TokenManager:
    """Token counting and management utilities."""
    
    @staticmethod
    def count_tokens(text: str, model: str = "gpt-5") -> int:
        """Count tokens in text for given model."""
        if not TIKTOKEN_AVAILABLE:
            # Rough estimation: ~4 chars per token
            return len(text) // 4
        
        try:
            encoding = tiktoken.encoding_for_model(model)
            return len(encoding.encode(text))
        except KeyError:
            # Fallback to cl100k_base encoding
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
    
    @staticmethod
    def estimate_cost(
        prompt_tokens: int,
        completion_tokens: int,
        model: str = "gpt-5"
    ) -> float:
        """Estimate cost in USD for given token counts."""
        # Modern model pricing (per 1M tokens)
        pricing = {
            "gpt-5": {"input": 5.00, "output": 15.00},  # GPT-5 pricing
            "o3": {"input": 8.00, "output": 24.00},     # O3 pricing
        }
        
        # Only support modern models - no fallback to old models
        if model not in pricing:
            raise ExternalServiceError(
                message=f"Model {model} not supported. Only GPT-5 and O3 models are supported.",
                error_code="UNSUPPORTED_MODEL"
            )
        
        model_pricing = pricing[model]
        
        prompt_cost = (prompt_tokens / 1_000_000) * model_pricing["input"]
        completion_cost = (completion_tokens / 1_000_000) * model_pricing["output"]
        
        return prompt_cost + completion_cost


class OpenAIService:
    """Enhanced OpenAI service with production features."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = None,  # Will read from settings instead of hardcoding
        temperature: float = 0.1,
        max_tokens: int = 1000,
        timeout: int = 30,
        max_retries: int = 3,
        rate_limit_rpm: int = 60
    ):
        self.api_key = api_key or settings.openai.api_key
        self.model = model or settings.openai.model  # Read from settings
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_retries = max_retries
        
        # Only use modern Responses API service - no legacy clients
        
        # Rate limiting
        self.rate_limiter = RateLimiter(max_requests=rate_limit_rpm, time_window=60)
        
        # Token management
        self.token_manager = TokenManager()
        
        # Initialize modern Responses API service (REQUIRED - no fallbacks)
        if not MODERN_SERVICE_AVAILABLE:
            raise ExternalServiceError(
                message="Modern OpenAI Responses service not available - completions API not supported",
                error_code="RESPONSES_API_REQUIRED"
            )
        
        try:
            self._modern_service = get_openai_service()
            logger.info("Modern OpenAI Responses service initialized", model=self.model)
        except Exception as e:
            logger.error(f"Failed to initialize modern Responses service: {e}")
            raise ExternalServiceError(
                message="Failed to initialize modern Responses service",
                error_code="RESPONSES_SERVICE_INIT_ERROR"
            ) from e
        
        logger.info("OpenAI service initialized", model=self.model)
    
    async def _make_modern_completion_request(self, messages: List[Dict[str, str]], **kwargs):
        """Make completion request using modern Responses API"""
        try:
            # Convert messages to OpenAI format
            input_messages = []
            for msg in messages:
                input_messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", "")
                })
            
            # Extract response format for structured output
            response_format = kwargs.get("response_format")
            structured_format = None
            if response_format and hasattr(response_format, "__bases__"):
                # Convert Pydantic model to JSON schema
                structured_format = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_format.__name__,
                        "schema": response_format.model_json_schema()
                    }
                }
            
            # Call modern service
            response_data = await self._modern_service.create_response(
                model=self.model,
                input_messages=input_messages,
                response_format=structured_format,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                **{k: v for k, v in kwargs.items() if k not in ['response_format']}
            )
            
            # Convert back to ChatCompletion-like format for compatibility
            return self._convert_modern_response_to_completion(response_data)
            
        except Exception as e:
            logger.error(f"Modern completion request failed: {e}")
            raise
    
    def _convert_modern_response_to_completion(self, response_data: Dict[str, Any]):
        """Convert modern service response to ChatCompletion format for compatibility"""
        class ResponsesCompletion:
            def __init__(self, response_data):
                self.id = response_data.get("id", "responses_completion")
                self.model = response_data.get("model", "gpt-5")
                self.choices = [ResponsesChoice(response_data)]
                self.usage = ResponsesUsage(response_data.get("usage", {}))
        
        class ResponsesChoice:
            def __init__(self, response_data):
                self.message = ResponsesMessage(response_data)
        
        class ResponsesMessage:
            def __init__(self, response_data):
                self.content = response_data.get("output_text", "")
                self.tool_calls = response_data.get("tool_calls", [])
                # For structured outputs
                structured = response_data.get("structured_output")
                if structured:
                    self.parsed = structured
        
        class ResponsesUsage:
            def __init__(self, usage_data):
                self.prompt_tokens = usage_data.get("input_tokens", 0)
                self.completion_tokens = usage_data.get("output_tokens", 0)
                self.total_tokens = usage_data.get("total_tokens", 0)
        
        return ResponsesCompletion(response_data)
    
    @retry(
        wait=wait_random_exponential(min=1, max=60),
        stop=stop_after_attempt(6),
        retry=retry_if_exception_type((Exception,))
    )
    def _make_completion_request(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> ChatCompletion:
        """Make completion request using ONLY modern Responses API - NO fallbacks."""
        self.rate_limiter.acquire()
        
        # ONLY use modern Responses API service - no fallbacks allowed
        if not self._modern_service:
            raise ExternalServiceError(
                message="Modern Responses API service not available - completions API not supported",
                error_code="RESPONSES_API_REQUIRED"
            )
        
        try:
            # Convert to async call for modern service
            import asyncio
            response = asyncio.run(self._make_modern_completion_request(messages, **kwargs))
            return response
        except Exception as e:
            logger.error(f"Modern Responses API failed: {e}")
            raise ExternalServiceError(
                message=f"Responses API call failed: {str(e)}",
                error_code="RESPONSES_API_ERROR",
                details={"model": self.model, "error": str(e)}
            ) from e
    
    @retry(
        wait=wait_random_exponential(min=1, max=60),
        stop=stop_after_attempt(6),
        retry=retry_if_exception_type((Exception,))
    )
    async def _make_async_completion_request(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> ChatCompletion:
        """Make async completion request using ONLY modern Responses API - NO fallbacks."""
        # ONLY use modern Responses API service - no fallbacks allowed
        if not self._modern_service:
            raise ExternalServiceError(
                message="Modern Responses API service not available - completions API not supported",
                error_code="RESPONSES_API_REQUIRED"
            )
        
        try:
            response = await self._make_modern_completion_request(messages, **kwargs)
            return response
        except Exception as e:
            logger.error(f"Modern async Responses API failed: {e}")
            raise ExternalServiceError(
                message=f"Async Responses API call failed: {str(e)}",
                error_code="RESPONSES_API_ERROR",
                details={"model": self.model, "error": str(e)}
            ) from e
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """Get chat completion response."""
        response = self._make_completion_request(messages, **kwargs)
        return response.choices[0].message.content or ""
    
    async def async_chat_completion(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> str:
        """Get async chat completion response."""
        response = await self._make_async_completion_request(messages, **kwargs)
        return response.choices[0].message.content or ""
    
    def structured_completion(
        self,
        messages: List[Dict[str, str]],
        response_model: Type[BaseModel],
        **kwargs
    ) -> BaseModel:
        """Get structured completion using Pydantic model."""
        # Use OpenAI's structured output feature
        kwargs["response_format"] = response_model
        
        response = self._make_completion_request(messages, **kwargs)
        
        # When using parse(), the response.choices[0].message.parsed contains the parsed object
        if hasattr(response.choices[0].message, 'parsed') and response.choices[0].message.parsed:
            return response.choices[0].message.parsed
        
        # Fallback to manual parsing if parsed is not available
        content = response.choices[0].message.content
        
        if not content:
            raise ExternalServiceError(
                message="Empty response from OpenAI",
                error_code="EMPTY_RESPONSE"
            )
        
        try:
            # Parse JSON response into Pydantic model
            return response_model.model_validate_json(content)
        except Exception as e:
            logger.error("Failed to parse structured response", content=content, error=str(e))
            raise ExternalServiceError(
                message="Failed to parse structured response",
                error_code="RESPONSE_PARSE_ERROR",
                details={"content": content, "error": str(e)}
            ) from e
    
    async def async_structured_completion(
        self,
        messages: List[Dict[str, str]],
        response_model: Type[BaseModel],
        **kwargs
    ) -> BaseModel:
        """Get async structured completion using Pydantic model."""
        kwargs["response_format"] = response_model
        
        response = await self._make_async_completion_request(messages, **kwargs)
        
        # When using parse(), the response.choices[0].message.parsed contains the parsed object
        if hasattr(response.choices[0].message, 'parsed') and response.choices[0].message.parsed:
            return response.choices[0].message.parsed
        
        # Fallback to manual parsing if parsed is not available
        content = response.choices[0].message.content
        
        if not content:
            raise ExternalServiceError(
                message="Empty response from OpenAI",
                error_code="EMPTY_RESPONSE"
            )
        
        try:
            return response_model.model_validate_json(content)
        except Exception as e:
            logger.error("Failed to parse structured response", content=content, error=str(e))
            raise ExternalServiceError(
                message="Failed to parse structured response",
                error_code="RESPONSE_PARSE_ERROR",
                details={"content": content, "error": str(e)}
            ) from e
    
    def function_call(
        self,
        messages: List[Dict[str, str]],
        tools: List[Dict[str, Any]],
        **kwargs
    ) -> Dict[str, Any]:
        """Make function call with tools."""
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
        
        response = self._make_completion_request(messages, **kwargs)
        
        message = response.choices[0].message
        
        if message.tool_calls:
            tool_call = message.tool_calls[0]
            return {
                "function_name": tool_call.function.name,
                "arguments": json.loads(tool_call.function.arguments),
                "tool_call_id": tool_call.id
            }
        
        return {
            "content": message.content,
            "function_name": None,
            "arguments": None
        }
    
    async def batch_completions(
        self,
        message_batches: List[List[Dict[str, str]]],
        **kwargs
    ) -> List[str]:
        """Process multiple completion requests in parallel."""
        tasks = [
            self.async_chat_completion(messages, **kwargs)
            for messages in message_batches
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle any exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Batch completion {i} failed", error=str(result))
                processed_results.append("")
            else:
                processed_results.append(result)
        
        return processed_results
    
    def estimate_request_cost(
        self,
        messages: List[Dict[str, str]],
        max_completion_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """Estimate cost for a request before making it."""
        # Count prompt tokens
        prompt_text = "\n".join([msg["content"] for msg in messages])
        prompt_tokens = self.token_manager.count_tokens(prompt_text, self.model)
        
        # Estimate completion tokens
        completion_tokens = max_completion_tokens or self.max_tokens
        
        # Calculate cost
        cost = self.token_manager.estimate_cost(
            prompt_tokens, completion_tokens, self.model
        )
        
        return {
            "prompt_tokens": prompt_tokens,
            "estimated_completion_tokens": completion_tokens,
            "estimated_total_tokens": prompt_tokens + completion_tokens,
            "estimated_cost_usd": cost,
            "model": self.model
        }


# Global service instance
_openai_service: Optional[OpenAIService] = None


def get_openai_service() -> OpenAIService:
    """Get global OpenAI service instance."""
    global _openai_service
    
    if _openai_service is None:
        _openai_service = OpenAIService(
            model=settings.openai.model,
            temperature=settings.openai.temperature,
            max_tokens=settings.openai.max_tokens
        )
    
    return _openai_service


def create_agent_llm(
    agent_name: str,
    temperature: float = 0.1,
    max_tokens: int = 1000,
    model: Optional[str] = None
) -> OpenAIService:
    """Create OpenAI service instance for specific agent."""
    return OpenAIService(
        model=model or settings.openai.model,
        temperature=temperature,
        max_tokens=max_tokens,
        rate_limit_rpm=30  # Lower rate limit per agent
    )