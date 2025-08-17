"""HR review agent implementation."""

import asyncio
import time
from typing import Any, Dict, List, Optional, Type
from datetime import datetime

from ...core.logging import get_logger
from ...core.exceptions import AgentError
from ...schemas.workflow import AgentType
from ...schemas.agents import (
    HRReview,
    HRStrength,
    HRIssue
)
from ..base.agent import BaseAgent
from .schemas import HRInput, HROutput
from .analyzers import ExperienceAnalyzer, CommunicationAnalyzer, CultureFitAnalyzer

logger = get_logger(__name__)


class RiskAssessment:
    """Assess hiring risks and concerns."""
    
    def __init__(self):
        self.risk_patterns = {
            'employment_gaps': {
                'pattern': 'gaps_in_employment',
                'severity': 'medium',
                'description': 'Unexplained gaps in employment history'
            },
            'job_hopping': {
                'pattern': 'frequent_job_changes',
                'severity': 'medium',
                'description': 'Frequent job changes may indicate stability issues'
            },
            'title_inflation': {
                'pattern': 'inflated_titles',
                'severity': 'low',
                'description': 'Job titles may not match typical responsibilities'
            },
            'skills_mismatch': {
                'pattern': 'skills_disconnect',
                'severity': 'high',
                'description': 'Skills claimed do not align with experience level'
            },
            'overqualification': {
                'pattern': 'overqualified',
                'severity': 'medium',
                'description': 'Candidate may be overqualified for the position'
            },
            'underqualification': {
                'pattern': 'underqualified',
                'severity': 'high',
                'description': 'Candidate may lack required qualifications'
            }
        }
    
    def assess_risks(
        self,
        resume_data,
        experience_analysis: Dict[str, Any],
        ats_report: Optional[Dict[str, Any]] = None,
        job_context: Optional[Dict[str, str]] = None
    ) -> List[Dict[str, str]]:
        """Assess potential hiring risks."""
        risks = []
        
        try:
            # Check employment stability risks
            stability_risks = self._assess_stability_risks(experience_analysis)
            risks.extend(stability_risks)
            
            # Check qualification alignment risks
            if ats_report and job_context:
                qualification_risks = self._assess_qualification_risks(ats_report, job_context)
                risks.extend(qualification_risks)
            
            # Check experience consistency risks
            consistency_risks = self._assess_consistency_risks(resume_data, experience_analysis)
            risks.extend(consistency_risks)
            
            return risks
            
        except Exception as e:
            logger.error("Risk assessment failed", error=str(e))
            return [{
                'type': 'assessment_error',
                'severity': 'low',
                'description': 'Risk assessment could not be completed'
            }]
    
    def _assess_stability_risks(self, experience_analysis: Dict[str, Any]) -> List[Dict[str, str]]:
        """Assess employment stability risks."""
        risks = []
        
        stability_analysis = experience_analysis.get('stability_analysis', {})
        avg_tenure = stability_analysis.get('average_tenure_months', 0)
        job_changes = stability_analysis.get('job_changes_count', 0)
        gaps = stability_analysis.get('employment_gaps', [])
        
        # Job hopping risk
        if avg_tenure < 18 and job_changes > 2:  # Less than 1.5 years average, multiple changes
            risks.append({
                'type': 'job_hopping',
                'severity': 'medium',
                'description': f'Average tenure of {avg_tenure:.1f} months with {job_changes} job changes may indicate stability concerns'
            })
        
        # Employment gaps risk
        significant_gaps = [gap for gap in gaps if gap > 6]  # Gaps longer than 6 months
        if significant_gaps:
            risks.append({
                'type': 'employment_gaps',
                'severity': 'medium',
                'description': f'Employment gaps of {len(significant_gaps)} periods longer than 6 months'
            })
        
        return risks
    
    def _assess_qualification_risks(self, ats_report: Dict[str, Any], job_context: Dict[str, str]) -> List[Dict[str, str]]:
        """Assess qualification alignment risks."""
        risks = []
        
        overall_score = ats_report.get('overall_score', 0)
        
        # Underqualification risk
        if overall_score < 60:
            risks.append({
                'type': 'underqualification',
                'severity': 'high',
                'description': f'ATS score of {overall_score}% indicates potential skills/experience gap'
            })
        
        # Overqualification risk (if we can determine seniority level)
        seniority_fit = ats_report.get('score_breakdown', {}).get('seniority_fit', 0)
        if seniority_fit > 90 and 'senior' not in job_context.get('job_title', '').lower():
            risks.append({
                'type': 'overqualification',
                'severity': 'medium',
                'description': 'Candidate may be overqualified based on experience level'
            })
        
        return risks
    
    def _assess_consistency_risks(self, resume_data, experience_analysis: Dict[str, Any]) -> List[Dict[str, str]]:
        """Assess experience consistency risks."""
        risks = []
        
        # Check for title inflation patterns
        progression = experience_analysis.get('seniority_progression', {})
        timeline = progression.get('seniority_timeline', [])
        
        # Look for unusual progression patterns
        if len(timeline) > 1:
            for i in range(1, len(timeline)):
                prev_level = timeline[i-1]['seniority_level']
                curr_level = timeline[i]['seniority_level']
                
                # Check for significant downgrades
                level_hierarchy = ['entry', 'mid', 'senior', 'management']
                if (prev_level in level_hierarchy and curr_level in level_hierarchy and
                    level_hierarchy.index(curr_level) < level_hierarchy.index(prev_level) - 1):
                    risks.append({
                        'type': 'career_regression',
                        'severity': 'medium',
                        'description': f'Significant career level change from {prev_level} to {curr_level}'
                    })
        
        return risks


