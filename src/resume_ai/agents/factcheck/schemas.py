"""Fact-check agent input/output schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ...schemas.agents import FactCheckResult
from ...schemas.resume import JSONResume


class FactCheckInput(BaseModel):
    """Input schema for fact-check agent."""
    
    # Resume data
    resume_data: JSONResume = Field(..., description="Structured resume data")
    original_text: Optional[str] = Field(None, description="Original resume text")
    
    # Change context
    proposed_changes: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Proposed changes from rewrite agent"
    )
    
    rewrite_suggestions: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Rewrite suggestions to validate"
    )
    
    # Validation configuration
    validation_rules: List[str] = Field(
        default_factory=lambda: [
            "date_consistency", "employment_overlap", "skill_validation",
            "achievement_plausibility", "title_progression", "education_timeline"
        ],
        description="Validation rules to apply"
    )
    
    strictness_level: str = Field(
        "standard",
        description="Validation strictness (lenient, standard, strict)"
    )
    
    # External validation
    enable_external_validation: bool = Field(
        False,
        description="Enable external fact-checking (when available)"
    )
    
    # Context for validation
    industry_context: Optional[str] = Field(None, description="Industry context for validation")
    job_level: Optional[str] = Field(None, description="Expected job level for context")


class FactCheckOutput(BaseModel):
    """Output schema for fact-check agent."""
    
    # Core fact-check result
    fact_check_result: FactCheckResult = Field(..., description="Detailed fact-check results")
    
    # Enhanced validation
    validation_summary: Dict[str, Any] = Field(
        default_factory=dict,
        description="Summary of all validation results"
    )
    
    risk_assessment: Dict[str, Any] = Field(
        default_factory=dict,
        description="Risk assessment of identified issues"
    )
    
    # Change validation
    change_validation: Dict[str, Any] = Field(
        default_factory=dict,
        description="Validation results for proposed changes"
    )
    
    # Recommendations
    validation_recommendations: List[str] = Field(
        default_factory=list,
        description="Recommendations for addressing issues"
    )