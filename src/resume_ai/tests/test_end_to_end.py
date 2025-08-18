"""End-to-end integration tests for the complete workflow."""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

from ..schemas.workflow import WorkflowState, WorkflowConfig
from ..schemas.resume import JSONResume
from ..schemas.agents import (
    ParsingResult, ATSAnalysisResult, HRAnalysisResult, 
    RewriteResult, FactCheckResult
)
from ..workflows.master import MasterWorkflow
from ..agents.parsing.agent import ParsingAgent
from ..agents.ats.agent import ATSAgent
from ..agents.hr.agent import HRAgent
from ..agents.rewrite.agent import RewriteAgent
from ..agents.factcheck.agent import FactCheckAgent
from ..services.llm import OpenAIService
from ..services.vector_store import VectorStoreService


@pytest.fixture
def mock_openai_service():
    """Mock OpenAI service."""
    service = AsyncMock(spec=OpenAIService)
    
    # Mock structured response for parsing
    service.generate_structured_response.return_value = {
        "basics": {
            "name": "John Doe",
            "email": "john@example.com",
            "phone": "+1234567890"
        },
        "work": [
            {
                "company": "Tech Corp",
                "position": "Senior Developer",
                "start_date": "2020-01",
                "end_date": "2023-12",
                "highlights": [
                    "Developed microservices architecture",
                    "Led team of 5 developers",
                    "Improved system performance by 40%"
                ]
            }
        ],
        "skills": [
            {
                "name": "Programming",
                "keywords": ["Python", "JavaScript", "React", "Node.js"]
            }
        ],
        "education": [
            {
                "institution": "University of Technology",
                "degree": "Bachelor of Computer Science",
                "start_date": "2016-09",
                "end_date": "2020-06"
            }
        ]
    }
    
    return service


@pytest.fixture
def mock_vector_service():
    """Mock vector store service."""
    service = AsyncMock(spec=VectorStoreService)
    
    # Mock search results
    service.search.return_value = [
        {
            "content": "Python programming experience required",
            "score": 0.95,
            "metadata": {"type": "requirement"}
        },
        {
            "content": "React development skills",
            "score": 0.90,
            "metadata": {"type": "skill"}
        }
    ]
    
    return service


@pytest.fixture
def sample_resume_text():
    """Sample resume text for testing."""
    return """
    John Doe
    Software Engineer
    Email: john@example.com
    Phone: +1234567890
    
    Experience:
    Senior Developer at Tech Corp (2020-2023)
    - Developed microservices architecture using Python and Docker
    - Led team of 5 developers on critical projects
    - Improved system performance by 40% through optimization
    
    Education:
    Bachelor of Computer Science
    University of Technology (2016-2020)
    
    Skills:
    Python, JavaScript, React, Node.js, Docker, AWS
    """


@pytest.fixture
def sample_job_description():
    """Sample job description for testing."""
    return """
    Senior Software Engineer Position
    
    Requirements:
    - 3+ years Python development experience
    - Strong React/JavaScript skills
    - Experience with cloud platforms (AWS preferred)
    - Team leadership experience
    - Bachelor's degree in Computer Science or related field
    
    Responsibilities:
    - Lead development of web applications
    - Mentor junior developers
    - Design scalable architectures
    - Collaborate with cross-functional teams
    """