class InterviewStrategy:
    """Generate interview strategy and preparation recommendations."""
    
    def __init__(self):
        self.question_categories = {
            'technical_depth': [
                'Deep dive into specific technical implementations',
                'Problem-solving scenarios in their domain',
                'Architecture and design decision questions'
            ],
            'experience_validation': [
                'Specific examples from claimed achievements',
                'Details about team dynamics and collaboration',
                'Challenges faced and how they were overcome'
            ],
            'culture_assessment': [
                'Behavioral questions about teamwork',
                'Leadership and mentoring examples',
                'Adaptability and learning scenarios'
            ],
            'motivation_alignment': [
                'Career goals and aspirations',
                'Interest in the role and company',
                'Long-term commitment indicators'
            ]
        }
    
    def generate_strategy(
        self,
        resume_data,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any],
        ats_report: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate comprehensive interview strategy."""
        
        try:
            # Identify key focus areas
            focus_areas = self._identify_focus_areas(
                experience_analysis, communication_analysis, culture_analysis, ats_report
            )
            
            # Generate targeted questions
            recommended_questions = self._generate_questions(focus_areas)
            
            # Create assessment criteria
            assessment_criteria = self._create_assessment_criteria(focus_areas)
            
            # Generate interview structure
            interview_structure = self._suggest_interview_structure(focus_areas)
            
            # Red flags to watch for
            red_flags = self._identify_interview_red_flags(
                experience_analysis, communication_analysis
            )
            
            return {
                'focus_areas': focus_areas,
                'recommended_questions': recommended_questions,
                'assessment_criteria': assessment_criteria,
                'interview_structure': interview_structure,
                'red_flags_to_watch': red_flags,
                'preparation_notes': self._generate_preparation_notes(resume_data)
            }
            
        except Exception as e:
            logger.error("Interview strategy generation failed", error=str(e))
            return {
                'focus_areas': ['general_assessment'],
                'error': str(e)
            }
    
    def _identify_focus_areas(
        self,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any],
        ats_report: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Identify key areas to focus on during interview."""
        focus_areas = []
        
        # Experience-based focus
        progression_score = experience_analysis.get('progression_score', 0)
        if progression_score < 60:
            focus_areas.append('experience_validation')
        
        # Communication-based focus
        comm_score = communication_analysis.get('overall_score', 0)
        if comm_score < 70:
            focus_areas.append('communication_skills')
        
        # Culture fit focus
        culture_score = culture_analysis.get('fit_score', 0)
        if culture_score < 60:
            focus_areas.append('culture_assessment')
        
        # Technical focus from ATS
        if ats_report:
            technical_scores = ats_report.get('score_breakdown', {})
            if technical_scores.get('keyword_coverage', 0) < 70:
                focus_areas.append('technical_depth')
        
        # Always include motivation assessment
        focus_areas.append('motivation_alignment')
        
        return list(set(focus_areas))  # Remove duplicates
    
    def _generate_questions(self, focus_areas: List[str]) -> Dict[str, List[str]]:
        """Generate targeted interview questions."""
        questions = {}
        
        for area in focus_areas:
            if area in self.question_categories:
                questions[area] = self.question_categories[area].copy()
            else:
                questions[area] = ['General assessment questions for this area']
        
        return questions
    
    def _create_assessment_criteria(self, focus_areas: List[str]) -> Dict[str, List[str]]:
        """Create assessment criteria for each focus area."""
        criteria = {}
        
        criteria_mapping = {
            'technical_depth': [
                'Demonstrates deep technical knowledge',
                'Can explain complex concepts clearly',
                'Shows problem-solving ability',
                'Understands system design principles'
            ],
            'experience_validation': [
                'Provides specific, detailed examples',
                'Demonstrates ownership and impact',
                'Shows growth and learning from experience',
                'Explains challenges and solutions clearly'
            ],
            'communication_skills': [
                'Articulates thoughts clearly and concisely',
                'Active listening and engagement',
                'Appropriate technical communication level',
                'Professional presentation and demeanor'
            ],
            'culture_assessment': [
                'Demonstrates collaborative mindset',
                'Shows adaptability and learning orientation',
                'Aligns with company values',
                'Exhibits leadership potential'
            ],
            'motivation_alignment': [
                'Clear understanding of role requirements',
                'Genuine interest in company/mission',
                'Realistic career expectations',
                'Long-term commitment indicators'
            ]
        }
        
        for area in focus_areas:
            criteria[area] = criteria_mapping.get(area, ['General assessment criteria'])
        
        return criteria
    
    def _suggest_interview_structure(self, focus_areas: List[str]) -> Dict[str, str]:
        """Suggest interview structure based on focus areas."""
        time_allocation = {
            'introduction': '5-10 minutes',
            'technical_assessment': '20-30 minutes' if 'technical_depth' in focus_areas else '10-15 minutes',
            'experience_discussion': '15-25 minutes',
            'behavioral_questions': '15-20 minutes' if 'culture_assessment' in focus_areas else '10-15 minutes',
            'candidate_questions': '5-10 minutes',
            'wrap_up': '5 minutes'
        }
        
        return {
            'suggested_duration': '60-90 minutes',
            'time_allocation': time_allocation,
            'structure_notes': 'Adjust timing based on candidate responses and engagement level'
        }
    
    def _identify_interview_red_flags(
        self,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any]
    ) -> List[str]:
        """Identify red flags to watch for during interview."""
        red_flags = []
        
        # Experience-based red flags
        stability_score = experience_analysis.get('stability_analysis', {}).get('stability_score', 0)
        if stability_score < 40:
            red_flags.append('Watch for explanations of job changes and career decisions')
        
        # Communication red flags
        if communication_analysis.get('overall_score', 0) < 50:
            red_flags.append('Assess communication clarity and professionalism carefully')
        
        # General red flags
        red_flags.extend([
            'Inability to provide specific examples',
            'Inconsistent details about experience',
            'Poor cultural fit indicators',
            'Unrealistic salary or role expectations',
            'Negative comments about previous employers'
        ])
        
        return red_flags
    
    def _generate_preparation_notes(self, resume_data) -> List[str]:
        """Generate preparation notes for interviewer."""
        notes = []
        
        # Basic preparation
        notes.append('Review candidate\'s complete work history and key achievements')
        notes.append('Prepare specific questions about claimed accomplishments')
        
        # Technical preparation
        if resume_data.skills:
            tech_skills = [skill.name for skill in resume_data.skills if hasattr(skill, 'name')][:5]
            if tech_skills:
                notes.append(f'Prepare technical questions about: {", ".join(tech_skills)}')
        
        # Experience preparation
        if resume_data.work:
            recent_companies = [work.company or work.name for work in resume_data.work[:3] if work.company or work.name]
            if recent_companies:
                notes.append(f'Research candidate\'s recent companies: {", ".join(recent_companies)}')
        
        notes.append('Prepare role-specific scenario questions')
        notes.append('Have clear evaluation criteria and scoring method ready')
        
        return notes


