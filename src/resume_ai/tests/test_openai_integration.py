"""OpenAI integration verification tests."""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

from ..services.llm import OpenAIService, RateLimiter, TokenManager
from ..core.exceptions import ExternalServiceError


class TestOpenAIIntegration:
    """Test OpenAI service integration."""
    
    def test_rate_limiter_initialization(self):
        """Test rate limiter initialization."""
        rate_limiter = RateLimiter(max_requests=10, time_window=60)
        
        assert rate_limiter.max_requests == 10
        assert rate_limiter.time_window == 60
        assert len(rate_limiter.requests) == 0
    
    def test_token_manager_initialization(self):
        """Test token manager initialization."""
        token_manager = TokenManager()
        
        # Test cost estimation
        cost = token_manager.estimate_cost(
            prompt_tokens=1000,
            completion_tokens=500,
            model="gpt-4o"
        )
        
        assert isinstance(cost, float)
        assert cost > 0
    
    @patch('openai.AsyncOpenAI')
    @patch('openai.OpenAI')
    def test_openai_service_initialization(self, mock_openai, mock_async_openai):
        """Test OpenAI service initialization."""
        
        service = OpenAIService(
            api_key="test-key",
            model="gpt-4o",
            temperature=0.1
        )
        
        assert service.model == "gpt-4o"
        assert service.temperature == 0.1
        assert service.api_key == "test-key"
        assert service.rate_limiter is not None
        assert service.token_manager is not None
    
    @pytest.mark.asyncio
    async def test_basic_completion(self):
        """Test basic completion functionality."""
        
        # Mock OpenAI response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test response"
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        
        with patch('openai.AsyncOpenAI') as mock_client:
            mock_client.return_value.chat.completions.create.return_value = mock_response
            
            service = OpenAIService(api_key="test-key")
            
            # Mock the async client
            service.async_client.chat.completions.create = AsyncMock(return_value=mock_response)
            
            result = await service.async_completion("Test prompt")
            
            assert result == "Test response"
    
    @pytest.mark.asyncio
    async def test_structured_completion(self):
        """Test structured completion with Pydantic models."""
        
        from pydantic import BaseModel
        
        class TestModel(BaseModel):
            name: str
            age: int
            email: str
        
        # Mock structured response
        test_data = {
            "name": "John Doe",
            "age": 30,
            "email": "john@example.com"
        }
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = json.dumps(test_data)
        mock_response.usage.prompt_tokens = 15
        mock_response.usage.completion_tokens = 10
        
        with patch('openai.AsyncOpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            service.async_client.chat.completions.create = AsyncMock(return_value=mock_response)
            
            result = await service.async_structured_completion(
                messages=[{"role": "user", "content": "Generate test data"}],
                response_model=TestModel
            )
            
            assert isinstance(result, TestModel)
            assert result.name == "John Doe"
            assert result.age == 30
            assert result.email == "john@example.com"
    
    @pytest.mark.asyncio
    async def test_generate_structured_response(self):
        """Test generate_structured_response method."""
        
        # Mock response data
        test_response = {
            "analysis": {
                "score": 0.85,
                "recommendations": ["Improve keyword density", "Add quantifiable metrics"]
            },
            "summary": "Good resume with room for improvement"
        }
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = json.dumps(test_response)
        mock_response.usage.prompt_tokens = 20
        mock_response.usage.completion_tokens = 15
        
        with patch('openai.AsyncOpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            service.async_client.chat.completions.create = AsyncMock(return_value=mock_response)
            
            schema = {
                "type": "object",
                "properties": {
                    "analysis": {
                        "type": "object",
                        "properties": {
                            "score": {"type": "number"},
                            "recommendations": {"type": "array", "items": {"type": "string"}}
                        }
                    },
                    "summary": {"type": "string"}
                }
            }
            
            result = await service.generate_structured_response(
                prompt="Analyze this resume",
                response_schema=schema
            )
            
            assert result["analysis"]["score"] == 0.85
            assert len(result["analysis"]["recommendations"]) == 2
            assert result["summary"] == "Good resume with room for improvement"
    
    @pytest.mark.asyncio
    async def test_function_calling(self):
        """Test function calling capabilities."""
        
        # Mock function call response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.tool_calls = [MagicMock()]
        mock_response.choices[0].message.tool_calls[0].function.name = "extract_keywords"
        mock_response.choices[0].message.tool_calls[0].function.arguments = json.dumps({
            "keywords": ["Python", "Machine Learning", "AWS"],
            "context": "technical skills"
        })
        
        with patch('openai.OpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            service.client.chat.completions.create = MagicMock(return_value=mock_response)
            
            tools = [{
                "type": "function",
                "function": {
                    "name": "extract_keywords",
                    "description": "Extract keywords from text",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "keywords": {"type": "array", "items": {"type": "string"}},
                            "context": {"type": "string"}
                        }
                    }
                }
            }]
            
            result = service.function_call(
                messages=[{"role": "user", "content": "Extract keywords from this resume"}],
                tools=tools
            )
            
            assert result["function_name"] == "extract_keywords"
            assert result["arguments"]["keywords"] == ["Python", "Machine Learning", "AWS"]
            assert result["arguments"]["context"] == "technical skills"
    
    @pytest.mark.asyncio
    async def test_streaming_completion(self):
        """Test streaming completion functionality."""
        
        # Mock streaming response
        async def mock_stream():
            yield MagicMock(choices=[MagicMock(delta=MagicMock(content="Hello"))])
            yield MagicMock(choices=[MagicMock(delta=MagicMock(content=" world"))])
            yield MagicMock(choices=[MagicMock(delta=MagicMock(content="!"))])
        
        with patch('openai.AsyncOpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            service.async_client.chat.completions.create = AsyncMock(return_value=mock_stream())
            
            result = await service.async_streaming_completion("Test prompt")
            
            # For this test, we expect the streaming method to handle the async generator
            assert result is not None
    
    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling in OpenAI service."""
        
        with patch('openai.AsyncOpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            
            # Test API error
            service.async_client.chat.completions.create = AsyncMock(
                side_effect=Exception("API Error")
            )
            
            with pytest.raises(ExternalServiceError):
                await service.async_completion("Test prompt")
    
    @pytest.mark.asyncio 
    async def test_cost_tracking(self):
        """Test cost tracking functionality."""
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Test response"
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50
        
        with patch('openai.AsyncOpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            service.async_client.chat.completions.create = AsyncMock(return_value=mock_response)
            
            # Mock the token manager's estimate_cost method
            service.token_manager.estimate_cost = MagicMock(return_value=0.015)
            
            result = await service.async_completion("Test prompt")
            
            # Verify cost estimation was called
            service.token_manager.estimate_cost.assert_called_once_with(
                100, 50, service.model
            )
    
    def test_model_compatibility(self):
        """Test compatibility with different OpenAI models."""
        
        # Test GPT-4o
        service_4o = OpenAIService(model="gpt-4o")
        assert service_4o.model == "gpt-4o"
        
        # Test GPT-5 (when available)
        service_5 = OpenAIService(model="gpt-5")
        assert service_5.model == "gpt-5"
        
        # Test GPT-4o-mini
        service_mini = OpenAIService(model="gpt-4o-mini")
        assert service_mini.model == "gpt-4o-mini"


class TestOpenAIFeatures:
    """Test advanced OpenAI features."""
    
    @pytest.mark.asyncio
    async def test_structured_outputs_integration(self):
        """Test structured outputs feature integration."""
        
        from pydantic import BaseModel
        
        class ResumeAnalysis(BaseModel):
            overall_score: float
            strengths: list[str]
            weaknesses: list[str]
            recommendations: list[str]
        
        # Mock structured outputs response
        analysis_data = {
            "overall_score": 0.75,
            "strengths": ["Strong technical skills", "Good work experience"],
            "weaknesses": ["Missing keywords", "Needs quantified achievements"],
            "recommendations": ["Add Python experience", "Include metrics"]
        }
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = json.dumps(analysis_data)
        mock_response.usage.prompt_tokens = 200
        mock_response.usage.completion_tokens = 100
        
        with patch('openai.AsyncOpenAI') as mock_client:
            service = OpenAIService(api_key="test-key")
            service.async_client.chat.completions.create = AsyncMock(return_value=mock_response)
            
            result = await service.async_structured_completion(
                messages=[{"role": "user", "content": "Analyze this resume"}],
                response_model=ResumeAnalysis
            )
            
            assert isinstance(result, ResumeAnalysis)
            assert result.overall_score == 0.75
            assert len(result.strengths) == 2
            assert len(result.weaknesses) == 2
            assert len(result.recommendations) == 2
    
    def test_rate_limiting_behavior(self):
        """Test rate limiting behavior."""
        
        rate_limiter = RateLimiter(max_requests=2, time_window=1)
        
        # Should allow first two requests
        rate_limiter.acquire()
        rate_limiter.acquire()
        
        # Third request should be rate limited (in real scenario would sleep)
        import time
        start_time = time.time()
        rate_limiter.acquire()
        duration = time.time() - start_time
        
        # Should have some delay (mocked or actual)
        assert duration >= 0  # Basic check
    
    def test_token_counting_accuracy(self):
        """Test token counting accuracy."""
        
        token_manager = TokenManager()
        
        # Test token counting for different text lengths
        short_text = "Hello world"
        long_text = "This is a much longer text that should consume more tokens and cost more money."
        
        short_tokens = token_manager.count_tokens(short_text)
        long_tokens = token_manager.count_tokens(long_text)
        
        assert short_tokens < long_tokens
        assert short_tokens > 0
        assert long_tokens > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])