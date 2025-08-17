"""Resume parsing agent implementation."""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Type
from pathlib import Path

from ...core.logging import get_logger
from ...core.exceptions import AgentError, ExtractionError
from ...schemas.workflow import AgentType
from ...schemas.agents import (
    ParsingResult,
    FileType,
    ExtractionMethod,
    DocumentStructure,
    ParsingError
)
from ...schemas.resume import JSONResume, Basics, WorkExperience, Education, Skill
from ..base.agent import BaseAgent
from .schemas import ParsingInput, ParsingOutput
from .extractors import DocumentExtractor

logger = get_logger(__name__)


class ResumeStructureExtractor:
    """Extract structured resume data from text."""
    
    def __init__(self):
        self.section_mappings = {
            'contact': ['contact', 'personal', 'info'],
            'summary': ['summary', 'profile', 'objective'],
            'experience': ['experience', 'employment', 'work', 'career'],
            'education': ['education', 'academic', 'school', 'university'],
            'skills': ['skills', 'competencies', 'technologies'],
            'projects': ['projects', 'portfolio'],
            'awards': ['awards', 'honors', 'achievements'],
            'certifications': ['certifications', 'certificates'],
            'languages': ['languages'],
            'interests': ['interests', 'hobbies'],
            'references': ['references']
        }
    
    def extract_structured_data(
        self,
        raw_text: str,
        document_structure: DocumentStructure
    ) -> Dict[str, Any]:
        """Extract structured resume data from raw text."""
        try:
            # Split text into lines for processing
            lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
            
            # Initialize structured data
            structured_data = {
                'raw_sections': {},
                'extracted_entities': {},
                'parsing_confidence': {}
            }
            
            # Extract sections based on detected structure
            current_section = 'unknown'
            section_content = []
            
            for line in lines:
                # Check if this line is a section header
                detected_section = self._detect_section_header(line)
                
                if detected_section:
                    # Save previous section
                    if current_section != 'unknown' and section_content:
                        structured_data['raw_sections'][current_section] = '\n'.join(section_content)
                    
                    # Start new section
                    current_section = detected_section
                    section_content = []
                else:
                    section_content.append(line)
            
            # Save final section
            if current_section != 'unknown' and section_content:
                structured_data['raw_sections'][current_section] = '\n'.join(section_content)
            
            # Extract specific entities from sections
            structured_data['extracted_entities'] = self._extract_entities(
                structured_data['raw_sections']
            )
            
            # Calculate parsing confidence for each section
            structured_data['parsing_confidence'] = self._calculate_confidence(
                structured_data['raw_sections']
            )
            
            return structured_data
            
        except Exception as e:
            logger.error("Structured data extraction failed", error=str(e))
            return {
                'raw_sections': {'full_text': raw_text},
                'extracted_entities': {},
                'parsing_confidence': {'overall': 0.5}
            }
    
    def _detect_section_header(self, line: str) -> Optional[str]:
        """Detect if a line is a section header."""
        line_lower = line.lower().strip()
        
        # Skip very short or very long lines
        if len(line_lower) < 3 or len(line_lower) > 50:
            return None
        
        # Check against known section patterns
        for canonical_name, patterns in self.section_mappings.items():
            for pattern in patterns:
                if pattern in line_lower:
                    return canonical_name
        
        return None
    
    def _extract_entities(self, sections: Dict[str, str]) -> Dict[str, Any]:
        """Extract specific entities from sections."""
        entities = {}
        
        # Extract contact information
        if 'contact' in sections:
            entities['contact'] = self._extract_contact_info(sections['contact'])
        
        # Extract work experience
        if 'experience' in sections:
            entities['work_experience'] = self._extract_work_experience(sections['experience'])
        
        # Extract education
        if 'education' in sections:
            entities['education'] = self._extract_education(sections['education'])
        
        # Extract skills
        if 'skills' in sections:
            entities['skills'] = self._extract_skills(sections['skills'])
        
        return entities
    
    def _extract_contact_info(self, contact_text: str) -> Dict[str, str]:
        """Extract contact information."""
        import re
        
        contact_info = {}
        
        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, contact_text)
        if emails:
            contact_info['email'] = emails[0]
        
        # Phone pattern
        phone_pattern = r'(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})'
        phones = re.findall(phone_pattern, contact_text)
        if phones:
            contact_info['phone'] = phones[0]
        
        # Extract name (first non-empty line that's not email/phone)
        lines = [line.strip() for line in contact_text.split('\n') if line.strip()]
        for line in lines:
            if '@' not in line and not re.search(phone_pattern, line):
                if len(line) > 3 and len(line) < 50:
                    contact_info['name'] = line
                    break
        
        return contact_info
    
    def _extract_work_experience(self, experience_text: str) -> List[Dict[str, str]]:
        """Extract work experience entries."""
        experiences = []
        
        # Split by common separators
        entries = []
        current_entry = []
        
        lines = [line.strip() for line in experience_text.split('\n') if line.strip()]
        
        for line in lines:
            # Check if this might be a new job entry (contains company indicators)
            if any(indicator in line.lower() for indicator in ['inc', 'llc', 'corp', 'company', 'technologies']):
                if current_entry:
                    entries.append('\n'.join(current_entry))
                    current_entry = []
            
            current_entry.append(line)
        
        # Add final entry
        if current_entry:
            entries.append('\n'.join(current_entry))
        
        # Process each entry
        for entry in entries:
            if len(entry.strip()) > 20:  # Minimum meaningful length
                exp_data = {
                    'raw_text': entry,
                    'position': '',
                    'company': '',
                    'duration': '',
                    'highlights': []
                }
                
                entry_lines = [line.strip() for line in entry.split('\n') if line.strip()]
                
                if entry_lines:
                    # First line often contains position/company
                    exp_data['position'] = entry_lines[0]
                    
                    # Look for bullet points or achievements
                    for line in entry_lines[1:]:
                        if line.startswith('•') or line.startswith('-') or line.startswith('*'):
                            exp_data['highlights'].append(line.lstrip('•-* '))
                
                experiences.append(exp_data)
        
        return experiences
    
    def _extract_education(self, education_text: str) -> List[Dict[str, str]]:
        """Extract education entries."""
        education_entries = []
        
        lines = [line.strip() for line in education_text.split('\n') if line.strip()]
        
        # Group lines into education entries
        current_entry = []
        
        for line in lines:
            # Check if this might be a new education entry
            if any(keyword in line.lower() for keyword in ['university', 'college', 'school', 'institute', 'bachelor', 'master', 'phd']):
                if current_entry:
                    education_entries.append('\n'.join(current_entry))
                    current_entry = []
            
            current_entry.append(line)
        
        # Add final entry
        if current_entry:
            education_entries.append('\n'.join(current_entry))
        
        # Process entries
        processed_entries = []
        for entry in education_entries:
            if len(entry.strip()) > 10:
                edu_data = {
                    'raw_text': entry,
                    'institution': '',
                    'degree': '',
                    'field': ''
                }
                
                entry_lines = [line.strip() for line in entry.split('\n') if line.strip()]
                if entry_lines:
                    edu_data['institution'] = entry_lines[0]
                    if len(entry_lines) > 1:
                        edu_data['degree'] = entry_lines[1]
                
                processed_entries.append(edu_data)
        
        return processed_entries
    
    def _extract_skills(self, skills_text: str) -> List[str]:
        """Extract skills list."""
        skills = []
        
        # Split by common separators
        separators = [',', '•', '-', '*', '\n', '|']
        
        skill_candidates = [skills_text]
        
        for separator in separators:
            new_candidates = []
            for candidate in skill_candidates:
                new_candidates.extend([s.strip() for s in candidate.split(separator)])
            skill_candidates = new_candidates
        
        # Filter and clean skills
        for skill in skill_candidates:
            skill = skill.strip().strip('•-* ')
            if len(skill) > 1 and len(skill) < 50:
                skills.append(skill)
        
        return skills[:20]  # Limit to reasonable number
    
    def _calculate_confidence(self, sections: Dict[str, str]) -> Dict[str, float]:
        """Calculate parsing confidence for sections."""
        confidence = {}
        
        for section_name, content in sections.items():
            # Base confidence on content length and structure
            content_length = len(content.strip())
            
            if content_length == 0:
                confidence[section_name] = 0.0
            elif content_length < 20:
                confidence[section_name] = 0.3
            elif content_length < 100:
                confidence[section_name] = 0.6
            else:
                confidence[section_name] = 0.8
            
            # Boost confidence if we found structured data
            if section_name in ['contact', 'experience', 'education', 'skills']:
                lines = content.split('\n')
                structured_lines = sum(1 for line in lines if line.strip().startswith(('•', '-', '*')))
                
                if structured_lines > 0:
                    confidence[section_name] = min(1.0, confidence[section_name] + 0.2)
        
        # Calculate overall confidence
        if confidence:
            confidence['overall'] = sum(confidence.values()) / len(confidence)
        else:
            confidence['overall'] = 0.5
        
        return confidence


