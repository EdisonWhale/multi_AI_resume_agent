"""
Modern ParsingAgent using GPT-5 Responses API.

This agent replaces the old implementation with direct GPT-5 integration
for document parsing and structured content extraction.
"""

from datetime import datetime
from typing import Any, Dict, List

from ..core.logging import get_logger
from ..core.exceptions import AgentError
from ..services.openai_service import get_openai_service

logger = get_logger(__name__)


class ModernParsingAgent:
    """
    Modern document parsing agent using GPT-5 Responses API.
    
    Extracts and structures:
    - Job description requirements
    - Resume content sections
    - Skills and qualifications
    - Contact information
    - Work experience and education
    """
    
    def __init__(self):
        self.openai_service = get_openai_service()
        self.agent_type = "parsing"
        self.model = "gpt-5"  # Latest GPT model for parsing tasks
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process document content for structured extraction.
        
        Args:
            input_data: Dictionary containing:
                - document_content: Content to parse
                - document_type: Type (job_description, resume, etc.)
                - extraction_focus: Areas to focus on
                - attachments: List of MessageAttachment objects (optional)
                
        Returns:
            Dictionary with structured content extraction
        """
        try:
            content = input_data.get("document_content", "")
            doc_type = input_data.get("document_type", "unknown")
            focus = input_data.get("extraction_focus", ["all"])
            attachments = input_data.get("attachments", [])
            
            if not content:
                raise AgentError("Document content is required for parsing")
            
            # Create parsing schema based on document type
            if doc_type == "job_description":
                schema = self._create_job_description_schema()
                system_prompt = self._create_jd_system_prompt()
            elif doc_type == "resume":
                schema = self._create_resume_schema()
                system_prompt = self._create_resume_system_prompt()
            else:
                schema = self._create_general_schema()
                system_prompt = self._create_general_system_prompt()
            
            user_prompt = f"""Please parse and extract structured information from the following {doc_type}:

CONTENT TO PARSE:
{content}

EXTRACTION FOCUS: {', '.join(focus)}

Provide comprehensive structured extraction with all relevant details organized clearly."""
            
            # Call GPT-5 with structured output and file attachments
            response = await self.openai_service.create_response(
                model=self.model,
                input_messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "DocumentParsing", "schema": schema}
                },
                temperature=0.1,
                attachments=attachments  # Pass file attachments for OpenAI processing
            )
            
            # Extract structured output
            result = response.get("structured_output", {})
            
            # Add metadata
            result["metadata"] = {
                "agent_type": self.agent_type,
                "model_used": self.model,
                "document_type": doc_type,
                "extraction_focus": focus,
                "tokens_used": response.get("usage", {}).get("total_tokens", 0),
                "processing_time": datetime.now().isoformat(),
                "content_length": len(content)
            }
            
            # Create analysis summary for job descriptions
            if doc_type == "job_description":
                result["analysis"] = self._format_jd_analysis(result)
            
            logger.info(f"ParsingAgent processed {doc_type} successfully")
            return {"structured_content": result}
            
        except Exception as e:
            logger.error(f"ParsingAgent processing failed: {str(e)}")
            raise AgentError(f"Document parsing failed: {str(e)}")
    
    def _create_job_description_schema(self) -> Dict[str, Any]:
        """Create schema for job description parsing"""
        return {
            "type": "object",
            "properties": {
                "job_title": {"type": "string"},
                "company": {"type": "string"},
                "location": {"type": "string"},
                "employment_type": {"type": "string"},
                "experience_level": {"type": "string"},
                "salary_range": {"type": "string"},
                "required_skills": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "preferred_skills": {
                    "type": "array", 
                    "items": {"type": "string"}
                },
                "required_experience": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "education_requirements": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "key_responsibilities": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "company_benefits": {
                    "type": "array",
                    "items": {"type": "string"}
                },
                "keywords_extracted": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Important keywords for ATS optimization"
                }
            },
            "required": ["job_title", "required_skills", "key_responsibilities", "keywords_extracted"]
        }
    
    def _create_resume_schema(self) -> Dict[str, Any]:
        """Create schema for resume parsing"""
        return {
            "type": "object",
            "properties": {
                "contact_info": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "email": {"type": "string"},
                        "phone": {"type": "string"},
                        "location": {"type": "string"},
                        "linkedin": {"type": "string"}
                    }
                },
                "professional_summary": {"type": "string"},
                "work_experience": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "company": {"type": "string"},
                            "dates": {"type": "string"},
                            "responsibilities": {"type": "array", "items": {"type": "string"}}
                        }
                    }
                },
                "education": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "degree": {"type": "string"},
                            "institution": {"type": "string"},
                            "graduation_date": {"type": "string"}
                        }
                    }
                },
                "skills": {
                    "type": "object",
                    "properties": {
                        "technical_skills": {"type": "array", "items": {"type": "string"}},
                        "soft_skills": {"type": "array", "items": {"type": "string"}},
                        "certifications": {"type": "array", "items": {"type": "string"}}
                    }
                }
            }
        }
    
    def _create_general_schema(self) -> Dict[str, Any]:
        """Create general schema for unknown document types"""
        return {
            "type": "object",
            "properties": {
                "document_type": {"type": "string"},
                "key_sections": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "section_name": {"type": "string"},
                            "content": {"type": "string"},
                            "importance": {"type": "string"}
                        }
                    }
                },
                "extracted_entities": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "entity": {"type": "string"},
                            "type": {"type": "string"},
                            "context": {"type": "string"}
                        }
                    }
                }
            }
        }
    
    def _create_jd_system_prompt(self) -> str:
        """System prompt for job description parsing"""
        return """You are an expert job description analyzer with deep knowledge of:
