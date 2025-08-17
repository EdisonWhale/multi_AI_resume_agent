"""Fact-check agent for validating resume consistency and accuracy."""

import asyncio
from typing import Any, Dict, List, Optional

from ...core.logging import get_logger
from ...services.llm import OpenAIService
from ...schemas.agents import FactCheckResult
from ...schemas.resume import JSONResume
from .schemas import FactCheckInput, FactCheckOutput
from .validators import DateValidator, ContentValidator, SkillValidator, ChangeValidator

logger = get_logger(__name__)


class FactCheckAgent:
    """Agent responsible for fact-checking resume content and proposed changes."""
    
    def __init__(self, openai_service: OpenAIService):
        self.openai_service = openai_service
        
        # Initialize validation engines
        self.date_validator = DateValidator()
        self.content_validator = ContentValidator()
        self.skill_validator = SkillValidator()
        self.change_validator = ChangeValidator()
        
        self.fact_check_prompt = """
You are a professional fact-checker specializing in resume validation. Your task is to identify potential inconsistencies, implausible claims, and factual errors in resume content.

Review the following resume data and validation results:

RESUME DATA:
{resume_data}

VALIDATION RESULTS:
{validation_results}

PROPOSED CHANGES (if any):
{proposed_changes}

Based on your analysis, provide:

1. OVERALL ASSESSMENT:
   - Is the resume factually consistent?
   - Are there any red flags that need attention?
   - What is your confidence level in the resume's accuracy?

2. SPECIFIC CONCERNS:
   - List any specific inconsistencies found
   - Identify implausible claims or achievements
   - Note any missing or conflicting information

3. CHANGE VALIDATION:
   - Are proposed changes factually sound?
   - Do changes preserve original facts?
   - Are enhancements reasonable and not fabricated?

4. RECOMMENDATIONS:
   - What should be corrected or clarified?
   - Which changes should be approved/rejected?
   - How can fact-checking be improved?

Provide your analysis in a structured JSON format focusing on accuracy, consistency, and trustworthiness.
"""
    
    async def process(self, input_data: FactCheckInput) -> FactCheckOutput:
        """
        Process fact-check validation for resume content.
        
        Args:
            input_data: Fact-check input containing resume data and validation rules
            
        Returns:
            FactCheckOutput: Comprehensive fact-check results and recommendations
        """
        try:
            logger.info("Starting fact-check validation process")
            
            # Run all validation engines
            validation_results = await self._run_validation_engines(input_data)
            
            # Perform LLM-based fact-checking
            llm_analysis = await self._perform_llm_fact_check(input_data, validation_results)
            
            # Validate proposed changes if provided
            change_validation = {}
            if input_data.proposed_changes:
                change_validation = await self._validate_proposed_changes(input_data)
            
            # Generate risk assessment
            risk_assessment = self._assess_overall_risk(validation_results, llm_analysis)
            
            # Create comprehensive fact-check result
            fact_check_result = self._create_fact_check_result(
                validation_results, llm_analysis, risk_assessment
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                validation_results, llm_analysis, change_validation
            )
            
            logger.info("Fact-check validation completed successfully")
            
            return FactCheckOutput(
                fact_check_result=fact_check_result,
                validation_summary=validation_results,
                risk_assessment=risk_assessment,
                change_validation=change_validation,
                validation_recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Fact-check processing failed: {str(e)}")
            raise
    
    async def _run_validation_engines(self, input_data: FactCheckInput) -> Dict[str, Any]:
        """Run all validation engines in parallel."""
        
        validation_tasks = []
        
        # Date consistency validation
        if "date_consistency" in input_data.validation_rules:
            task = asyncio.create_task(
                self._run_date_validation(input_data.resume_data)
            )
            validation_tasks.append(("date_validation", task))
        
        # Content plausibility validation
        if "achievement_plausibility" in input_data.validation_rules:
            task = asyncio.create_task(
                self._run_content_validation(input_data.resume_data, input_data.job_level)
            )
            validation_tasks.append(("content_validation", task))
        
        # Skill consistency validation
        if "skill_validation" in input_data.validation_rules:
            task = asyncio.create_task(
                self._run_skill_validation(input_data.resume_data, input_data.industry_context)
            )
            validation_tasks.append(("skill_validation", task))
        
        # Collect results
        validation_results = {}
        
        for validation_type, task in validation_tasks:
            try:
                result = await task
                validation_results[validation_type] = result
            except Exception as e:
                logger.error(f"{validation_type} failed: {str(e)}")
                validation_results[validation_type] = {
                    'passed': False,
                    'error': str(e),
                    'validation_type': validation_type
                }
        
        return validation_results
    
    async def _run_date_validation(self, resume_data: JSONResume) -> Dict[str, Any]:
        """Run date consistency validation."""
        return await asyncio.to_thread(
            self.date_validator.validate_chronological_consistency,
            resume_data
        )
    
    async def _run_content_validation(
        self, 
        resume_data: JSONResume, 
        job_level: Optional[str]
    ) -> Dict[str, Any]:
        """Run content plausibility validation."""
        return await asyncio.to_thread(
            self.content_validator.validate_achievement_plausibility,
            resume_data,
            job_level
        )
    
    async def _run_skill_validation(
        self, 
        resume_data: JSONResume, 
        industry_context: Optional[str]
    ) -> Dict[str, Any]:
        """Run skill consistency validation."""
        return await asyncio.to_thread(
            self.skill_validator.validate_skill_consistency,
            resume_data,
            industry_context
        )
    
    async def _perform_llm_fact_check(
        self, 
        input_data: FactCheckInput, 
        validation_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform LLM-based fact-checking analysis."""
        
        try:
            # Prepare context for LLM analysis
            resume_summary = self._summarize_resume_for_analysis(input_data.resume_data)
            validation_summary = self._summarize_validation_results(validation_results)
            changes_summary = self._summarize_proposed_changes(input_data.proposed_changes)
            
            # Create prompt
            prompt = self.fact_check_prompt.format(
                resume_data=resume_summary,
                validation_results=validation_summary,
                proposed_changes=changes_summary
            )
            
            # Get LLM analysis
            response = await self.openai_service.generate_structured_response(
                prompt=prompt,
                response_schema={
                    "type": "object",
                    "properties": {
                        "overall_assessment": {
                            "type": "object",
                            "properties": {
                                "is_factually_consistent": {"type": "boolean"},
                                "confidence_level": {"type": "number", "minimum": 0, "maximum": 1},
                                "red_flags_count": {"type": "integer"},
                                "overall_risk": {"type": "string", "enum": ["low", "medium", "high"]}
                            },
                            "required": ["is_factually_consistent", "confidence_level", "red_flags_count", "overall_risk"]
                        },
                        "specific_concerns": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "concern_type": {"type": "string"},
                                    "description": {"type": "string"},
                                    "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                                    "location": {"type": "string"},
                                    "recommendation": {"type": "string"}
                                },
                                "required": ["concern_type", "description", "severity", "location"]
                            }
                        },
                        "change_assessment": {
                            "type": "object",
                            "properties": {
                                "changes_are_sound": {"type": "boolean"},
                                "facts_preserved": {"type": "boolean"},
                                "enhancements_reasonable": {"type": "boolean"},
                                "approval_recommendations": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "change_index": {"type": "integer"},
                                            "should_approve": {"type": "boolean"},
                                            "reason": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        },
                        "recommendations": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "category": {"type": "string"},
                                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                                    "action": {"type": "string"},
                                    "rationale": {"type": "string"}
                                },
                                "required": ["category", "priority", "action", "rationale"]
                            }
                        }
                    },
                    "required": ["overall_assessment", "specific_concerns", "recommendations"]
                },
                temperature=0.1,  # Low temperature for consistent fact-checking
                max_tokens=2000
            )
            
            return response
            
        except Exception as e:
            logger.error(f"LLM fact-check failed: {str(e)}")
            return {
                "overall_assessment": {
                    "is_factually_consistent": False,
                    "confidence_level": 0.0,
                    "red_flags_count": 1,
                    "overall_risk": "high"
                },
                "specific_concerns": [{
                    "concern_type": "analysis_failure",
                    "description": f"Fact-check analysis failed: {str(e)}",
                    "severity": "high",
                    "location": "system_error"
                }],
                "recommendations": [{
                    "category": "system",
                    "priority": "high",
                    "action": "retry_fact_check",
                    "rationale": "LLM analysis failed and should be retried"
                }]
            }
    
    async def _validate_proposed_changes(self, input_data: FactCheckInput) -> Dict[str, Any]:
        """Validate proposed changes for factual accuracy."""
        
        if not input_data.proposed_changes:
            return {'no_changes': True}
        
        try:
            # Convert resume data to dictionary for validation
            original_content = input_data.resume_data.model_dump()
            
            # Validate changes
            validation_result = await asyncio.to_thread(
                self.change_validator.validate_proposed_changes,
                original_content,
                input_data.proposed_changes,
                input_data.strictness_level
            )
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Change validation failed: {str(e)}")
            return {
                'validation_type': 'change_validation',
                'error': str(e),
                'approved_changes': [],
                'rejected_changes': input_data.proposed_changes
            }
    
    def _assess_overall_risk(
        self, 
        validation_results: Dict[str, Any], 
        llm_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Assess overall risk level based on all validation results."""
        
        risk_factors = []
        risk_score = 0.0
        
        # Analyze validation results
        for validation_type, result in validation_results.items():
            if not result.get('passed', True):
                risk_score += 0.3
                risk_factors.append(f"{validation_type}_failed")
            
            # Check for specific risk indicators
            if validation_type == 'date_validation':
                issue_count = result.get('total_issues', 0)
                if issue_count > 3:
                    risk_score += 0.2
                    risk_factors.append('multiple_date_issues')
            
            elif validation_type == 'content_validation':
                flags = result.get('flags', [])
                high_severity_flags = [f for f in flags if f.get('severity') == 'high']
                if high_severity_flags:
                    risk_score += 0.4
                    risk_factors.append('implausible_achievements')
            
            elif validation_type == 'skill_validation':
                inconsistencies = result.get('inconsistencies', [])
                if inconsistencies:
                    risk_score += 0.2
                    risk_factors.append('skill_inconsistencies')
        
        # Analyze LLM assessment
        llm_assessment = llm_analysis.get('overall_assessment', {})
        if not llm_assessment.get('is_factually_consistent', True):
            risk_score += 0.3
            risk_factors.append('llm_consistency_concern')
        
        llm_risk = llm_assessment.get('overall_risk', 'low')
        if llm_risk == 'high':
            risk_score += 0.4
        elif llm_risk == 'medium':
            risk_score += 0.2
        
        # Calculate final risk level
        if risk_score >= 0.7:
            risk_level = 'high'
        elif risk_score >= 0.4:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'risk_level': risk_level,
            'risk_score': min(1.0, risk_score),
            'risk_factors': risk_factors,
            'requires_human_review': risk_score >= 0.5,
            'confidence_threshold_met': risk_score < 0.3
        }
    
    def _create_fact_check_result(
        self, 
        validation_results: Dict[str, Any], 
        llm_analysis: Dict[str, Any],
        risk_assessment: Dict[str, Any]
    ) -> FactCheckResult:
        """Create comprehensive fact-check result."""
        
        # Calculate overall validation status
        validation_passed = all(
            result.get('passed', True) for result in validation_results.values()
        )
        
        # Combine all issues
        all_issues = []
        all_warnings = []
        
        for validation_type, result in validation_results.items():
            issues = result.get('issues', result.get('flags', result.get('inconsistencies', [])))
            warnings = result.get('warnings', [])
            
            # Normalize issue format
            for issue in issues:
                if isinstance(issue, str):
                    all_issues.append({
                        'type': validation_type,
                        'description': issue,
                        'severity': 'medium'
                    })
                elif isinstance(issue, dict):
                    all_issues.append({
                        'type': validation_type,
                        'description': issue.get('description', str(issue)),
                        'severity': issue.get('severity', 'medium'),
                        **issue
                    })
            
            # Add warnings
            for warning in warnings:
                if isinstance(warning, str):
                    all_warnings.append({
                        'type': validation_type,
                        'description': warning
                    })
                elif isinstance(warning, dict):
                    all_warnings.append({
                        'type': validation_type,
                        'description': warning.get('description', str(warning)),
                        **warning
                    })
        
        # Add LLM concerns
        llm_concerns = llm_analysis.get('specific_concerns', [])
        for concern in llm_concerns:
            all_issues.append({
                'type': 'llm_analysis',
                'description': concern.get('description', ''),
                'severity': concern.get('severity', 'medium'),
                'location': concern.get('location', ''),
                'concern_type': concern.get('concern_type', '')
            })
        
        # Calculate confidence score
        llm_confidence = llm_analysis.get('overall_assessment', {}).get('confidence_level', 0.8)
        validation_confidence = sum(
            result.get('confidence', 0.8) for result in validation_results.values()
        ) / max(1, len(validation_results))
        
        overall_confidence = (llm_confidence + validation_confidence) / 2
        
        return FactCheckResult(
            validation_passed=validation_passed,
            confidence_score=overall_confidence,
            issues_found=all_issues,
            warnings=all_warnings,
            risk_level=risk_assessment['risk_level'],
            requires_human_review=risk_assessment['requires_human_review'],
            validation_details=validation_results,
            llm_analysis=llm_analysis
        )
    
    def _generate_recommendations(
        self, 
        validation_results: Dict[str, Any], 
        llm_analysis: Dict[str, Any],
        change_validation: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable recommendations based on all validation results."""
        
        recommendations = []
        
        # Add LLM recommendations
        llm_recommendations = llm_analysis.get('recommendations', [])
        for rec in llm_recommendations:
            recommendations.append(
                f"[{rec.get('priority', 'medium').upper()}] {rec.get('action', '')}: {rec.get('rationale', '')}"
            )
        
        # Add validation-specific recommendations
        for validation_type, result in validation_results.items():
            if not result.get('passed', True):
                if validation_type == 'date_validation':
                    recommendations.append(
                        "[HIGH] Review and correct date inconsistencies to ensure chronological accuracy"
                    )
                elif validation_type == 'content_validation':
                    recommendations.append(
                        "[MEDIUM] Verify achievement claims and ensure they are realistic for the role level"
                    )
                elif validation_type == 'skill_validation':
                    recommendations.append(
                        "[LOW] Align claimed skills with demonstrated experience in work history"
                    )
        
        # Add change validation recommendations
        if change_validation and 'rejected_changes' in change_validation:
            rejected_count = len(change_validation['rejected_changes'])
            if rejected_count > 0:
                recommendations.append(
                    f"[MEDIUM] Review {rejected_count} rejected changes - they may contain factual inconsistencies"
                )
        
        # Add general recommendations if no specific issues found
        if not recommendations:
            recommendations.append(
                "[LOW] Resume passed fact-check validation - consider final review before submission"
            )
        
        return recommendations
    
    def _summarize_resume_for_analysis(self, resume_data: JSONResume) -> str:
        """Create a concise summary of resume data for LLM analysis."""
        
        summary_parts = []
        
        # Work experience summary
        if resume_data.work:
            work_summary = f"Work Experience: {len(resume_data.work)} positions"
            recent_work = resume_data.work[0] if resume_data.work else None
            if recent_work:
                work_summary += f", most recent: {recent_work.position} at {recent_work.company or recent_work.name}"
            summary_parts.append(work_summary)
        
        # Education summary
        if resume_data.education:
            edu_summary = f"Education: {len(resume_data.education)} entries"
            summary_parts.append(edu_summary)
        
        # Skills summary
        if resume_data.skills:
            skill_count = sum(len(skill.keywords) if hasattr(skill, 'keywords') else 1 
                            for skill in resume_data.skills)
            summary_parts.append(f"Skills: {skill_count} technical skills listed")
        
        # Projects summary
        if resume_data.projects:
            summary_parts.append(f"Projects: {len(resume_data.projects)} projects")
        
        return " | ".join(summary_parts)
    
    def _summarize_validation_results(self, validation_results: Dict[str, Any]) -> str:
        """Summarize validation results for LLM context."""
        
        summary_parts = []
        
        for validation_type, result in validation_results.items():
            status = "PASSED" if result.get('passed', True) else "FAILED"
            
            if validation_type == 'date_validation':
                issue_count = result.get('total_issues', 0)
                summary_parts.append(f"Date Validation: {status} ({issue_count} issues)")
            
            elif validation_type == 'content_validation':
                flag_count = len(result.get('flags', []))
                summary_parts.append(f"Content Validation: {status} ({flag_count} flags)")
            
            elif validation_type == 'skill_validation':
                inconsistency_count = len(result.get('inconsistencies', []))
                summary_parts.append(f"Skill Validation: {status} ({inconsistency_count} inconsistencies)")
        
        return " | ".join(summary_parts)
    
    def _summarize_proposed_changes(self, proposed_changes: List[Dict[str, Any]]) -> str:
        """Summarize proposed changes for LLM context."""
        
        if not proposed_changes:
            return "No proposed changes to validate."
        
        change_types = {}
        for change in proposed_changes:
            change_type = change.get('type', 'unknown')
            change_types[change_type] = change_types.get(change_type, 0) + 1
        
        summary = f"Proposed Changes: {len(proposed_changes)} total - "
        type_summaries = [f"{count} {change_type}" for change_type, count in change_types.items()]
        
        return summary + ", ".join(type_summaries)