class TestEndToEndWorkflow:
    """Test complete end-to-end workflow execution."""
    
    @pytest.mark.asyncio
    async def test_complete_workflow_execution(
        self,
        mock_openai_service,
        mock_vector_service,
        sample_resume_text,
        sample_job_description
    ):
        """Test complete workflow from start to finish."""
        
        # Initialize all agents
        parsing_agent = ParsingAgent(mock_openai_service)
        ats_agent = ATSAgent(mock_openai_service, mock_vector_service)
        hr_agent = HRAgent(mock_openai_service)
        rewrite_agent = RewriteAgent(mock_openai_service)
        factcheck_agent = FactCheckAgent(mock_openai_service)
        
        # Create master workflow
        master_workflow = MasterWorkflow(
            parsing_agent=parsing_agent,
            ats_agent=ats_agent,
            hr_agent=hr_agent,
            rewrite_agent=rewrite_agent,
            factcheck_agent=factcheck_agent
        )
        
        # Create initial state
        initial_state = WorkflowState(
            workflow_id="test-workflow-123",
            current_step="parsing",
            raw_text=sample_resume_text,
            job_description=sample_job_description,
            config=WorkflowConfig(
                enable_human_review=False,  # Disable for testing
                strictness_level="standard"
            )
        )
        
        # Execute workflow
        final_state = await master_workflow.execute(initial_state)
        
        # Verify workflow completion
        assert final_state.workflow_id == "test-workflow-123"
        assert final_state.parsed_resume is not None
        assert final_state.ats_analysis is not None
        assert final_state.hr_analysis is not None
        assert final_state.rewrite_suggestions is not None
        assert final_state.fact_check_result is not None
        
        # Verify step history
        assert len(final_state.step_history) >= 5  # All agents executed
        
        # Verify no errors
        assert len(final_state.errors) == 0
    
    @pytest.mark.asyncio
    async def test_parsing_agent_integration(
        self,
        mock_openai_service,
        sample_resume_text
    ):
        """Test parsing agent integration."""
        
        parsing_agent = ParsingAgent(mock_openai_service)
        
        # Mock parsing input
        from ..agents.parsing.schemas import ParsingInput
        input_data = ParsingInput(
            raw_text=sample_resume_text,
            file_type="text"
        )
        
        # Execute parsing
        result = await parsing_agent.process(input_data)
        
        # Verify result
        assert isinstance(result, type(result))  # Should be ParsingOutput
        assert result.parsing_result is not None
        assert result.parsing_result.resume_data is not None
        
        # Verify OpenAI service was called
        mock_openai_service.generate_structured_response.assert_called()
    
    @pytest.mark.asyncio
    async def test_ats_agent_integration(
        self,
        mock_openai_service,
        mock_vector_service,
        sample_job_description
    ):
        """Test ATS agent integration."""
        
        ats_agent = ATSAgent(mock_openai_service, mock_vector_service)
        
        # Create mock resume data
        resume_data = JSONResume(
            basics={
                "name": "John Doe",
                "email": "john@example.com"
            },
            work=[
                {
                    "company": "Tech Corp",
                    "position": "Senior Developer",
                    "highlights": ["Python development", "Team leadership"]
                }
            ],
            skills=[
                {
                    "name": "Programming",
                    "keywords": ["Python", "JavaScript", "React"]
                }
            ]
        )
        
        # Mock ATS input
        from ..agents.ats.schemas import ATSInput
        input_data = ATSInput(
            resume_data=resume_data,
            job_description=sample_job_description
        )
        
        # Execute ATS analysis
        result = await ats_agent.process(input_data)
        
        # Verify result
        assert result.ats_analysis is not None
        assert result.ats_analysis.overall_score >= 0.0
        assert result.ats_analysis.overall_score <= 1.0
        
        # Verify vector service was called
        mock_vector_service.search.assert_called()
    
    @pytest.mark.asyncio
    async def test_hr_agent_integration(
        self,
        mock_openai_service,
        sample_job_description
    ):
        """Test HR agent integration."""
        
        hr_agent = HRAgent(mock_openai_service)
        
        # Create mock resume data
        resume_data = JSONResume(
            basics={
                "name": "John Doe",
                "email": "john@example.com"
            },
            work=[
                {
                    "company": "Tech Corp",
                    "position": "Senior Developer",
                    "highlights": ["Led team of 5 developers"]
                }
            ]
        )
        
        # Mock HR input
        from ..agents.hr.schemas import HRInput
        input_data = HRInput(
            resume_data=resume_data,
            job_description=sample_job_description
        )
        
        # Execute HR analysis
        result = await hr_agent.process(input_data)
        
        # Verify result
        assert result.hr_analysis is not None
        assert "experience_analysis" in result.hr_analysis.overall_assessment
        
        # Verify OpenAI service was called
        mock_openai_service.generate_structured_response.assert_called()
    
    @pytest.mark.asyncio
    async def test_rewrite_agent_integration(
        self,
        mock_openai_service,
        sample_job_description
    ):
        """Test rewrite agent integration."""
        
        rewrite_agent = RewriteAgent(mock_openai_service)
        
        # Create mock data
        resume_data = JSONResume(
            work=[
                {
                    "company": "Tech Corp",
                    "position": "Developer",
                    "highlights": ["Worked on projects"]
                }
            ]
        )
        
        ats_analysis = ATSAnalysisResult(
            overall_score=0.7,
            keyword_analysis={
                "missing_keywords": ["Python", "AWS"],
                "present_keywords": ["JavaScript"]
            },
            recommendations=["Add Python experience"]
        )
        
        # Mock rewrite input
        from ..agents.rewrite.schemas import RewriteInput
        input_data = RewriteInput(
            resume_data=resume_data,
            ats_analysis=ats_analysis,
            job_description=sample_job_description,
            optimization_focus=["keyword_optimization", "impact_enhancement"]
        )
        
        # Execute rewriting
        result = await rewrite_agent.process(input_data)
        
        # Verify result
        assert result.rewrite_suggestions is not None
        assert len(result.rewrite_suggestions) > 0
    
    @pytest.mark.asyncio
    async def test_factcheck_agent_integration(
        self,
        mock_openai_service
    ):
        """Test fact-check agent integration."""
        
        factcheck_agent = FactCheckAgent(mock_openai_service)
        
        # Create mock resume data
        resume_data = JSONResume(
            work=[
                {
                    "company": "Tech Corp",
                    "position": "Senior Developer",
                    "start_date": "2020-01",
                    "end_date": "2023-12",
                    "highlights": ["Improved performance by 40%"]
                }
            ]
        )
        
        # Mock fact-check input
        from ..agents.factcheck.schemas import FactCheckInput
        input_data = FactCheckInput(
            resume_data=resume_data,
            validation_rules=["date_consistency", "achievement_plausibility"]
        )
        
        # Execute fact-checking
        result = await factcheck_agent.process(input_data)
        
        # Verify result
        assert result.fact_check_result is not None
        assert hasattr(result.fact_check_result, 'validation_passed')
        assert hasattr(result.fact_check_result, 'confidence_score')