class ParsingAgent(BaseAgent[ParsingInput, ParsingOutput]):
    """Agent for parsing resume documents and extracting structured data."""
    
    def __init__(self, **kwargs):
        super().__init__(
            agent_type=AgentType.PARSING,
            model=kwargs.get('model', 'gpt-4o'),
            temperature=0.1,  # Low temperature for consistent parsing
            max_tokens=3000,  # Higher token limit for detailed parsing
            timeout_seconds=60  # Longer timeout for file processing
        )
        
        # Initialize extractors
        self.document_extractor = DocumentExtractor(
            enable_ocr=True,
            language="eng"
        )
        
        self.structure_extractor = ResumeStructureExtractor()
        
        logger.info("Parsing agent initialized")
    
    @property
    def input_schema(self) -> Type[ParsingInput]:
        return ParsingInput
    
    @property
    def output_schema(self) -> Type[ParsingOutput]:
        return ParsingOutput
    
    async def _execute_core_logic(self, input_data: ParsingInput) -> ParsingOutput:
        """Core parsing logic implementation."""
        start_time = time.time()
        
        try:
            # Extract document content
            raw_text, document_structure, extraction_method = await self._extract_document(input_data)
            
            # Extract structured data
            structured_data = self.structure_extractor.extract_structured_data(
                raw_text, document_structure
            )
            
            # Convert to JSON Resume format using LLM
            resume_data = await self._convert_to_json_resume(
                raw_text, structured_data, input_data
            )
            
            # Calculate processing metrics
            processing_time_ms = int((time.time() - start_time) * 1000)
            word_count = len(raw_text.split())
            
            # Calculate overall confidence
            confidence_scores = structured_data.get('parsing_confidence', {})
            overall_confidence = confidence_scores.get('overall', 0.7)
            
            # Generate improvement suggestions
            improvement_suggestions = self._generate_improvement_suggestions(
                document_structure, structured_data, overall_confidence
            )
            
            # Build parsing result
            parsing_result = ParsingResult(
                success=True,
                file_type=input_data.file_type or FileType.PDF,
                extraction_method=extraction_method,
                raw_text=raw_text,
                structured_data=structured_data,
                document_structure=document_structure,
                word_count=word_count,
                confidence_score=overall_confidence,
                processing_time_ms=processing_time_ms,
                warnings=self._generate_warnings(structured_data, overall_confidence),
                errors=[],
                section_mapping={}  # TODO: Implement coordinate mapping
            )
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(
                parsing_result, resume_data, overall_confidence
            )
            
            logger.info(
                "Parsing completed successfully",
                file_id=input_data.file_id,
                word_count=word_count,
                confidence=overall_confidence,
                quality_score=quality_score,
                processing_time_ms=processing_time_ms
            )
            
            return ParsingOutput(
                parsing_result=parsing_result,
                resume_data=resume_data,
                processing_metadata={
                    'extraction_method': extraction_method.value,
                    'processing_time_ms': processing_time_ms,
                    'word_count': word_count,
                    'sections_detected': len(structured_data.get('raw_sections', {}))
                },
                quality_score=quality_score,
                improvement_suggestions=improvement_suggestions
            )
            
        except Exception as e:
            # Create failed parsing result
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            parsing_result = ParsingResult(
                success=False,
                file_type=input_data.file_type or FileType.PDF,
                extraction_method=ExtractionMethod.TEXT,
                raw_text="",
                structured_data={},
                document_structure=DocumentStructure(
                    page_count=0,
                    sections=[],
                    coordinates={},
                    fonts=[],
                    language="en"
                ),
                word_count=0,
                confidence_score=0.0,
                processing_time_ms=processing_time_ms,
                warnings=[],
                errors=[ParsingError(
                    type="extraction_error",
                    message=str(e),
                    section="document"
                )],
                section_mapping={}
            )
            
            logger.error(
                "Parsing failed",
                file_id=input_data.file_id,
                error=str(e),
                processing_time_ms=processing_time_ms
            )
            
            return ParsingOutput(
                parsing_result=parsing_result,
                resume_data=None,
                processing_metadata={
                    'error': str(e),
                    'processing_time_ms': processing_time_ms
                },
                quality_score=0.0,
                improvement_suggestions=[
                    "Document parsing failed. Please ensure the file is not corrupted.",
                    "Try converting to a different format (PDF, DOCX, or plain text).",
                    "Check if the document contains readable text content."
                ]
            )
    
    async def _extract_document(
        self, 
        input_data: ParsingInput
    ) -> tuple[str, DocumentStructure, ExtractionMethod]:
        """Extract document content."""
        try:
            if input_data.file_content:
                # Extract from bytes
                return self.document_extractor.extract_from_bytes(
                    input_data.file_content,
                    input_data.file_type or FileType.PDF
                )
            elif input_data.file_path:
                # Extract from file path
                return self.document_extractor.extract_from_file(
                    input_data.file_path,
                    input_data.file_type
                )
            else:
                # TODO: Load from file service using file_id
                raise ExtractionError("No file content or path provided")
                
        except Exception as e:
            logger.error("Document extraction failed", error=str(e))
            raise AgentError(f"Document extraction failed: {str(e)}") from e
    
    async def _convert_to_json_resume(
        self,
        raw_text: str,
        structured_data: Dict[str, Any],
        input_data: ParsingInput
    ) -> Optional[JSONResume]:
        """Convert extracted data to JSON Resume format using LLM."""
        try:
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt_for_conversion(
                raw_text, structured_data
            )
            
            # Make LLM call for structured conversion
            resume_json = await self._make_llm_call(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=JSONResume,
                max_tokens=4000  # Higher limit for full resume
            )
            
            return resume_json
            
        except Exception as e:
            logger.error("JSON Resume conversion failed", error=str(e))
            # Return None if conversion fails - parsing can still succeed
            return None
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for resume parsing."""
        return """You are a professional resume parsing agent. Your task is to convert raw resume text and extracted structured data into a standardized JSON Resume format.

