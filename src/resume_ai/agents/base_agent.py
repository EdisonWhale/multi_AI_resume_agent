"""
Simplified BaseAgent for v1.2 architecture.

Used by new agents like BulletPolisher to maintain consistency while
supporting the simplified ThreadSupervisor + Workers pattern.
"""

import asyncio
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from datetime import datetime

from ..core.logging import get_logger
from ..core.exceptions import AgentExecutionError

logger = get_logger(__name__)


class BaseAgent(ABC):
    """
    Simplified base class for v1.2 agents.
    
    Provides common functionality while allowing flexibility
    for different agent implementations.
    """
    
    def __init__(
        self,
        agent_name: str,
        agent_type: str,
        description: str,
        timeout_seconds: int = 60
    ):
        self.agent_name = agent_name
        self.agent_type = agent_type
        self.description = description
        self.timeout_seconds = timeout_seconds
        
        # Execution tracking
        self.execution_count = 0
        self.total_execution_time = 0.0
        self.last_execution_time = None
        self.error_count = 0
        self.last_error = None
        
        logger.info(f"Initialized {agent_name} agent: {description}")
    
    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the agent with provided arguments."""
        pass
    
    async def _execute_with_timeout(self, coro) -> Any:
        """Execute coroutine with timeout handling."""
        try:
            return await asyncio.wait_for(coro, timeout=self.timeout_seconds)
        except asyncio.TimeoutError as e:
            self.error_count += 1
            self.last_error = f"Execution timeout after {self.timeout_seconds}s"
            logger.error(f"{self.agent_name} execution timeout", timeout=self.timeout_seconds)
            raise AgentExecutionError(
                f"{self.agent_name} execution timed out after {self.timeout_seconds}s"
            ) from e
    
    def _track_execution(self, start_time: float, success: bool = True):
        """Track execution metrics."""
        execution_time = time.time() - start_time
        self.execution_count += 1
        self.total_execution_time += execution_time
        self.last_execution_time = datetime.now(datetime.UTC)
        
        if not success:
            self.error_count += 1
        
        logger.debug(
            f"{self.agent_name} execution tracked",
            execution_time=execution_time,
            success=success,
            total_executions=self.execution_count
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent execution statistics."""
        avg_execution_time = (
            self.total_execution_time / self.execution_count 
            if self.execution_count > 0 else 0
        )
        
        return {
            "agent_name": self.agent_name,
            "agent_type": self.agent_type,
            "execution_count": self.execution_count,
            "error_count": self.error_count,
            "success_rate": (
                (self.execution_count - self.error_count) / self.execution_count
                if self.execution_count > 0 else 1.0
            ),
            "average_execution_time": avg_execution_time,
            "total_execution_time": self.total_execution_time,
            "last_execution_time": self.last_execution_time.isoformat() if self.last_execution_time else None,
            "last_error": self.last_error
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform basic health check."""
        try:
            # Basic health indicators
            is_healthy = (
                self.error_count == 0 or 
                (self.execution_count > 0 and self.error_count / self.execution_count < 0.5)
            )
            
            return {
                "agent_name": self.agent_name,
                "healthy": is_healthy,
                "execution_count": self.execution_count,
                "error_count": self.error_count,
                "last_error": self.last_error,
                "check_time": datetime.now(datetime.UTC).isoformat()
            }
            
        except Exception as e:
            logger.error(f"{self.agent_name} health check failed: {str(e)}")
            return {
                "agent_name": self.agent_name,
                "healthy": False,
                "error": str(e),
                "check_time": datetime.now(datetime.UTC).isoformat()
            }
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.agent_name}, type={self.agent_type})"