class HRAgent(BaseAgent[HRInput, HROutput]):
    """Agent for HR review and candidate assessment."""
    
    def __init__(self, **kwargs):
        super().__init__(
            agent_type=AgentType.HR,
            model=kwargs.get('model', 'gpt-4o'),
            temperature=0.3,  # Moderate temperature for balanced analysis
            max_tokens=4000,  # Higher limit for detailed reviews
            timeout_seconds=120  # Longer timeout for comprehensive analysis
        )
        
        # Initialize analysis components
        self.experience_analyzer = ExperienceAnalyzer()
        self.communication_analyzer = CommunicationAnalyzer()
        self.culture_analyzer = CultureFitAnalyzer()
        self.risk_assessor = RiskAssessment()
        self.interview_strategist = InterviewStrategy()
        
        logger.info("HR agent initialized with all analysis components")
    
    @property
    def input_schema(self) -> Type[HRInput]:
        return HRInput
    
    @property
    def output_schema(self) -> Type[HROutput]:
        return HROutput
    
    async def _execute_core_logic(self, input_data: HRInput) -> HROutput:
        """Core HR review logic implementation."""
        start_time = time.time()
        
        try:
            # Run all analyses in parallel
            analyses = await asyncio.gather(
                self._analyze_experience(input_data.resume_data),
                self._analyze_communication(input_data.resume_data),
                self._analyze_culture_fit(input_data.resume_data, input_data.company_culture),
                return_exceptions=True
            )
            
            # Handle any exceptions in analyses
            experience_analysis = analyses[0] if not isinstance(analyses[0], Exception) else {}
            communication_analysis = analyses[1] if not isinstance(analyses[1], Exception) else {}
            culture_analysis = analyses[2] if not isinstance(analyses[2], Exception) else {}
            
            # Log any analysis failures
            for i, result in enumerate(analyses):
                if isinstance(result, Exception):
                    analysis_names = ['experience', 'communication', 'culture_fit']
                    logger.error(f"{analysis_names[i]} analysis failed", error=str(result))
            
            # Generate comprehensive HR review
            hr_review = await self._generate_hr_review(
                input_data,
                experience_analysis,
                communication_analysis,
                culture_analysis
            )
            
            # Create candidate profile
            candidate_profile = self._create_candidate_profile(
                input_data.resume_data,
                experience_analysis,
                communication_analysis,
                culture_analysis
            )
            
            # Generate hiring recommendation
            hiring_recommendation = self._generate_hiring_recommendation(
                hr_review,
                experience_analysis,
                communication_analysis,
                culture_analysis,
                input_data.ats_report
            )
            
            # Create interview strategy
            interview_strategy = self.interview_strategist.generate_strategy(
                input_data.resume_data,
                experience_analysis,
                communication_analysis,
                culture_analysis,
                input_data.ats_report
            )
            
            # Assess risks
            red_flags = self.risk_assessor.assess_risks(
                input_data.resume_data,
                experience_analysis,
                input_data.ats_report,
                {
                    'job_title': input_data.job_title,
                    'job_description': input_data.job_description
                }
            )
            
            # Generate onboarding recommendations
            onboarding_recommendations = self._generate_onboarding_recommendations(
                candidate_profile,
                culture_analysis,
                experience_analysis
            )
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            logger.info(
                "HR review completed",
                hire_likelihood=hr_review.hire_likelihood,
                technical_fit=hr_review.technical_fit,
                processing_time_ms=processing_time_ms
            )
            
            return HROutput(
                hr_review=hr_review,
                candidate_profile=candidate_profile,
                hiring_recommendation=hiring_recommendation,
                interview_strategy=interview_strategy,
                red_flags=red_flags,
                onboarding_recommendations=onboarding_recommendations
            )
            
        except Exception as e:
            logger.error("HR review failed", error=str(e))
            
            # Return failed review result
            failed_review = HRReview(
                overall_assessment="HR review failed due to analysis error",
                hire_likelihood="unknown",
                strengths=[],
                issues=[HRIssue(
                    id="analysis_error",
                    category="system",
                    severity="high",
                    title="Analysis Error",
                    description=f"HR analysis failed: {str(e)}",
                    recommendation="Manual review required",
                    affected_sections=["all"]
                )],
                priority_fixes=["Complete manual HR review"],
                follow_up_questions=["Please review candidate manually"],
                interview_talking_points=["Discuss analysis limitations"],
                technical_fit=0.0,
                experience_level="unknown",
                culture_fit_indicators=[],
                reviewer_perspective="Automated analysis failed"
            )
            
            return HROutput(
                hr_review=failed_review,
                candidate_profile={'error': str(e)},
                hiring_recommendation={'recommendation': 'manual_review_required'},
                interview_strategy={'error': str(e)},
                red_flags=[{
                    'type': 'analysis_error',
                    'severity': 'high',
                    'description': 'Automated HR analysis failed'
                }],
                onboarding_recommendations=[]
            )
    
    async def _analyze_experience(self, resume_data) -> Dict[str, Any]:
        """Analyze work experience and career progression."""
        return self.experience_analyzer.analyze_career_progression(resume_data.work)
    
    async def _analyze_communication(self, resume_data) -> Dict[str, Any]:
        """Analyze communication skills and presentation."""
        return self.communication_analyzer.analyze_communication_skills(resume_data)
    
    async def _analyze_culture_fit(self, resume_data, company_culture: Optional[str]) -> Dict[str, Any]:
        """Analyze culture fit indicators."""
        return self.culture_analyzer.analyze_culture_fit(resume_data, company_culture)
    
    async def _generate_hr_review(
        self,
        input_data: HRInput,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any]
    ) -> HRReview:
        """Generate comprehensive HR review using LLM analysis."""
        
        try:
            # Prepare context for LLM
            analysis_summary = self._prepare_analysis_summary(
                experience_analysis, communication_analysis, culture_analysis
            )
            
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_hr_review_prompt(input_data, analysis_summary)
            
            # Generate review using LLM
            structured_review = await self._make_llm_call(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=HRReview,
                max_tokens=3000
            )
            
            return structured_review
            
        except Exception as e:
            logger.error("LLM HR review generation failed", error=str(e))
            
            # Generate fallback review
            return self._generate_fallback_review(
                experience_analysis, communication_analysis, culture_analysis
            )
    
    def _prepare_analysis_summary(
        self,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any]
    ) -> str:
        """Prepare analysis summary for LLM."""
        
        summary_parts = []
        
        # Experience summary
        if experience_analysis:
            progression_score = experience_analysis.get('progression_score', 0)
            trajectory = experience_analysis.get('career_trajectory', 'unknown')
            years_exp = experience_analysis.get('total_experience_years', 0)
            
            summary_parts.append(f"""
EXPERIENCE ANALYSIS:
- Career progression score: {progression_score}/100
- Career trajectory: {trajectory}
- Total experience: {years_exp:.1f} years
- Stability assessment: {experience_analysis.get('stability_analysis', {}).get('stability_assessment', 'unknown')}
""")
        
        # Communication summary
        if communication_analysis:
            comm_score = communication_analysis.get('overall_score', 0)
            summary_parts.append(f"""
COMMUNICATION ANALYSIS:
- Overall communication score: {comm_score}/100
- Writing quality issues: {communication_analysis.get('writing_quality', {}).get('total_issues', 0)}
- Presentation quality: {communication_analysis.get('presentation_quality', {}).get('presentation_score', 0)}/100
""")
        
        # Culture fit summary
        if culture_analysis:
            culture_score = culture_analysis.get('fit_score', 0)
            profile = culture_analysis.get('culture_profile', {})
            
            summary_parts.append(f"""
CULTURE FIT ANALYSIS:
- Culture fit score: {culture_score}/100
- Primary strengths: {', '.join(profile.get('primary_strengths', []))}
- Profile description: {profile.get('description', 'Not available')}
""")
        
        return '\n'.join(summary_parts)
    
    def _generate_fallback_review(
        self,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any]
    ) -> HRReview:
        """Generate fallback HR review when LLM fails."""
        
        # Calculate technical fit score
        progression_score = experience_analysis.get('progression_score', 50)
        communication_score = communication_analysis.get('overall_score', 50)
        culture_score = culture_analysis.get('fit_score', 50)
        
        technical_fit = (progression_score * 0.5 + communication_score * 0.3 + culture_score * 0.2) / 10
        
        # Determine hire likelihood
        overall_score = (progression_score + communication_score + culture_score) / 3
        
        if overall_score >= 80:
            hire_likelihood = "high"
        elif overall_score >= 60:
            hire_likelihood = "medium"
        else:
            hire_likelihood = "low"
        
        # Generate basic strengths and issues
        strengths = []
        issues = []
        
        if progression_score >= 70:
            strengths.append(HRStrength(
                category="experience",
                description="Strong career progression and experience",
                supporting_evidence=["Consistent career growth pattern"]
            ))
        
        if communication_score < 60:
            issues.append(HRIssue(
                id="communication_001",
                category="communication",
                severity="medium",
                title="Communication presentation needs improvement",
                description="Resume communication and presentation could be enhanced",
                recommendation="Improve resume formatting and content clarity",
                affected_sections=["overall"]
            ))
        
        return HRReview(
            overall_assessment=f"Candidate shows {hire_likelihood} potential based on automated analysis",
            hire_likelihood=hire_likelihood,
            strengths=strengths,
            issues=issues,
            priority_fixes=["Complete detailed manual review"],
            follow_up_questions=["Can you provide more details about your recent experience?"],
            interview_talking_points=["Career progression", "Technical skills", "Communication style"],
            technical_fit=technical_fit,
            experience_level=self._determine_experience_level(experience_analysis),
            culture_fit_indicators=culture_analysis.get('culture_profile', {}).get('primary_strengths', []),
            reviewer_perspective="Automated HR analysis - manual review recommended"
        )
    
    def _determine_experience_level(self, experience_analysis: Dict[str, Any]) -> str:
        """Determine experience level from analysis."""
        years_exp = experience_analysis.get('total_experience_years', 0)
        current_level = experience_analysis.get('seniority_progression', {}).get('current_level', 'mid')
        
        if years_exp < 2:
            return "entry-level"
        elif years_exp < 5:
            return "mid-level"
        elif years_exp < 10:
            return "senior"
        else:
            return "executive"
    
    def _create_candidate_profile(
        self,
        resume_data,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create comprehensive candidate profile."""
        
        profile = {
            'basic_info': {
                'name': resume_data.basics.name if resume_data.basics else 'Not provided',
                'total_experience_years': experience_analysis.get('total_experience_years', 0),
                'current_level': experience_analysis.get('seniority_progression', {}).get('current_level', 'unknown')
            },
            'experience_profile': {
                'career_trajectory': experience_analysis.get('career_trajectory', 'unknown'),
                'progression_score': experience_analysis.get('progression_score', 0),
                'stability_score': experience_analysis.get('stability_analysis', {}).get('stability_score', 0),
                'average_tenure': experience_analysis.get('average_tenure', 0)
            },
            'communication_profile': {
                'overall_score': communication_analysis.get('overall_score', 0),
                'strengths': communication_analysis.get('communication_indicators', {}).get('strong_areas', []),
                'improvement_areas': communication_analysis.get('recommendations', [])
            },
            'culture_profile': {
                'fit_score': culture_analysis.get('fit_score', 0),
                'primary_traits': culture_analysis.get('culture_profile', {}).get('primary_strengths', []),
                'description': culture_analysis.get('culture_profile', {}).get('description', '')
            }
        }
        
        return profile
    
    def _generate_hiring_recommendation(
        self,
        hr_review: HRReview,
        experience_analysis: Dict[str, Any],
        communication_analysis: Dict[str, Any],
        culture_analysis: Dict[str, Any],
        ats_report: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate detailed hiring recommendation."""
        
        # Calculate overall score
        scores = {
            'experience': experience_analysis.get('progression_score', 50),
            'communication': communication_analysis.get('overall_score', 50),
            'culture_fit': culture_analysis.get('fit_score', 50),
            'technical_fit': ats_report.get('overall_score', 50) if ats_report else 50
        }
        
        overall_score = sum(scores.values()) / len(scores)
        
        # Generate recommendation
        if overall_score >= 80:
            recommendation = "strong_hire"
            rationale = "Candidate demonstrates strong qualifications across all areas"
        elif overall_score >= 65:
            recommendation = "hire"
            rationale = "Candidate meets requirements with some areas of strength"
        elif overall_score >= 50:
            recommendation = "conditional_hire"
            rationale = "Candidate has potential but requires careful consideration"
        else:
            recommendation = "no_hire"
            rationale = "Candidate does not meet minimum requirements"
        
        # Identify key decision factors
        decision_factors = []
        
        if scores['experience'] >= 70:
            decision_factors.append("Strong experience and career progression")
        elif scores['experience'] < 50:
            decision_factors.append("Concerns about experience level or progression")
        
        if scores['technical_fit'] >= 70:
            decision_factors.append("Good technical skills match")
        elif scores['technical_fit'] < 50:
            decision_factors.append("Technical skills gap identified")
        
        return {
            'recommendation': recommendation,
            'confidence_level': 'high' if abs(overall_score - 50) > 20 else 'medium',
            'overall_score': overall_score,
            'score_breakdown': scores,
            'rationale': rationale,
            'decision_factors': decision_factors,
            'next_steps': self._suggest_next_steps(recommendation, hr_review)
        }
    
    def _suggest_next_steps(self, recommendation: str, hr_review: HRReview) -> List[str]:
        """Suggest next steps based on recommendation."""
        
        next_steps = []
        
        if recommendation == "strong_hire":
            next_steps = [
                "Proceed with interview process",
                "Prepare competitive offer",
                "Check references",
                "Plan onboarding process"
            ]
        elif recommendation == "hire":
            next_steps = [
                "Conduct thorough interview",
                "Verify key qualifications",
                "Check references carefully",
                "Consider probationary period"
            ]
        elif recommendation == "conditional_hire":
            next_steps = [
                "Address specific concerns in interview",
                "Request additional information or portfolio",
                "Consider skills assessment",
                "Evaluate with multiple interviewers"
            ]
        else:  # no_hire
            next_steps = [
                "Send polite rejection",
                "Provide constructive feedback if requested",
                "Keep profile for future opportunities",
                "Continue candidate search"
            ]
        
        return next_steps
    
    def _generate_onboarding_recommendations(
        self,
        candidate_profile: Dict[str, Any],
        culture_analysis: Dict[str, Any],
        experience_analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate onboarding recommendations for successful integration."""
        
        recommendations = []
        
        # Experience-based recommendations
        experience_level = candidate_profile.get('basic_info', {}).get('current_level', 'unknown')
        
        if experience_level in ['entry', 'entry-level']:
            recommendations.extend([
                "Assign experienced mentor for first 90 days",
                "Provide comprehensive technical training program",
                "Set clear learning goals and milestones"
            ])
        elif experience_level == 'senior':
            recommendations.extend([
                "Introduce to key stakeholders early",
                "Provide high-level project overview",
                "Assign challenging initial project"
            ])
        
        # Culture-based recommendations
        weak_culture_areas = culture_analysis.get('culture_indicators', {}).get('weakest_traits', [])
        
        if 'collaboration' in weak_culture_areas:
            recommendations.append("Include in team activities and collaborative projects early")
        
        if 'communication' in weak_culture_areas:
            recommendations.append("Provide clear communication channels and regular check-ins")
        
        # General recommendations
        recommendations.extend([
            "Schedule regular 1:1 meetings for first 3 months",
            "Provide clear role expectations and success metrics",
            "Introduce to company culture and values"
        ])
        
        return recommendations[:8]  # Limit to most important recommendations
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for HR review."""
        return """You are an expert HR professional conducting a comprehensive candidate review. Your analysis should be thorough, objective, and actionable.

Key responsibilities:
1. Assess candidate fit from HR perspective
2. Evaluate experience quality and progression
3. Identify potential concerns or red flags
4. Provide specific hiring recommendations
5. Generate interview strategy insights

Guidelines:
- Be objective and evidence-based
- Consider both strengths and areas for improvement
- Provide specific, actionable recommendations
- Assess culture fit and team integration potential
- Balance candidate potential with current capabilities

Output should be structured, professional, and actionable for hiring managers."""
    
    def _build_user_prompt(self, input_data: HRInput) -> str:
        """Build user prompt for HR review."""
        return f"""Conduct HR review for candidate applying for: {input_data.job_title or 'Position not specified'}

Review focus areas: {', '.join(input_data.review_focus)}
Detail level: {input_data.detail_level}

Please provide comprehensive HR assessment including strengths, concerns, and hiring recommendation."""
    
    def _build_hr_review_prompt(self, input_data: HRInput, analysis_summary: str) -> str:
        """Build specific prompt for HR review generation."""
        return f"""Based on the following analysis, generate a comprehensive HR review:

{analysis_summary}

JOB CONTEXT:
- Position: {input_data.job_title or 'Not specified'}
- Company culture: {input_data.company_culture or 'Not specified'}
- Team context: {input_data.team_context or 'Not specified'}

REVIEW REQUIREMENTS:
- Focus areas: {', '.join(input_data.review_focus)}
- Detail level: {input_data.detail_level}
- Include interview preparation: {input_data.include_interview_prep}

Please provide a structured HR review with specific strengths, issues, recommendations, and hiring guidance."""