Key responsibilities:
1. Extract and structure all relevant information accurately
2. Maintain consistency and completeness 
3. Generate unique IDs for each entry
4. Preserve original content meaning
5. Fill in reasonable defaults for missing fields

Guidelines:
- Use ISO 8601 date formats (YYYY-MM-DD) where possible
- Extract quantifiable achievements and metrics
- Maintain professional language and formatting
- Generate meaningful summaries from bullet points
- Ensure all required fields are populated

Output must be valid JSON Resume schema."""
    
    def _build_user_prompt(self, input_data: ParsingInput) -> str:
        """Build user prompt for parsing."""
        return f"Parse the resume document with ID: {input_data.file_id}"
    
    def _build_user_prompt_for_conversion(
        self,
        raw_text: str,
        structured_data: Dict[str, Any]
    ) -> str:
        """Build user prompt for JSON Resume conversion."""
        return f"""Convert the following resume information to JSON Resume format:

RAW TEXT:
{raw_text[:3000]}  # Truncate for token limits

STRUCTURED DATA:
{json.dumps(structured_data, indent=2)[:2000]}

Requirements:
1. Create a complete JSONResume object
2. Generate unique IDs for all array items
3. Extract contact information, work experience, education, skills
4. Use proper date formatting
5. Include quantified achievements where available
6. Maintain professional language"""
    
    def _generate_warnings(
        self,
        structured_data: Dict[str, Any],
        confidence: float
    ) -> List[str]:
        """Generate warnings based on parsing results."""
        warnings = []
        
        if confidence < 0.7:
            warnings.append("Low parsing confidence - manual review recommended")
        
        raw_sections = structured_data.get('raw_sections', {})
        
        if 'contact' not in raw_sections:
            warnings.append("No contact information section detected")
        
        if 'experience' not in raw_sections:
            warnings.append("No work experience section detected")
        
        if 'education' not in raw_sections:
            warnings.append("No education section detected")
        
        return warnings
    
    def _generate_improvement_suggestions(
        self,
        document_structure: DocumentStructure,
        structured_data: Dict[str, Any],
        confidence: float
    ) -> List[str]:
        """Generate suggestions for improving document quality."""
        suggestions = []
        
        if confidence < 0.8:
            suggestions.append("Consider using a cleaner document format for better parsing accuracy")
        
        if document_structure.page_count > 2:
            suggestions.append("Consider condensing resume to 1-2 pages for better readability")
        
        raw_sections = structured_data.get('raw_sections', {})
        
        if len(raw_sections) < 4:
            suggestions.append("Add more resume sections (skills, projects, certifications)")
        
        # Check for quantified achievements
        experience_text = raw_sections.get('experience', '')
        if experience_text and not any(char.isdigit() for char in experience_text):
            suggestions.append("Add quantified achievements and metrics to work experience")
        
        return suggestions
    
    def _calculate_quality_score(
        self,
        parsing_result: ParsingResult,
        resume_data: Optional[JSONResume],
        confidence: float
    ) -> float:
        """Calculate overall quality score."""
        score = confidence  # Start with parsing confidence
        
        # Boost score if JSON Resume conversion was successful
        if resume_data:
            score += 0.1
            
            # Check completeness
            if resume_data.basics and resume_data.basics.name:
                score += 0.05
            
            if resume_data.work and len(resume_data.work) > 0:
                score += 0.1
            
            if resume_data.education and len(resume_data.education) > 0:
                score += 0.05
            
            if resume_data.skills and len(resume_data.skills) > 0:
                score += 0.05
        
        # Penalize for errors and warnings
        score -= len(parsing_result.errors) * 0.1
        score -= len(parsing_result.warnings) * 0.05
        
        return max(0.0, min(1.0, score))