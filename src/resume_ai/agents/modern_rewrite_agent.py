"""
Modern RewriteAgent using GPT-5 Responses API.

This agent replaces the old implementation with direct GPT-5 integration
for resume bullet point optimization and content enhancement.
"""

from datetime import datetime
from typing import Any, Dict

from ..core.logging import get_logger
from ..core.exceptions import AgentError
from ..services.openai_service import get_openai_service

logger = get_logger(__name__)


class ModernRewriteAgent:
    """
    Modern resume rewrite agent using GPT-5 Responses API.
    
    Focuses on:
    - Bullet point optimization using STAR method
    - Quantification and impact enhancement
    - ATS-friendly formatting
    - Industry-specific language optimization
    """
    
    def __init__(self):
        self.openai_service = get_openai_service()
        self.agent_type = "rewrite"
        self.model = "gpt-5"  # Latest GPT model for rewriting tasks
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process resume content for optimization.
        
        Args:
            input_data: Dictionary containing:
                - resume_content: Current resume content
                - job_description: Target job description (optional)
                - optimization_focus: Focus area (bullets, skills, etc.)
                - user_preferences: User preferences and constraints
                
        Returns:
            Dictionary with optimized content and analysis
        """
        try:
            resume_content = input_data.get("resume_content", "")
            job_description = input_data.get("job_description", "")
            focus = input_data.get("optimization_focus", "bullets")
            preferences = input_data.get("user_preferences", "")
            
            if not resume_content:
                raise AgentError("Resume content is required for optimization")
            
            # Create optimization schema for structured output
            optimization_schema = {
                "type": "object",
                "properties": {
                    "optimized_content": {
                        "type": "string",
                        "description": "The optimized resume content"
                    },
                    "improvements": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "original": {"type": "string"},
                                "optimized": {"type": "string"},
                                "reason": {"type": "string"},
                                "improvement_type": {"type": "string"}
                            }
                        },
                        "description": "List of specific improvements made"
                    },
                    "ats_score": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "Estimated ATS compatibility score"
                    },
                    "key_enhancements": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Summary of key enhancements made"
                    }
                },
                "required": ["optimized_content", "improvements", "ats_score", "key_enhancements"]
            }
            
            # Create system prompt based on focus area
            system_prompt = self._create_system_prompt(focus, job_description, preferences)
            
            # Create user prompt with resume content
            user_prompt = f"""Please optimize the following resume content:

RESUME CONTENT:
{resume_content}

{f"TARGET JOB DESCRIPTION: {job_description}" if job_description else ""}

{f"USER PREFERENCES: {preferences}" if preferences else ""}

Focus on {focus} optimization. Provide structured output with the optimized content and detailed analysis."""
            
            # Call GPT-5 with structured output
            response = await self.openai_service.create_response(
                model=self.model,
                input_messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "ResumeOptimization", "schema": optimization_schema}
                },
                temperature=0.1
            )
            
            # Extract structured output
            result = response.get("structured_output", {})
            
            # Add metadata
            result["metadata"] = {
                "agent_type": self.agent_type,
                "model_used": self.model,
                "focus_area": focus,
                "tokens_used": response.get("usage", {}).get("total_tokens", 0),
                "processing_time": datetime.now(datetime.UTC).isoformat(),
                "has_job_description": bool(job_description)
            }
            
            logger.info(f"RewriteAgent processed content successfully. ATS Score: {result.get('ats_score', 'N/A')}")
            return result
            
        except Exception as e:
            logger.error(f"RewriteAgent processing failed: {str(e)}")
            raise AgentError(f"Resume optimization failed: {str(e)}")
    
    def _create_system_prompt(self, focus: str, job_description: str, preferences: str) -> str:
        """Create system prompt based on optimization focus"""
        
        base_prompt = """You are an expert resume optimization specialist with deep knowledge of:
- ATS (Applicant Tracking System) compatibility
- Modern resume best practices
- Industry-specific terminology and requirements
- STAR method for achievement descriptions
- Quantification and impact measurement
- Professional writing standards

Your goal is to enhance resume content while maintaining authenticity and accuracy."""
        
        if focus == "bullets":
            focus_guidance = """
FOCUS: Bullet Point Optimization

Apply these principles:
1. Use strong action verbs (Led, Implemented, Optimized, etc.)
2. Quantify achievements with numbers, percentages, timelines
3. Follow STAR method: Situation, Task, Action, Result
4. Ensure ATS compatibility with appropriate keywords
5. Remove weak language ("Responsible for", "Duties included")
6. Emphasize business impact and outcomes
7. Use parallel structure and consistent formatting
8. Optimize for the target job description if provided"""
        
        elif focus == "skills":
            focus_guidance = """
FOCUS: Skills Section Optimization

Apply these principles:
1. Prioritize skills mentioned in job description
2. Group skills logically (Technical, Leadership, etc.)
3. Use industry-standard terminology
4. Include relevant certifications and tools
5. Remove outdated or irrelevant skills
6. Ensure keyword density for ATS systems
7. Balance hard and soft skills appropriately"""
        
        elif focus == "experience":
            focus_guidance = """
FOCUS: Experience Section Optimization

Apply these principles:
1. Highlight progression and growth
2. Emphasize relevant experience for target role
3. Quantify all achievements with metrics
4. Use consistent date formatting
5. Optimize job titles for ATS recognition
6. Focus on results and business impact
7. Remove irrelevant or dated experience"""
        
        else:
            focus_guidance = """
FOCUS: Comprehensive Optimization

Apply these principles:
1. Overall structure and formatting consistency
2. ATS compatibility throughout
3. Professional language and tone
4. Strategic keyword placement
5. Achievement-focused content
6. Quantified results and impact
7. Industry-appropriate terminology"""
        
        return f"{base_prompt}\n\n{focus_guidance}"


# Factory function
def create_rewrite_agent() -> ModernRewriteAgent:
    """Create a modern rewrite agent instance"""
    return ModernRewriteAgent()