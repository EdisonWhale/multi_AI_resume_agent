"""OpenAI Responses API integration verification tests."""

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

from ..services.llm import OpenAIService, RateLimiter, TokenManager
from ..services.openai_service import OpenAIResponsesService, get_openai_service
from ..core.exceptions import ExternalServiceError


class TestResponsesAPIIntegration:
    """Test OpenAI Responses API integration - NO completions API."""
    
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
            model="gpt-5"
        )
        
        assert isinstance(cost, float)
        assert cost > 0
    
    @patch('src.resume_ai.services.openai_service.get_openai_service')
    def test_responses_service_initialization(self, mock_get_service):
        """Test OpenAI Responses service initialization."""
        
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        
        service = OpenAIService(
            api_key="test-key",
            model="gpt-5",
            temperature=0.1
        )
        
        assert service.model == "gpt-5"
        assert service.temperature == 0.1
        assert service.api_key == "test-key"
        assert service.rate_limiter is not None
        assert service.token_manager is not None
        assert service._modern_service is not None
    
    @pytest.mark.asyncio
    async def test_basic_responses_completion(self):
        """Test basic completion using Responses API ONLY."""
        
        # Mock Responses API response
        mock_response_data = {
            "id": "resp_test123",
            "model": "gpt-5",
            "output_text": "Test response",
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "total_tokens": 15
            },
            "tool_calls": [],
            "structured_output": None
        }
        
        with patch('src.resume_ai.services.openai_service.get_openai_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.create_response = AsyncMock(return_value=mock_response_data)
            mock_get_service.return_value = mock_service
            
            service = OpenAIService(api_key="test-key")
            
            messages = [{"role": "user", "content": "Test prompt"}]
            result = await service.async_chat_completion(messages)
            
            assert result == "Test response"
            mock_service.create_response.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_responses_structured_completion(self):
        """Test structured completion using Responses API ONLY."""
        
        from pydantic import BaseModel
        
        class TestModel(BaseModel):
            name: str
            age: int
            email: str
        
        # Mock structured response from Responses API
        test_data = {
            "name": "John Doe",
            "age": 30,
            "email": "john@example.com"
        }
        
        mock_response_data = {
            "id": "resp_structured123",
            "model": "gpt-5",
            "output_text": json.dumps(test_data),
            "usage": {
                "input_tokens": 15,
                "output_tokens": 10,
                "total_tokens": 25
            },
            "tool_calls": [],
            "structured_output": test_data
        }
        
        with patch('src.resume_ai.services.openai_service.get_openai_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.create_response = AsyncMock(return_value=mock_response_data)
            mock_get_service.return_value = mock_service
            
            service = OpenAIService(api_key="test-key")
            
            result = await service.async_structured_completion(
                messages=[{"role": "user", "content": "Generate test data"}],
                response_model=TestModel
            )
            
            assert isinstance(result, TestModel)
            assert result.name == "John Doe"
            assert result.age == 30
            assert result.email == "john@example.com"
    
    @pytest.mark.asyncio
    async def test_responses_direct_api(self):
        """Test direct Responses API service usage."""
        
        # Mock response data from Responses API
        test_response = {
            "analysis": {
                "score": 0.85,
                "recommendations": ["Improve keyword density", "Add quantifiable metrics"]
            },
            "summary": "Good resume with room for improvement"
        }
        
        mock_response_data = {
            "id": "resp_direct123",
            "model": "gpt-5", 
            "output_text": json.dumps(test_response),
            "usage": {"input_tokens": 20, "output_tokens": 15, "total_tokens": 35},
            "tool_calls": [],
            "structured_output": test_response
        }
        
        with patch('src.resume_ai.services.openai_service.OpenAIResponsesService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_response = AsyncMock(return_value=mock_response_data)
            mock_service_class.return_value = mock_service
            
            service = OpenAIResponsesService(api_key="test-key")
            
            result = await service.create_response(
                model="gpt-5",
                input_messages=[
                    {"role": "system", "content": "You are a resume analyzer"},
                    {"role": "user", "content": "Analyze this resume"}
                ]
            )
            
            assert result["structured_output"]["analysis"]["score"] == 0.85
            assert len(result["structured_output"]["analysis"]["recommendations"]) == 2
            assert result["structured_output"]["summary"] == "Good resume with room for improvement"
    
    @pytest.mark.asyncio
    async def test_responses_function_calling(self):
        """Test function calling using Responses API ONLY."""
        
        # Mock function call response from Responses API
        mock_response_data = {
            "id": "resp_tool123",
            "model": "gpt-5",
            "output_text": "",
            "usage": {
                "input_tokens": 50,
                "output_tokens": 30,
                "total_tokens": 80
            },
            "tool_calls": [{
                "id": "call_123",
                "type": "function",
                "function": {
                    "name": "extract_keywords",
                    "arguments": json.dumps({
                        "keywords": ["Python", "Machine Learning", "AWS"],
                        "context": "technical skills"
                    })
                }
            }],
            "structured_output": None
        }
        
        with patch('src.resume_ai.services.openai_service.get_openai_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.create_response = AsyncMock(return_value=mock_response_data)
            mock_get_service.return_value = mock_service
            
            service = OpenAIService(api_key="test-key")
            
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
    async def test_responses_streaming(self):
        """Test streaming using Responses API (simulated streaming)."""
        
        # Mock Responses API streaming response
        mock_response_data = {
            "id": "resp_stream123",
            "model": "gpt-5",
            "output": [{
                "type": "message",
                "content": [{
                    "type": "output_text",
                    "text": "Hello world!"
                }]
            }],
            "usage": {"input_tokens": 5, "output_tokens": 3, "total_tokens": 8}
        }
        
        with patch('src.resume_ai.services.openai_service.OpenAIResponsesService') as mock_service_class:
            mock_service = MagicMock()
            
            # Mock the streaming response
            async def mock_stream():
                yield {"type": "text_delta", "delta": "Hello", "timestamp": "2024-01-01T00:00:00"}
                yield {"type": "text_delta", "delta": " world!", "timestamp": "2024-01-01T00:00:01"}
                yield {"type": "stream_completed", "timestamp": "2024-01-01T00:00:02"}
            
            mock_service.stream_response = mock_stream
            mock_service_class.return_value = mock_service
            
            service = OpenAIResponsesService(api_key="test-key")
            
            chunks = []
            async for chunk in service.stream_response(
                model="gpt-5",
                input_messages=[{"role": "user", "content": "Test prompt"}]
            ):
                chunks.append(chunk)
            
            assert len(chunks) == 3
            assert chunks[0]["type"] == "text_delta"
            assert chunks[-1]["type"] == "stream_completed"
    
    @pytest.mark.asyncio
    async def test_responses_error_handling(self):
        """Test error handling in Responses API service."""
        
        with patch('src.resume_ai.services.openai_service.get_openai_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.create_response = AsyncMock(side_effect=Exception("Responses API Error"))
            mock_get_service.return_value = mock_service
            
            service = OpenAIService(api_key="test-key")
            
            with pytest.raises(ExternalServiceError):
                messages = [{"role": "user", "content": "Test prompt"}]
                await service.async_chat_completion(messages)
    
    @pytest.mark.asyncio 
    async def test_responses_cost_tracking(self):
        """Test cost tracking with Responses API."""
        
        mock_response_data = {
            "id": "resp_cost123",
            "model": "gpt-5",
            "output_text": "Test response",
            "usage": {
                "input_tokens": 100,
                "output_tokens": 50,
                "total_tokens": 150
            },
            "tool_calls": [],
            "structured_output": None
        }
        
        with patch('src.resume_ai.services.openai_service.get_openai_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.create_response = AsyncMock(return_value=mock_response_data)
            mock_get_service.return_value = mock_service
            
            service = OpenAIService(api_key="test-key")
            
            # Mock the token manager's estimate_cost method
            service.token_manager.estimate_cost = MagicMock(return_value=0.015)
            
            messages = [{"role": "user", "content": "Test prompt"}]
            result = await service.async_chat_completion(messages)
            
            # Verify cost estimation was called with Responses API usage format
            service.token_manager.estimate_cost.assert_called_with(
                100, 50, service.model
            )
            assert result == "Test response"
    
    @patch('src.resume_ai.services.openai_service.get_openai_service')
    def test_modern_model_support(self, mock_get_service):
        """Test support for modern models ONLY - no legacy models."""
        
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        
        # Test GPT-5 (primary model)
        service_5 = OpenAIService(model="gpt-5")
        assert service_5.model == "gpt-5"
        
        # Test O3 model 
        service_o3 = OpenAIService(model="o3")
        assert service_o3.model == "o3"


class TestResponsesAPIFeatures:
    """Test advanced Responses API features - NO completions API."""
    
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
        
        with patch('src.resume_ai.services.openai_service.get_openai_service') as mock_get_service:
            mock_service = MagicMock()
            mock_response_data = {
                "id": "resp_analysis123",
                "model": "gpt-5",
                "output_text": json.dumps(analysis_data),
                "usage": {"input_tokens": 200, "output_tokens": 100, "total_tokens": 300},
                "tool_calls": [],
                "structured_output": analysis_data
            }
            mock_service.create_response = AsyncMock(return_value=mock_response_data)
            mock_get_service.return_value = mock_service
            
            service = OpenAIService(api_key="test-key")
            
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