"""Integration tests for workflow API."""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from ..api.app import create_app
from ..services.llm import OpenAIService
from ..services.database import DatabaseService  
from ..services.vector_store import VectorStoreService
from ..schemas.workflow import WorkflowConfig


@pytest.fixture
def app():
    """Create test app."""
    return create_app()


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_services():
    """Mock external services."""
    openai_service = AsyncMock(spec=OpenAIService)
    db_service = AsyncMock(spec=DatabaseService)
    vector_service = AsyncMock(spec=VectorStoreService)
    
    return {
        "openai_service": openai_service,
        "db_service": db_service,
        "vector_service": vector_service
    }


@pytest.fixture
def mock_user():
    """Mock authenticated user."""
    return {
        "id": "test-user-123",
        "email": "test@example.com",
        "name": "Test User"
    }


class TestWorkflowIntegration:
    """Test workflow API integration."""
    
    def test_upload_resume_endpoint(self, client):
        """Test resume upload endpoint."""
        # Mock file upload
        test_file_content = "Test resume content"
        files = {"file": ("test_resume.txt", test_file_content, "text/plain")}
        
        # This would normally require authentication
        # For now, test the endpoint structure
        response = client.post("/api/v1/workflow/upload", files=files)
        
        # Should fail due to authentication requirement
        assert response.status_code in [401, 422]  # Unauthorized or validation error
    
    def test_start_workflow_endpoint(self, client):
        """Test workflow start endpoint."""
        request_data = {
            "resume_text": "Test resume content",
            "job_text": "Test job description",
            "user_preferences": {"focus": "ats_optimization"},
            "auto_apply_patches": False
        }
        
        response = client.post("/api/v1/workflow/start", json=request_data)
        
        # Should fail due to authentication requirement
        assert response.status_code in [401, 422]
    
    def test_workflow_status_endpoint(self, client):
        """Test workflow status endpoint."""
        workflow_id = "test-workflow-123"
        
        response = client.get(f"/api/v1/workflow/{workflow_id}")
        
        # Should fail due to authentication requirement
        assert response.status_code in [401, 404]
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestWorkflowExecution:
    """Test workflow execution logic."""
    
    @pytest.mark.asyncio
    async def test_workflow_state_creation(self):
        """Test workflow state creation."""
        from ..schemas.workflow import WorkflowState, WorkflowConfig
        
        config = WorkflowConfig(
            enable_human_review=True,
            strictness_level="standard",
            optimization_focus=["ats_optimization"]
        )
        
        state = WorkflowState(
            workflow_id="test-123",
            current_step="parsing",
            raw_text="Test resume content",
            job_description="Test job description",
            config=config
        )
        
        assert state.workflow_id == "test-123"
        assert state.current_step == "parsing"
        assert state.config.strictness_level == "standard"
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, mock_services):
        """Test agent initialization."""
        from ..agents.parsing.agent import ParsingAgent
        from ..agents.ats.agent import ATSAgent
        from ..agents.hr.agent import HRAgent
        from ..agents.rewrite.agent import RewriteAgent
        from ..agents.factcheck.agent import FactCheckAgent
        
        # Test agent creation
        parsing_agent = ParsingAgent(mock_services["openai_service"])
        ats_agent = ATSAgent(mock_services["openai_service"], mock_services["vector_service"])
        hr_agent = HRAgent(mock_services["openai_service"])
        rewrite_agent = RewriteAgent(mock_services["openai_service"])
        factcheck_agent = FactCheckAgent(mock_services["openai_service"])
        
        assert parsing_agent is not None
        assert ats_agent is not None
        assert hr_agent is not None
        assert rewrite_agent is not None
        assert factcheck_agent is not None
    
    @pytest.mark.asyncio
    async def test_master_workflow_creation(self, mock_services):
        """Test master workflow creation."""
        from ..workflows.master import MasterWorkflow
        from ..agents.parsing.agent import ParsingAgent
        from ..agents.ats.agent import ATSAgent
        from ..agents.hr.agent import HRAgent
        from ..agents.rewrite.agent import RewriteAgent
        from ..agents.factcheck.agent import FactCheckAgent
        
        # Initialize agents
        parsing_agent = ParsingAgent(mock_services["openai_service"])
        ats_agent = ATSAgent(mock_services["openai_service"], mock_services["vector_service"])
        hr_agent = HRAgent(mock_services["openai_service"])
        rewrite_agent = RewriteAgent(mock_services["openai_service"])
        factcheck_agent = FactCheckAgent(mock_services["openai_service"])
        
        # Create master workflow
        master_workflow = MasterWorkflow(
            parsing_agent=parsing_agent,
            ats_agent=ats_agent,
            hr_agent=hr_agent,
            rewrite_agent=rewrite_agent,
            factcheck_agent=factcheck_agent
        )
        
        assert master_workflow is not None
        assert master_workflow.graph is not None


class TestWorkflowConfiguration:
    """Test workflow configuration."""
    
    def test_workflow_config_defaults(self):
        """Test workflow config default values."""
        from ..schemas.workflow import WorkflowConfig
        
        config = WorkflowConfig()
        
        assert config.enable_human_review is True
        assert config.strictness_level == "standard"
        assert len(config.optimization_focus) > 0
    
    def test_workflow_config_customization(self):
        """Test workflow config customization."""
        from ..schemas.workflow import WorkflowConfig
        
        config = WorkflowConfig(
            enable_human_review=False,
            strictness_level="strict",
            optimization_focus=["ats_optimization", "keyword_density"],
            max_iterations=5,
            timeout_minutes=30
        )
        
        assert config.enable_human_review is False
        assert config.strictness_level == "strict"
        assert "ats_optimization" in config.optimization_focus
        assert config.max_iterations == 5
        assert config.timeout_minutes == 30


if __name__ == "__main__":
    pytest.main([__file__, "-v"])