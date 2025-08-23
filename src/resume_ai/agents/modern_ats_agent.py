"""
Modern ATSAgent using GPT-5 Responses API.

This agent replaces the old implementation with direct GPT-5 integration
for ATS compatibility analysis and job matching.
"""

from datetime import datetime
from typing import Any, Dict

from ..core.logging import get_logger
from ..core.exceptions import AgentError
from ..services.openai_service import get_openai_service

logger = get_logger(__name__)


class ModernATSAgent:
    """
    Modern ATS analysis agent using GPT-5 Responses API.
    
    Analyzes:
    - Keyword matching and density
    - ATS compatibility score
    - Missing keywords and skills
    - Formatting and structure issues
    - Optimization recommendations
    """
    
    def __init__(self):
        self.openai_service = get_openai_service()
        self.agent_type = "ats"
        self.model = "gpt-5"  # Latest GPT model for analysis tasks
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process resume and job description for ATS analysis.
        
        Args:
            input_data: Dictionary containing:
                - resume_content: Resume content to analyze
                - job_description: Job description to match against
                - analysis_type: Type of analysis (compatibility, gaps, etc.)
                
        Returns:
            Dictionary with ATS analysis results
        """
        try:
            resume_content = input_data.get("resume_content", "")
            job_description = input_data.get("job_description", "")
            analysis_type = input_data.get("analysis_type", "compatibility")
            
            if not resume_content:
                raise AgentError("Resume content is required for ATS analysis")
            if not job_description:
                raise AgentError("Job description is required for ATS analysis")
            
            # Create ATS analysis schema for structured output
            ats_schema = {
                "type": "object",
                "properties": {
                    "overall_score": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "Overall ATS compatibility score"
                    },
                    "keyword_analysis": {
                        "type": "object",
                        "properties": {
                            "matched_keywords": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Keywords found in both resume and job description"
                            },
                            "missing_keywords": {
                                "type": "array", 
                                "items": {"type": "string"},
                                "description": "Important keywords missing from resume"
                            },
                            "keyword_density": {
                                "type": "number",
                                "description": "Percentage of job keywords found in resume"
                            }
                        }
                    },
                    "skills_gap": {
                        "type": "object",
                        "properties": {
                            "matched_skills": {"type": "array", "items": {"type": "string"}},
                            "missing_skills": {"type": "array", "items": {"type": "string"}},
                            "skill_match_percentage": {"type": "number"}
                        }
                    },
                    "formatting_issues": {
                        "type": "array",
                        "items": {
                            "type": "object", 
                            "properties": {
                                "issue": {"type": "string"},
                                "severity": {"type": "string"},
                                "recommendation": {"type": "string"}
                            }
                        }
                    },
                    "recommendations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "category": {"type": "string"},
                                "priority": {"type": "string"},
                                "action": {"type": "string"},
                                "expected_impact": {"type": "string"}
                            }
                        }
                    },
                    "ats_friendly_score": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 100,
                        "description": "Technical ATS parsing compatibility score"
                    }
                },
                "required": ["overall_score", "keyword_analysis", "skills_gap", "recommendations", "ats_friendly_score"]
            }
            
            # Create system prompt for ATS analysis
            system_prompt = """You are an expert ATS (Applicant Tracking System) analyzer with deep knowledge of:
- How ATS systems parse and score resumes
- Keyword extraction and matching algorithms
- Industry-standard ATS compatibility requirements
- Resume formatting best practices for ATS systems
- Skills gap analysis methodologies
- Modern hiring and recruiting practices

Your goal is to provide comprehensive ATS compatibility analysis and actionable optimization recommendations.

ANALYSIS APPROACH:
1. Extract key requirements, skills, and keywords from the job description
2. Analyze resume content for keyword matches and density
3. Identify skills gaps and missing qualifications
4. Evaluate formatting and structure for ATS compatibility
5. Provide prioritized recommendations for improvement
6. Calculate accurate compatibility scores based on industry standards"""
            
            user_prompt = f"""Please analyze the following resume against the job description for ATS compatibility:

