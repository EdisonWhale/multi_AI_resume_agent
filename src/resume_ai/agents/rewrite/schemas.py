"""Rewrite agent input/output schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ...schemas.agents import RewriteSuggestion
from ...schemas.resume import JSONResume


class RewriteInput(BaseModel):
    """Input schema for rewrite agent."""
    
    # Resume data
    resume_data: JSONResume = Field(..., description="Structured resume data")
    original_text: Optional[str] = Field(None, description="Original resume text")
    
    # Analysis context
    ats_report: Optional[Dict[str, Any]] = Field(None, description="ATS analysis results")
    hr_feedback: Optional[Dict[str, Any]] = Field(None, description="HR review feedback")
    
    # Target context
    job_description: Optional[str] = Field(None, description="Target job description")
    target_keywords: List[str] = Field(default_factory=list, description="Specific keywords to optimize for")
    target_role: Optional[str] = Field(None, description="Target role/position")
    
    # Rewrite configuration
    optimization_goals: List[str] = Field(
        default_factory=lambda: ["ats_optimization", "impact_enhancement", "clarity_improvement"],
        description="Primary optimization objectives"
    )
    
    creativity_level: float = Field(0.3, description="Creativity level for rewrites (0.0-1.0)")
    preserve_facts: bool = Field(True, description="Ensure factual accuracy is preserved")
    max_variants_per_item: int = Field(3, description="Maximum variants to generate per item")
    
    # Section priorities
    focus_sections: List[str] = Field(
        default_factory=lambda: ["work", "summary", "skills"],
        description="Sections to prioritize for rewriting"
    )
    
    # Quality thresholds
    min_improvement_score: float = Field(2.0, description="Minimum improvement score to suggest changes")
    require_user_approval: bool = Field(True, description="Require user approval for all changes")


class RewriteOutput(BaseModel):
    """Output schema for rewrite agent."""
    
    # Core rewrite suggestions
    suggestions: List[RewriteSuggestion] = Field(default_factory=list, description="All rewrite suggestions")
    
    # Enhanced analysis
    optimization_analysis: Dict[str, Any] = Field(
        default_factory=dict,
        description="Analysis of optimization opportunities"
    )
    
    impact_assessment: Dict[str, Any] = Field(
        default_factory=dict,
        description="Expected impact of suggested changes"
    )
    
    # Prioritization
    high_priority_suggestions: List[str] = Field(
        default_factory=list,
        description="IDs of high-priority suggestions"
    )
    
    quick_wins: List[str] = Field(
        default_factory=list,
        description="IDs of quick win suggestions"
    )
    
    # Summary
    rewrite_summary: Dict[str, Any] = Field(
        default_factory=dict,
        description="Summary of all suggested improvements"
    )