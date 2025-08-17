"""HR agent input/output schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ...schemas.agents import HRReview
from ...schemas.resume import JSONResume


class HRInput(BaseModel):
    """Input schema for HR review agent."""
    
    # Resume data
    resume_data: JSONResume = Field(..., description="Structured resume data")
    raw_resume_text: Optional[str] = Field(None, description="Original resume text")
    
    # Job context
    job_description: Optional[str] = Field(None, description="Target job description")
    job_title: Optional[str] = Field(None, description="Specific job title")
    company_culture: Optional[str] = Field(None, description="Company culture description")
    team_context: Optional[str] = Field(None, description="Team and role context")
    
    # Previous analysis results
    ats_report: Optional[Dict[str, Any]] = Field(None, description="ATS analysis results")
    parsing_confidence: Optional[float] = Field(None, description="Resume parsing confidence")
    
    # Review configuration
    review_focus: List[str] = Field(
        default_factory=lambda: ["technical_fit", "experience_relevance", "communication", "culture_fit"],
        description="Areas to focus HR review on"
    )
    
    detail_level: str = Field("standard", description="Review detail level (brief, standard, detailed)")
    include_interview_prep: bool = Field(True, description="Include interview preparation insights")
    
    # Evaluation criteria weights
    technical_weight: float = Field(0.4, description="Weight for technical evaluation")
    experience_weight: float = Field(0.3, description="Weight for experience evaluation")
    communication_weight: float = Field(0.2, description="Weight for communication skills")
    culture_weight: float = Field(0.1, description="Weight for culture fit indicators")


class HROutput(BaseModel):
    """Output schema for HR review agent."""
    
    # Core HR review result
    hr_review: HRReview = Field(..., description="Detailed HR review")
    
    # Enhanced analysis
    candidate_profile: Dict[str, Any] = Field(
        default_factory=dict,
        description="Comprehensive candidate profile"
    )
    
    hiring_recommendation: Dict[str, Any] = Field(
        default_factory=dict,
        description="Detailed hiring recommendation"
    )
    
    interview_strategy: Dict[str, Any] = Field(
        default_factory=dict,
        description="Interview strategy and preparation"
    )
    
    # Risk assessment
    red_flags: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Potential concerns or red flags"
    )
    
    # Onboarding insights
    onboarding_recommendations: List[str] = Field(
        default_factory=list,
        description="Recommendations for successful onboarding"
    )