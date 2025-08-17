"""Parsing agent input/output schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from ...schemas.agents import (
    ParsingResult,
    FileType,
    ExtractionMethod,
    DocumentStructure,
    ParsingError
)
from ...schemas.resume import JSONResume


class ParsingInput(BaseModel):
    """Input schema for parsing agent."""
    
    file_id: str = Field(..., description="Unique file identifier")
    file_path: Optional[str] = Field(None, description="File path if available")
    file_content: Optional[bytes] = Field(None, description="Raw file content")
    file_type: Optional[FileType] = Field(None, description="File type hint")
    
    # Processing options
    enable_ocr: bool = Field(True, description="Enable OCR for image-based content")
    extract_coordinates: bool = Field(True, description="Extract position coordinates")
    language_hint: Optional[str] = Field("en", description="Language hint for processing")
    
    # Quality thresholds
    min_confidence: float = Field(0.7, description="Minimum confidence threshold")
    max_processing_time_ms: int = Field(30000, description="Maximum processing time")


class ParsingOutput(BaseModel):
    """Output schema for parsing agent."""
    
    # Core parsing result
    parsing_result: ParsingResult = Field(..., description="Detailed parsing result")
    
    # Extracted resume data
    resume_data: Optional[JSONResume] = Field(None, description="Structured resume data")
    
    # Processing metadata
    processing_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional processing metadata"
    )
    
    # Recommendations
    quality_score: float = Field(..., description="Overall quality score (0-1)")
    improvement_suggestions: List[str] = Field(
        default_factory=list,
        description="Suggestions for improving document quality"
    )