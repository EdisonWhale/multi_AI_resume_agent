"""
Modern HRAgent using GPT-5 Responses API.

This agent replaces the old implementation with direct GPT-5 integration
for professional HR evaluation and resume critique.
"""

from datetime import datetime
from typing import Any, Dict

from ..core.logging import get_logger
from ..core.exceptions import AgentError
from ..services.openai_service import get_openai_service

logger = get_logger(__name__)


class ModernHRAgent:
    """
    Modern HR evaluation agent using GPT-5 Responses API.
    
    Provides:
    - Professional resume critique
    - Hiring manager perspective
    - Industry-specific feedback
    - Interview readiness assessment
    - Cultural fit evaluation
    """
    
    def __init__(self):
        self.openai_service = get_openai_service()
        self.agent_type = "hr"
        self.model = "gpt-5"  # Latest GPT model for evaluation tasks
        
    async def process(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process resume content for HR evaluation.
        
        Args:
            input_data: Dictionary containing:
                - resume_content: Resume content to evaluate
                - evaluation_focus: Focus areas for evaluation
                - critique_depth: Level of detail (basic, comprehensive)
                - target_role: Target role context (optional)
                
        Returns:
            Dictionary with HR evaluation and recommendations
        """
        try:
            resume_content = input_data.get("resume_content", "")
            focus = input_data.get("evaluation_focus", "all")
            depth = input_data.get("critique_depth", "comprehensive")
            target_role = input_data.get("target_role", "")
            
            if not resume_content:
                raise AgentError("Resume content is required for HR evaluation")
            
            # Create HR evaluation schema for structured output
            hr_schema = {
                "type": "object",
                "properties": {
                    "overall_assessment": {
                        "type": "object",
                        "properties": {
                            "overall_score": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 100,
                                "description": "Overall resume quality score"
                            },
                            "key_strengths": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Top 3-5 strengths of the resume"
                            },
                            "main_concerns": {
                                "type": "array", 
                                "items": {"type": "string"},
                                "description": "Top 3-5 areas of concern"
                            },
                            "first_impression": {"type": "string"},
                            "hire_likelihood": {
                                "type": "string",
                                "enum": ["High", "Medium", "Low"],
                                "description": "Likelihood of advancing to interview"
                            }
                        }
                    },
                    "detailed_evaluation": {
                        "type": "object",
                        "properties": {
                            "professional_presentation": {
                                "type": "object",
                                "properties": {
                                    "score": {"type": "integer", "minimum": 0, "maximum": 10},
                                    "feedback": {"type": "string"},
                                    "improvements": {"type": "array", "items": {"type": "string"}}
                                }
                            },
                            "experience_relevance": {
                                "type": "object",
                                "properties": {
                                    "score": {"type": "integer", "minimum": 0, "maximum": 10},
                                    "feedback": {"type": "string"},
                                    "improvements": {"type": "array", "items": {"type": "string"}}
                                }
                            },
                            "achievement_quality": {
                                "type": "object",
                                "properties": {
                                    "score": {"type": "integer", "minimum": 0, "maximum": 10},
                                    "feedback": {"type": "string"},
                                    "improvements": {"type": "array", "items": {"type": "string"}}
                                }
                            },
                            "skills_demonstration": {
                                "type": "object",
                                "properties": {
                                    "score": {"type": "integer", "minimum": 0, "maximum": 10},
                                    "feedback": {"type": "string"},
                                    "improvements": {"type": "array", "items": {"type": "string"}}
                                }
                            }
                        }
                    },
                    "interview_readiness": {
                        "type": "object",
                        "properties": {
                            "readiness_score": {"type": "integer", "minimum": 0, "maximum": 100},
                            "conversation_starters": {"type": "array", "items": {"type": "string"}},
                            "potential_questions": {"type": "array", "items": {"type": "string"}},
                            "red_flags": {"type": "array", "items": {"type": "string"}}
                        }
                    },
                    "actionable_recommendations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "category": {"type": "string"},
                                "priority": {"type": "string", "enum": ["High", "Medium", "Low"]},
                                "recommendation": {"type": "string"},
                                "rationale": {"type": "string"},
                                "expected_impact": {"type": "string"}
                            }
                        }
                    }
                },
                "required": ["overall_assessment", "detailed_evaluation", "interview_readiness", "actionable_recommendations"]
            }
            
            # Create system prompt for HR evaluation
            system_prompt = f"""You are a seasoned HR professional and hiring manager with 15+ years of experience evaluating resumes across various industries. You have expertise in:
- Talent acquisition and candidate screening
- Resume evaluation best practices
- Interview preparation and candidate coaching
- Cultural fit assessment
- Industry-specific hiring standards
- Unconscious bias recognition and mitigation

Your perspective combines:
- Practical hiring experience
- Current market trends
- Candidate advocacy
- Business needs alignment

EVALUATION APPROACH:
- Assess from a hiring manager's perspective who needs to fill a real position
- Consider what would make this candidate stand out in a competitive market
- Balance critical feedback with constructive encouragement
- Focus on actionable improvements that drive real hiring outcomes
- Consider both ATS compatibility and human reviewer appeal

{f'TARGET ROLE CONTEXT: {target_role}' if target_role else 'Evaluate for general professional roles.'}

EVALUATION DEPTH: {depth.upper()}"""
            
            user_prompt = f"""Please provide a comprehensive HR evaluation of the following resume:

RESUME CONTENT:
{resume_content}

EVALUATION FOCUS: {focus}

Provide detailed feedback covering:
1. Overall first impression and hire likelihood
2. Detailed scoring across key evaluation areas  
3. Interview readiness assessment
4. Specific, actionable recommendations with priority levels

Approach this as if you're reviewing this resume for an actual position and need to make a screening decision."""
            
            # Call GPT-5 with structured output
            response = await self.openai_service.create_response(
                model=self.model,
                input_messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": {"name": "HREvaluation", "schema": hr_schema}
                },
                temperature=0.2  # Slightly higher for more nuanced evaluation
            )
            
            # Extract structured output
            result = response.get("structured_output", {})
            
            # Add metadata
            result["metadata"] = {
                "agent_type": self.agent_type,
                "model_used": self.model,
                "evaluation_focus": focus,
                "critique_depth": depth,
                "target_role": target_role or "general",
                "tokens_used": response.get("usage", {}).get("total_tokens", 0),
                "processing_time": datetime.now(datetime.UTC).isoformat(),
                "resume_length": len(resume_content)
            }
            
            # Generate formatted critique
            result["critique"] = self._format_hr_critique(result)
            
            overall_score = result.get("overall_assessment", {}).get("overall_score", 0)
            hire_likelihood = result.get("overall_assessment", {}).get("hire_likelihood", "Unknown")
            logger.info(f"HRAgent completed evaluation. Score: {overall_score}/100, Hire Likelihood: {hire_likelihood}")
            
            return {"hr_evaluation": result}
            
        except Exception as e:
            logger.error(f"HRAgent processing failed: {str(e)}")
            raise AgentError(f"HR evaluation failed: {str(e)}")
    
    def _format_hr_critique(self, evaluation: Dict[str, Any]) -> str:
        """Format HR evaluation into a readable critique"""
        
        overall = evaluation.get("overall_assessment", {})
        detailed = evaluation.get("detailed_evaluation", {})
        interview = evaluation.get("interview_readiness", {})
        recommendations = evaluation.get("actionable_recommendations", [])
        
        overall_score = overall.get("overall_score", 0)
        hire_likelihood = overall.get("hire_likelihood", "Unknown")
        strengths = overall.get("key_strengths", [])
        concerns = overall.get("main_concerns", [])
        first_impression = overall.get("first_impression", "")
        
        critique = f"""HR PROFESSIONAL EVALUATION

OVERALL ASSESSMENT: {overall_score}/100
HIRE LIKELIHOOD: {hire_likelihood}
INTERVIEW READINESS: {interview.get('readiness_score', 0)}/100

FIRST IMPRESSION:
{first_impression}

KEY STRENGTHS:
"""
        
        for strength in strengths:
            critique += f"✅ {strength}\n"
        
        critique += "\nMAIN CONCERNS:\n"
        for concern in concerns:
            critique += f"⚠️ {concern}\n"
        
        critique += "\nDETAILED SCORES:\n"
        for category, data in detailed.items():
            if isinstance(data, dict):
                score = data.get("score", 0)
                category_name = category.replace("_", " ").title()
                critique += f"• {category_name}: {score}/10\n"
        
        critique += "\nTOP PRIORITY RECOMMENDATIONS:\n"
        high_priority = [r for r in recommendations if r.get('priority') == 'High'][:3]
        for i, rec in enumerate(high_priority, 1):
            critique += f"{i}. {rec.get('recommendation', 'No recommendation')}\n"
            critique += f"   Rationale: {rec.get('rationale', 'Not specified')}\n"
            critique += f"   Expected Impact: {rec.get('expected_impact', 'Not specified')}\n\n"
        
        # Add interview preparation
        red_flags = interview.get("red_flags", [])
        if red_flags:
            critique += "POTENTIAL INTERVIEW RED FLAGS TO ADDRESS:\n"
            for flag in red_flags[:3]:
                critique += f"🚨 {flag}\n"
        
        # Add hiring decision context
        if hire_likelihood == "High":
            critique += "\n🎯 HIRING DECISION: Strong candidate - recommend interview"
        elif hire_likelihood == "Medium":  
            critique += "\n🤔 HIRING DECISION: Viable candidate - interview based on pool strength"
        else:
            critique += "\n❌ HIRING DECISION: Requires significant improvement before consideration"
        
        return critique


# Factory function
def create_hr_agent() -> ModernHRAgent:
    """Create a modern HR agent instance"""
    return ModernHRAgent()