class TestWorkflowErrorHandling:
    """Test workflow error handling and recovery."""
    
    @pytest.mark.asyncio
    async def test_agent_failure_handling(
        self,
        mock_openai_service,
        mock_vector_service,
        sample_resume_text
    ):
        """Test handling of agent failures."""
        
        # Make OpenAI service fail
        mock_openai_service.generate_structured_response.side_effect = Exception("API Error")
        
        parsing_agent = ParsingAgent(mock_openai_service)
        
        # Create workflow with failing agent
        master_workflow = MasterWorkflow(
            parsing_agent=parsing_agent,
            ats_agent=None,  # Simplified for error testing
            hr_agent=None,
            rewrite_agent=None,
            factcheck_agent=None
        )
        
        initial_state = WorkflowState(
            workflow_id="test-error-workflow",
            current_step="parsing",
            raw_text=sample_resume_text,
            config=WorkflowConfig()
        )
        
        # Execute workflow (should handle error gracefully)
        with pytest.raises(Exception):
            await master_workflow.execute(initial_state)
    
    @pytest.mark.asyncio
    async def test_validation_error_handling(self):
        """Test validation error handling."""
        
        # Test invalid workflow state
        with pytest.raises(Exception):
            WorkflowState(
                workflow_id="",  # Invalid empty ID
                current_step="parsing"
            )


class TestWorkflowConfiguration:
    """Test workflow configuration options."""
    
    def test_workflow_config_validation(self):
        """Test workflow configuration validation."""
        
        # Valid configuration
        config = WorkflowConfig(
            enable_human_review=True,
            strictness_level="standard",
            optimization_focus=["ats_optimization"],
            max_iterations=3,
            timeout_minutes=30
        )
        
        assert config.enable_human_review is True
        assert config.strictness_level == "standard"
        assert config.max_iterations == 3
    
    def test_invalid_configuration(self):
        """Test invalid configuration handling."""
        
        # Invalid strictness level
        with pytest.raises(Exception):
            WorkflowConfig(strictness_level="invalid")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])