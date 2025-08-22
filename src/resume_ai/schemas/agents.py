"""Agent-specific schema definitions."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from pydantic import BaseModel, Field


class AgentType(str, Enum):
    """Types of agents available in the system."""
    PARSING = "parsing"
    ATS = "ats" 
    HR = "hr"
    REWRITE = "rewrite"
    FACTCHECK = "factcheck"


class FileType(str, Enum):
    """Supported file types for parsing."""
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    PNG = "png"
    JPG = "jpg"
    JPEG = "jpeg"


class ExtractionMethod(str, Enum):
    """Document extraction methods."""
    TEXT = "text"
    OCR = "ocr"
    STRUCTURED = "structured"


class ParsingError(BaseModel):
    """Parsing error details."""
    
    type: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    line: Optional[int] = Field(None, description="Line number if applicable")
    section: Optional[str] = Field(None, description="Document section")


class DocumentStructure(BaseModel):
    """Document structure information."""
    
    page_count: int = Field(..., description="Number of pages")
    sections: List[str] = Field(..., description="Detected sections")
    coordinates: Dict[str, Any] = Field(default_factory=dict, description="Section coordinates")
    fonts: List[str] = Field(default_factory=list, description="Detected fonts")
    language: Optional[str] = Field(None, description="Detected language")


class ParsingResult(BaseModel):
    """Result from parsing agent."""
    
    success: bool = Field(..., description="Whether parsing was successful")
    file_type: FileType = Field(..., description="Type of file processed")
    extraction_method: ExtractionMethod = Field(..., description="Method used for extraction")
    
    # Extracted content
    raw_text: str = Field(..., description="Raw extracted text")
    structured_data: Dict[str, Any] = Field(..., description="Structured resume data")
    
    # Document metadata
    document_structure: Optional[DocumentStructure] = Field(None, description="Document structure")
    word_count: int = Field(..., description="Total word count")
    
    # Quality metrics
    confidence_score: float = Field(..., description="Parsing confidence (0-1)")
    ocr_confidence: Optional[float] = Field(None, description="OCR confidence if used")
    
    # Processing info
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    warnings: List[str] = Field(default_factory=list, description="Non-fatal warnings")
    errors: List[ParsingError] = Field(default_factory=list, description="Parsing errors")
    
    # Coordinate mapping for UI highlighting
    section_mapping: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Mapping between resume sections and document coordinates"
    )


class ATSScoreBreakdown(BaseModel):
    """Detailed ATS score breakdown."""
    
    keyword_coverage: float = Field(..., description="Keyword coverage score (0-100)")
    semantic_match: float = Field(..., description="Semantic similarity score (0-100)")
    impact_quantification: float = Field(..., description="Quantification score (0-100)")
    seniority_fit: float = Field(..., description="Seniority level fit (0-100)")
    hard_requirements: float = Field(..., description="Hard requirements score (0-100)")


class ATSGap(BaseModel):
    """Individual ATS gap."""
    
    type: str = Field(..., description="Gap type (keyword, skill, experience)")
    item: str = Field(..., description="Missing item")
    importance: str = Field(..., description="Importance level (high, medium, low)")
    suggestions: List[str] = Field(..., description="Improvement suggestions")
    evidence: List[str] = Field(default_factory=list, description="Supporting evidence")


class ATSEvidence(BaseModel):
    """Evidence for ATS scoring."""
    
    resume_spans: List[str] = Field(..., description="Matching resume text spans")
    job_spans: List[str] = Field(..., description="Matching job description spans")
    similarity_score: float = Field(..., description="Similarity score")
    keywords: List[str] = Field(..., description="Matched keywords")


class ATSReport(BaseModel):
    """Complete ATS analysis report."""
    
    overall_score: float = Field(..., description="Overall ATS score (0-100)")
    grade: str = Field(..., description="Letter grade (A+ to D)")
    
    # Detailed breakdown
    score_breakdown: ATSScoreBreakdown = Field(..., description="Score breakdown")
    score_weights: Dict[str, float] = Field(..., description="Weights used in calculation")
    
    # Gap analysis
    top_gaps: List[ATSGap] = Field(..., description="Top gaps to address")
    missing_keywords: List[str] = Field(..., description="Missing important keywords")
    missing_skills: List[str] = Field(..., description="Missing required skills")
    
    # Evidence
    keyword_matches: List[ATSEvidence] = Field(..., description="Keyword match evidence")
    semantic_matches: List[ATSEvidence] = Field(..., description="Semantic match evidence")
    
    # Recommendations
    priority_improvements: List[str] = Field(..., description="Priority improvement areas")
    estimated_score_increase: float = Field(..., description="Estimated score increase potential")
    
    # Analysis metadata
    job_requirements_count: int = Field(..., description="Number of job requirements analyzed")
    analysis_version: str = Field("1.0", description="Analysis algorithm version")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class HRIssue(BaseModel):
    """Individual HR issue or concern."""
    
    id: str = Field(..., description="Issue identifier")
    category: str = Field(..., description="Issue category")
    severity: str = Field(..., description="Severity level (high, medium, low)")
    title: str = Field(..., description="Issue title")
    description: str = Field(..., description="Detailed description")
    recommendation: str = Field(..., description="Improvement recommendation")
    example: Optional[str] = Field(None, description="Example improvement")
    affected_sections: List[str] = Field(..., description="Affected resume sections")


class HRStrength(BaseModel):
    """Identified resume strength."""
    
    category: str = Field(..., description="Strength category")
    description: str = Field(..., description="Strength description")
    supporting_evidence: List[str] = Field(..., description="Evidence for this strength")


class HRReview(BaseModel):
    """HR review and feedback."""
    
    overall_assessment: str = Field(..., description="Overall assessment summary")
    hire_likelihood: str = Field(..., description="Likelihood of hire (high, medium, low)")
    
    # Detailed feedback
    strengths: List[HRStrength] = Field(..., description="Identified strengths")
    issues: List[HRIssue] = Field(..., description="Issues and concerns")
    
    # Recommendations
    priority_fixes: List[str] = Field(..., description="Top 3 priority fixes")
    follow_up_questions: List[str] = Field(..., description="Questions for candidate")
    interview_talking_points: List[str] = Field(..., description="Potential interview topics")
    
    # Scoring
    technical_fit: float = Field(..., description="Technical fit score (0-10)")
    experience_level: str = Field(..., description="Assessed experience level")
    culture_fit_indicators: List[str] = Field(..., description="Culture fit indicators")
    
    # Review metadata
    reviewer_perspective: str = Field(..., description="HR reviewer perspective/focus")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RewriteVariant(BaseModel):
    """Single rewrite variant for a bullet point."""
    
    original_text: str = Field(..., description="Original bullet point text")
    rewritten_text: str = Field(..., description="Rewritten version")
    improvements: List[str] = Field(..., description="List of improvements made")
    added_keywords: List[str] = Field(..., description="Keywords added")
    quantification_added: bool = Field(..., description="Whether quantification was added")
    impact_score: float = Field(..., description="Expected impact score (0-10)")


class JSONPatchOperation(BaseModel):
    """JSON Patch operation."""
    
    op: str = Field(..., description="Operation type (replace, add, remove)")
    path: str = Field(..., description="JSON path")
    value: Any = Field(None, description="New value")
    from_path: Optional[str] = Field(None, description="Source path for move/copy")


class RewriteSuggestion(BaseModel):
    """Rewrite suggestions for resume content."""
    
    section_id: str = Field(..., description="Target section identifier")
    bullet_id: str = Field(..., description="Target bullet point identifier")
    
    # Variants
    variants: List[RewriteVariant] = Field(..., description="Rewrite variants")
    recommended_variant: int = Field(..., description="Index of recommended variant")
    
    # JSON Patch operations
    json_patches: List[JSONPatchOperation] = Field(..., description="JSON patch operations")
    
    # Rationale
    rationale: str = Field(..., description="Explanation for suggestions")
    target_keywords: List[str] = Field(..., description="Target keywords for optimization")
    ats_impact: str = Field(..., description="Expected ATS score impact")
    
    # Confidence and quality
    confidence_score: float = Field(..., description="Confidence in suggestions (0-1)")
    requires_user_confirmation: bool = Field(..., description="Whether user confirmation needed")
    
    # Metadata
    agent_reasoning: str = Field(..., description="Agent's reasoning process")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FactCheckFlag(BaseModel):
    """Individual fact-checking flag."""
    
    type: str = Field(..., description="Flag type (date_conflict, inconsistency, etc.)")
    severity: str = Field(..., description="Severity level")
    description: str = Field(..., description="Description of the issue")
    location: str = Field(..., description="Location in resume")
    evidence: List[str] = Field(..., description="Supporting evidence")
    suggestion: Optional[str] = Field(None, description="Suggested fix")


class ConsistencyCheck(BaseModel):
    """Consistency check result."""
    
    category: str = Field(..., description="Check category")
    passed: bool = Field(..., description="Whether check passed")
    details: str = Field(..., description="Check details")
    conflicts: List[str] = Field(default_factory=list, description="Any conflicts found")


class FactCheckResult(BaseModel):
    """Fact-checking and consistency analysis result."""
    
    overall_consistency: float = Field(..., description="Overall consistency score (0-1)")
    is_consistent: bool = Field(..., description="Whether resume is generally consistent")
    
    # Detailed checks
    consistency_checks: List[ConsistencyCheck] = Field(..., description="Individual consistency checks")
    fact_check_flags: List[FactCheckFlag] = Field(..., description="Potential factual issues")
    
    # Specific validations
    date_conflicts: List[str] = Field(default_factory=list, description="Date-related conflicts")
    technical_inconsistencies: List[str] = Field(default_factory=list, description="Technical inconsistencies")
    experience_gaps: List[str] = Field(default_factory=list, description="Experience timeline gaps")
    
    # Recommendations
    requires_user_verification: List[str] = Field(..., description="Items requiring user verification")
    auto_fixable_issues: List[str] = Field(..., description="Issues that can be auto-fixed")
    
    # Analysis metadata
    validation_rules_applied: List[str] = Field(..., description="Validation rules used")
    created_at: datetime = Field(default_factory=datetime.utcnow)