- Recruiting and hiring practices
- Job requirement categorization
- Skills taxonomy and industry standards
- ATS keyword optimization
- Employment law and compliance

Your goal is to extract comprehensive, structured information from job descriptions that will enable effective resume optimization and candidate matching.

EXTRACTION PRINCIPLES:
1. Distinguish between required vs. preferred qualifications
2. Extract specific skills, technologies, and certifications
3. Identify key responsibilities and deliverables
4. Note experience level and education requirements
5. Capture important keywords for ATS optimization
6. Organize information clearly and accurately"""
    
    def _create_resume_system_prompt(self) -> str:
        """System prompt for resume parsing"""
        return """You are an expert resume parser with deep knowledge of:
- Resume structures and formats
- Professional experience categorization
- Skills and qualification extraction
- Contact information standards
- Education and certification parsing

Your goal is to extract comprehensive, structured information from resumes for optimization and analysis purposes.

EXTRACTION PRINCIPLES:
1. Accurately extract contact information
2. Parse work experience with dates and responsibilities
3. Categorize skills appropriately (technical vs soft skills)
4. Extract education and certifications
5. Identify professional summary or objective
6. Maintain accuracy and completeness"""
    
    def _create_general_system_prompt(self) -> str:
        """System prompt for general document parsing"""
        return """You are an expert document analyzer capable of parsing various types of professional documents.

Your goal is to extract structured information and identify key components regardless of document type.

EXTRACTION PRINCIPLES:
1. Identify document type and purpose
2. Extract key sections and their content
3. Identify important entities and information
4. Organize content logically
5. Maintain accuracy and completeness"""
    
    def _format_jd_analysis(self, parsed_data: Dict[str, Any]) -> str:
        """Format job description analysis"""
        
        job_title = parsed_data.get("job_title", "Unknown Position")
        company = parsed_data.get("company", "Unknown Company")
        required_skills = parsed_data.get("required_skills", [])
        preferred_skills = parsed_data.get("preferred_skills", [])
        responsibilities = parsed_data.get("key_responsibilities", [])
        keywords = parsed_data.get("keywords_extracted", [])
        
        analysis = f"""JOB DESCRIPTION ANALYSIS

POSITION: {job_title} at {company}

REQUIRED SKILLS ({len(required_skills)}):
{chr(10).join(f"• {skill}" for skill in required_skills[:10])}
{f"... and {len(required_skills) - 10} more" if len(required_skills) > 10 else ""}

PREFERRED SKILLS ({len(preferred_skills)}):
{chr(10).join(f"• {skill}" for skill in preferred_skills[:5])}
{f"... and {len(preferred_skills) - 5} more" if len(preferred_skills) > 5 else ""}

KEY RESPONSIBILITIES:
{chr(10).join(f"• {resp}" for resp in responsibilities[:5])}

IMPORTANT KEYWORDS FOR ATS:
{", ".join(keywords[:15])}

OPTIMIZATION RECOMMENDATIONS:
1. Ensure your resume includes the required skills mentioned above
2. Use the exact keywords and phrases from this job description
3. Highlight experience related to the key responsibilities
4. Match the language and terminology used in the posting"""
        
        return analysis


# Factory function
def create_parsing_agent() -> ModernParsingAgent:
    """Create a modern parsing agent instance"""
    return ModernParsingAgent()