JOB DESCRIPTION:
{job_description}

RESUME CONTENT:
{resume_content}

Provide a comprehensive ATS analysis with:
1. Overall compatibility score (0-100)
2. Detailed keyword matching analysis
3. Skills gap identification
4. Formatting issues assessment
5. Prioritized optimization recommendations
6. Technical ATS parsing compatibility score

Focus on practical, actionable insights that will improve the candidate's chances of passing ATS screening."""
            
            # Call GPT-5 with structured output using Responses API pattern
            response = await self.openai_service.create_response(
                model=self.model,
                input_messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={
                    "type": "json_schema", 
                    "json_schema": {"name": "ATSAnalysis", "schema": ats_schema}
                },
                temperature=0.1
            )
            
            # Extract structured output
            result = response.get("structured_output", {})
            
            # Add metadata
            result["metadata"] = {
                "agent_type": self.agent_type,
                "model_used": self.model,
                "analysis_type": analysis_type,
                "tokens_used": response.get("usage", {}).get("total_tokens", 0),
                "processing_time": datetime.now(datetime.UTC).isoformat(),
                "job_description_length": len(job_description),
                "resume_length": len(resume_content)
            }
            
            # Generate formatted report
            result["analysis_report"] = self._format_analysis_report(result)
            
            score = result.get("overall_score", 0)
            logger.info(f"ATSAgent completed analysis. Overall Score: {score}/100")
            return result
            
        except Exception as e:
            logger.error(f"ATSAgent processing failed: {str(e)}")
            raise AgentError(f"ATS analysis failed: {str(e)}")
    
    def _format_analysis_report(self, analysis: Dict[str, Any]) -> str:
        """Format analysis results into a readable report"""
        
        overall_score = analysis.get("overall_score", 0)
        keyword_analysis = analysis.get("keyword_analysis", {})
        skills_gap = analysis.get("skills_gap", {})
        recommendations = analysis.get("recommendations", [])
        ats_score = analysis.get("ats_friendly_score", 0)
        
        report = f"""ATS COMPATIBILITY ANALYSIS REPORT

OVERALL SCORE: {overall_score}/100
ATS PARSING SCORE: {ats_score}/100

KEYWORD ANALYSIS:
✓ Matched Keywords: {len(keyword_analysis.get('matched_keywords', []))} keywords found
✗ Missing Keywords: {len(keyword_analysis.get('missing_keywords', []))} keywords missing
📊 Keyword Density: {keyword_analysis.get('keyword_density', 0):.1f}%

Top Missing Keywords: {', '.join(keyword_analysis.get('missing_keywords', [])[:5])}

SKILLS ANALYSIS:
✓ Matched Skills: {len(skills_gap.get('matched_skills', []))} skills found
✗ Missing Skills: {len(skills_gap.get('missing_skills', []))} skills missing  
📊 Skills Match: {skills_gap.get('skill_match_percentage', 0):.1f}%

PRIORITY RECOMMENDATIONS:
"""
        
        # Add top recommendations
        high_priority_recs = [r for r in recommendations if r.get('priority') == 'high'][:3]
        for i, rec in enumerate(high_priority_recs, 1):
            report += f"{i}. {rec.get('action', 'No action specified')}\n"
            report += f"   Impact: {rec.get('expected_impact', 'Not specified')}\n\n"
        
        if overall_score >= 80:
            report += "🎯 EXCELLENT: Your resume is highly ATS-compatible!"
        elif overall_score >= 60:
            report += "✅ GOOD: Your resume should pass most ATS systems with minor improvements."
        elif overall_score >= 40:
            report += "⚠️ NEEDS IMPROVEMENT: Significant optimization needed for ATS compatibility."
        else:
            report += "❌ CRITICAL: Major changes required to pass ATS screening."
            
        return report


# Factory function
def create_ats_agent() -> ModernATSAgent:
    """Create a modern ATS agent instance"""
    return ModernATSAgent()