"""ATS agent input/output schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ...schemas.agents import ATSReport
from ...schemas.resume import JSONResume


class ATSInput(BaseModel):
    """Input schema for ATS matching agent."""
    
    # Resume data
    resume_data: JSONResume = Field(..., description="Structured resume data")
    raw_resume_text: Optional[str] = Field(None, description="Original resume text")
    
    # Job description
    job_description: str = Field(..., description="Target job description")
    job_title: Optional[str] = Field(None, description="Specific job title")
    company_name: Optional[str] = Field(None, description="Company name")
    
    # Analysis configuration
    focus_areas: List[str] = Field(
        default_factory=lambda: ["keywords", "skills", "experience", "requirements"],
        description="Areas to focus analysis on"
    )
    
    # Scoring weights
    keyword_weight: float = Field(0.35, description="Weight for keyword matching")
    semantic_weight: float = Field(0.30, description="Weight for semantic similarity")
    quantification_weight: float = Field(0.15, description="Weight for quantified achievements")
    seniority_weight: float = Field(0.10, description="Weight for seniority matching")
    requirements_weight: float = Field(0.10, description="Weight for hard requirements")
    
    # Thresholds
    min_keyword_score: float = Field(0.3, description="Minimum keyword score threshold")
    min_semantic_score: float = Field(0.4, description="Minimum semantic score threshold")


class ATSOutput(BaseModel):
    """Output schema for ATS matching agent."""
    
    # Core analysis result
    ats_report: ATSReport = Field(..., description="Detailed ATS analysis report")
    
    # Enhanced analysis
    keyword_analysis: Dict[str, Any] = Field(
        default_factory=dict,
        description="Detailed keyword analysis"
    )
    
    semantic_analysis: Dict[str, Any] = Field(
        default_factory=dict,
        description="Semantic similarity analysis"
    )
    
    gap_analysis: Dict[str, Any] = Field(
        default_factory=dict,
        description="Gap analysis with recommendations"
    )
    
    # Optimization recommendations
    optimization_priority: List[str] = Field(
        default_factory=list,
        description="Priority order for optimization"
    )
    
    estimated_improvement: Dict[str, float] = Field(
        default_factory=dict,
        description="Estimated score improvements by category"
    )