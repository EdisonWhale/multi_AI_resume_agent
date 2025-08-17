"""Base agent class for all Resume AI agents."""

import asyncio
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, TypeVar, Generic

from pydantic import BaseModel

from ...core.logging import get_logger
from ...core.exceptions import AgentError, ValidationError
from ...services.llm import OpenAIService, create_agent_llm
from ...schemas.workflow import AgentType

logger = get_logger(__name__)

# Generic type for agent input/output
T_Input = TypeVar('T_Input', bound=BaseModel)
T_Output = TypeVar('T_Output', bound=BaseModel)


class BaseAgent(ABC, Generic[T_Input, T_Output]):
    """Base class for all Resume AI agents."""
    
    def __init__(
        self,
        agent_type: AgentType,
        model: str = "gpt-4o",
        temperature: float = 0.1,
        max_tokens: int = 2000,
        timeout_seconds: int = 30
    ):
        self.agent_type = agent_type
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds
        
        # Initialize LLM service for this agent
        self.llm = create_agent_llm(
            agent_name=agent_type.value,
            temperature=temperature,
            max_tokens=max_tokens,
            model=model
        )
        
        # Agent metadata
        self.execution_count = 0
        self.total_tokens_used = 0
        self.total_cost_usd = 0.0
        
        logger.info(
            "Agent initialized",
            agent_type=agent_type.value,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens
        )
    
    @property
    @abstractmethod
    def input_schema(self) -> Type[T_Input]:
        """Input schema for this agent."""
        pass
    
    @property
    @abstractmethod
    def output_schema(self) -> Type[T_Output]:
        """Output schema for this agent."""
        pass
    
    @abstractmethod
    async def _execute_core_logic(self, input_data: T_Input) -> T_Output:
        """Core agent logic implementation."""
        pass
    
    @abstractmethod
    def _build_system_prompt(self) -> str:
        """Build the system prompt for this agent."""
        pass
    
    @abstractmethod
    def _build_user_prompt(self, input_data: T_Input) -> str:
        """Build the user prompt from input data."""
        pass
    
    def _validate_input(self, input_data: Dict[str, Any]) -> T_Input:
        """Validate and parse input data."""
        try:
            return self.input_schema.model_validate(input_data)
        except Exception as e:
            logger.error(
                "Input validation failed",
                agent_type=self.agent_type.value,
                error=str(e),
                input_data=input_data
            )
            raise ValidationError(
                message=f"Invalid input for {self.agent_type.value} agent: {str(e)}",
                error_code="INPUT_VALIDATION_ERROR",
                details={"input_data": input_data, "error": str(e)}
            ) from e
    
    def _validate_output(self, output_data: Any) -> T_Output:
        """Validate output data."""
        if isinstance(output_data, self.output_schema):
            return output_data
        
        try:
            if isinstance(output_data, dict):
                return self.output_schema.model_validate(output_data)
            else:
                # Try to parse as JSON if it's a string
                return self.output_schema.model_validate_json(str(output_data))
        except Exception as e:
            logger.error(
                "Output validation failed",
                agent_type=self.agent_type.value,
                error=str(e),
                output_data=str(output_data)[:500]  # Truncate for logging
            )
            raise ValidationError(
                message=f"Invalid output from {self.agent_type.value} agent: {str(e)}",
                error_code="OUTPUT_VALIDATION_ERROR",
                details={"error": str(e)}
            ) from e
    
    async def execute(self, input_data: Dict[str, Any]) -> T_Output:
        """Execute the agent with input validation and error handling."""
        start_time = time.time()
        execution_id = f"{self.agent_type.value}_{self.execution_count}"
        
        try:
            # Increment execution counter
            self.execution_count += 1
            
            logger.info(
                "Agent execution started",
                agent_type=self.agent_type.value,
                execution_id=execution_id,
                input_keys=list(input_data.keys())
            )
            
            # Validate input
            validated_input = self._validate_input(input_data)
            
            # Execute with timeout
            result = await asyncio.wait_for(
                self._execute_core_logic(validated_input),
                timeout=self.timeout_seconds
            )
            
            # Validate output
            validated_output = self._validate_output(result)
            
            # Calculate execution metrics
            duration_ms = int((time.time() - start_time) * 1000)
            
            logger.info(
                "Agent execution completed",
                agent_type=self.agent_type.value,
                execution_id=execution_id,
                duration_ms=duration_ms,
                success=True
            )
            
            return validated_output
            
        except asyncio.TimeoutError as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Agent execution timeout",
                agent_type=self.agent_type.value,
                execution_id=execution_id,
                duration_ms=duration_ms,
                timeout_seconds=self.timeout_seconds
            )
            raise AgentError(
                message=f"{self.agent_type.value} agent timed out after {self.timeout_seconds}s",
                error_code="AGENT_TIMEOUT",
                details={"timeout_seconds": self.timeout_seconds}
            ) from e
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Agent execution failed",
                agent_type=self.agent_type.value,
                execution_id=execution_id,
                duration_ms=duration_ms,
                error=str(e)
            )
            
            # Re-raise known exceptions
            if isinstance(e, (AgentError, ValidationError)):
                raise
            
            # Wrap unknown exceptions
            raise AgentError(
                message=f"{self.agent_type.value} agent execution failed: {str(e)}",
                error_code="AGENT_EXECUTION_ERROR",
                details={"error": str(e)}
            ) from e
    
    async def _make_llm_call(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: Optional[Type[BaseModel]] = None,
        **kwargs
    ) -> Any:
        """Make LLM call with consistent error handling and logging."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            if response_format:
                return await self.llm.async_structured_completion(
                    messages=messages,
                    response_model=response_format,
                    **kwargs
                )
            else:
                return await self.llm.async_chat_completion(
                    messages=messages,
                    **kwargs
                )
                
        except Exception as e:
            logger.error(
                "LLM call failed",
                agent_type=self.agent_type.value,
                error=str(e)
            )
            raise AgentError(
                message=f"LLM call failed for {self.agent_type.value}: {str(e)}",
                error_code="LLM_CALL_ERROR",
                details={"error": str(e)}
            ) from e
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics for this agent."""
        return {
            "agent_type": self.agent_type.value,
            "execution_count": self.execution_count,
            "total_tokens_used": self.total_tokens_used,
            "total_cost_usd": self.total_cost_usd,
            "average_tokens_per_execution": (
                self.total_tokens_used / self.execution_count 
                if self.execution_count > 0 else 0
            ),
            "average_cost_per_execution": (
                self.total_cost_usd / self.execution_count 
                if self.execution_count > 0 else 0.0
            )
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check for this agent."""
        try:
            # Simple LLM health check
            test_response = await self.llm.async_chat_completion([
                {"role": "user", "content": "Respond with 'OK' if you are functioning properly."}
            ])
            
            is_healthy = "OK" in test_response.upper()
            
            return {
                "agent_type": self.agent_type.value,
                "healthy": is_healthy,
                "model": self.model,
                "execution_count": self.execution_count,
                "last_check": time.time()
            }
            
        except Exception as e:
            logger.error(
                "Agent health check failed",
                agent_type=self.agent_type.value,
                error=str(e)
            )
            return {
                "agent_type": self.agent_type.value,
                "healthy": False,
                "error": str(e),
                "last_check": time.time()
            }