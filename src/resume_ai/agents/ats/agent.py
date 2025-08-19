"""ATS matching agent implementation."""

import asyncio
import time
from typing import Any, Dict, List, Optional, Type, Tuple
from datetime import datetime

from ...core.logging import get_logger
from ...core.exceptions import AgentError
from ...schemas.workflow import AgentType
from ...schemas.agents import (
    ATSReport,
    ATSScoreBreakdown,
    ATSGap,
    ATSEvidence
)
from ..base.agent import BaseAgent
from .schemas import ATSInput, ATSOutput
from .matching import (
    KeywordMatcher,
    SemanticMatcher,
    QuantificationAnalyzer,
    SeniorityMatcher
)

logger = get_logger(__name__)


class RequirementsExtractor:
    """Extract and categorize job requirements."""
    
    def __init__(self):
        self.requirement_patterns = {
            'must_have': [
                r'(?:required|must have|essential|mandatory)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
                r'requirements?:[\s\S]*?(?=\n\n|\n[A-Z]|$)',
            ],
            'nice_to_have': [
                r'(?:preferred|nice to have|bonus|plus|advantage)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
                r'(?:would be great|would be nice)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
            ],
            'responsibilities': [
                r'(?:responsibilities|duties|role)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
                r'you will:[\s\S]*?(?=\n\n|\n[A-Z]|$)',
            ]
        }
    
    def extract_requirements(self, job_description: str) -> Dict[str, List[str]]:
        """Extract categorized requirements from job description."""
        import re
        
        extracted = {
            'must_have': [],
            'nice_to_have': [],
            'responsibilities': [],
            'all_requirements': []
        }
        
        for category, patterns in self.requirement_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, job_description, re.IGNORECASE)
                
                for match in matches:
                    # Split into individual requirements
                    requirements = self._parse_requirement_text(match)
                    extracted[category].extend(requirements)
        
        # Combine all requirements
        extracted['all_requirements'] = (
            extracted['must_have'] + 
            extracted['nice_to_have'] + 
            extracted['responsibilities']
        )
        
        # Remove duplicates while preserving order
        for category in extracted:
            extracted[category] = list(dict.fromkeys(extracted[category]))
        
        return extracted
    
    def _parse_requirement_text(self, text: str) -> List[str]:
        """Parse requirement text into individual items."""
        import re
        
        # Split by bullet points, numbers, or line breaks
        items = []
        
        # Split by common list indicators
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines or headers
            if not line or len(line) < 10:
                continue
            
            # Remove bullet points, numbers, dashes
            cleaned = re.sub(r'^[\d\w]*[\.\)\-\•\*]\s*', '', line)
            
            if cleaned and len(cleaned) > 5:
                items.append(cleaned.strip())
        
        return items


class ATSAgent(BaseAgent[ATSInput, ATSOutput]):
    """Agent for analyzing ATS compatibility and job matching."""
    
    def __init__(self, **kwargs):
        super().__init__(
            agent_type=AgentType.ATS,
            model=kwargs.get('model', 'gpt-4o'),
            temperature=0.2,  # Low temperature for consistent analysis
            max_tokens=4000,  # Higher limit for detailed analysis
            timeout_seconds=90  # Longer timeout for complex matching
        )
        
        # Initialize matching components
        self.keyword_matcher = KeywordMatcher()
        self.semantic_matcher = SemanticMatcher()
        self.quantification_analyzer = QuantificationAnalyzer()
        self.seniority_matcher = SeniorityMatcher()
        self.requirements_extractor = RequirementsExtractor()
        
        logger.info("ATS agent initialized with all matching components")
    
    @property
    def input_schema(self) -> Type[ATSInput]:
        return ATSInput
    
    @property
    def output_schema(self) -> Type[ATSOutput]:
        return ATSOutput
    
    async def _execute_core_logic(self, input_data: ATSInput) -> ATSOutput:
        """Core ATS matching logic implementation."""
        start_time = time.time()
        
        try:
            # Extract text content for analysis
            resume_text = self._extract_resume_text(input_data.resume_data)
            job_text = input_data.job_description
            
            # Run all analyses in parallel for efficiency
            analyses = await asyncio.gather(
                self._analyze_keywords(resume_text, job_text),
                self._analyze_semantics(resume_text, job_text),
                self._analyze_quantification(resume_text),
                self._analyze_seniority(resume_text, job_text),
                self._analyze_requirements(input_data.resume_data, job_text),
                return_exceptions=True
            )
            
            # Handle any exceptions in analyses
            keyword_analysis = analyses[0] if not isinstance(analyses[0], Exception) else {}
            semantic_analysis = analyses[1] if not isinstance(analyses[1], Exception) else {}
            quantification_analysis = analyses[2] if not isinstance(analyses[2], Exception) else {}
            seniority_analysis = analyses[3] if not isinstance(analyses[3], Exception) else {}
            requirements_analysis = analyses[4] if not isinstance(analyses[4], Exception) else {}
            
            # Log any analysis failures
            for i, result in enumerate(analyses):
                if isinstance(result, Exception):
                    analysis_names = ['keyword', 'semantic', 'quantification', 'seniority', 'requirements']
                    logger.error(f"{analysis_names[i]} analysis failed", error=str(result))
            
            # Calculate composite scores
            score_breakdown = self._calculate_score_breakdown(
                keyword_analysis,
                semantic_analysis,
                quantification_analysis,
                seniority_analysis,
                requirements_analysis,
                input_data
            )
            
            # Generate ATS report
            ats_report = await self._generate_ats_report(
                score_breakdown,
                keyword_analysis,
                semantic_analysis,
                requirements_analysis,
                input_data
            )
            
            # Generate optimization recommendations
            optimization_priority, estimated_improvements = self._generate_optimization_recommendations(
                score_breakdown,
                keyword_analysis,
                semantic_analysis,
                requirements_analysis
            )
            
            # Calculate gap analysis
            gap_analysis = self._perform_gap_analysis(
                keyword_analysis,
                requirements_analysis,
                input_data.resume_data
            )
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            logger.info(
                "ATS analysis completed",
                overall_score=ats_report.overall_score,
                grade=ats_report.grade,
                processing_time_ms=processing_time_ms
            )
            
            return ATSOutput(
                ats_report=ats_report,
                keyword_analysis=keyword_analysis,
                semantic_analysis=semantic_analysis,
                gap_analysis=gap_analysis,
                optimization_priority=optimization_priority,
                estimated_improvement=estimated_improvements
            )
            
        except Exception as e:
            logger.error("ATS analysis failed", error=str(e))
            
            # Return failed analysis result
            failed_report = ATSReport(
                overall_score=0.0,
                grade="F",
                score_breakdown=ATSScoreBreakdown(
                    keyword_coverage=0.0,
                    semantic_match=0.0,
                    impact_quantification=0.0,
                    seniority_fit=0.0,
                    hard_requirements=0.0
                ),
                score_weights={
                    "keyword_coverage": input_data.keyword_weight,
                    "semantic_match": input_data.semantic_weight,
                    "impact_quantification": input_data.quantification_weight,
                    "seniority_fit": input_data.seniority_weight,
                    "hard_requirements": input_data.requirements_weight
                },
                top_gaps=[],
                missing_keywords=[],
                missing_skills=[],
                keyword_matches=[],
                semantic_matches=[],
                priority_improvements=["ATS analysis failed - please try again"],
                estimated_score_increase=0.0,
                job_requirements_count=0
            )
            
            return ATSOutput(
                ats_report=failed_report,
                keyword_analysis={},
                semantic_analysis={},
                gap_analysis={},
                optimization_priority=[],
                estimated_improvement={}
            )
    
    def _extract_resume_text(self, resume_data) -> str:
        """Extract text content from resume data."""
        try:
            # Use the JSONResume get_all_text method if available
            if hasattr(resume_data, 'get_all_text'):
                return resume_data.get_all_text()
            
            # Manual text extraction as fallback
            text_parts = []
            
            # Basic info
            if hasattr(resume_data, 'basics') and resume_data.basics:
                basics = resume_data.basics
                if basics.name:
                    text_parts.append(basics.name)
                if basics.label:
                    text_parts.append(basics.label)
                if basics.summary:
                    text_parts.append(basics.summary)
            
            # Work experience
            if hasattr(resume_data, 'work') and resume_data.work:
                for job in resume_data.work:
                    if hasattr(job, 'position'):
                        text_parts.append(job.position)
                    if hasattr(job, 'company'):
                        text_parts.append(job.company)
                    if hasattr(job, 'summary') and job.summary:
                        text_parts.append(job.summary)
                    if hasattr(job, 'highlights'):
                        text_parts.extend(job.highlights)
            
            # Education
            if hasattr(resume_data, 'education') and resume_data.education:
                for edu in resume_data.education:
                    if hasattr(edu, 'institution'):
                        text_parts.append(edu.institution)
                    if hasattr(edu, 'area') and edu.area:
                        text_parts.append(edu.area)
                    if hasattr(edu, 'study_type') and edu.study_type:
                        text_parts.append(edu.study_type)
            
            # Skills
            if hasattr(resume_data, 'skills') and resume_data.skills:
                for skill in resume_data.skills:
                    if hasattr(skill, 'name'):
                        text_parts.append(skill.name)
                    if hasattr(skill, 'keywords'):
                        text_parts.extend(skill.keywords)
            
            return " ".join(filter(None, text_parts))
            
        except Exception as e:
            logger.error("Failed to extract resume text", error=str(e))
            return ""
    
    async def _analyze_keywords(self, resume_text: str, job_text: str) -> Dict[str, Any]:
        """Analyze keyword matching."""
        try:
            resume_keywords = self.keyword_matcher.extract_keywords(resume_text)
            job_keywords = self.keyword_matcher.extract_keywords(job_text)
            
            keyword_score = self.keyword_matcher.calculate_keyword_score(
                resume_keywords, job_keywords
            )
            
            return {
                'resume_keywords': resume_keywords,
                'job_keywords': job_keywords,
                'score_data': keyword_score
            }
            
        except Exception as e:
            logger.error("Keyword analysis failed", error=str(e))
            return {}
    
    async def _analyze_semantics(self, resume_text: str, job_text: str) -> Dict[str, Any]:
        """Analyze semantic similarity."""
        try:
            semantic_score = await self.semantic_matcher.calculate_semantic_score(
                resume_text, job_text
            )
            
            return semantic_score
            
        except Exception as e:
            logger.error("Semantic analysis failed", error=str(e))
            return {'overall_score': 50.0}  # Default neutral score
    
    async def _analyze_quantification(self, resume_text: str) -> Dict[str, Any]:
        """Analyze quantified achievements."""
        try:
            return self.quantification_analyzer.analyze_quantification(resume_text)
            
        except Exception as e:
            logger.error("Quantification analysis failed", error=str(e))
            return {'quantification_score': 30.0}  # Default low score
    
    async def _analyze_seniority(self, resume_text: str, job_text: str) -> Dict[str, Any]:
        """Analyze seniority level matching."""
        try:
            return self.seniority_matcher.analyze_seniority_match(resume_text, job_text)
            
        except Exception as e:
            logger.error("Seniority analysis failed", error=str(e))
            return {'match_score': 50.0}  # Default neutral score
    
    async def _analyze_requirements(self, resume_data, job_text: str) -> Dict[str, Any]:
        """Analyze hard requirements matching."""
        try:
            requirements = self.requirements_extractor.extract_requirements(job_text)
            
            # Check which requirements are met
            resume_text = self._extract_resume_text(resume_data)
            resume_lower = resume_text.lower()
            
            met_requirements = []
            unmet_requirements = []
            
            for req in requirements['must_have']:
                # Simple keyword matching for requirements
                req_words = req.lower().split()
                key_terms = [word for word in req_words if len(word) > 3]
                
                if any(term in resume_lower for term in key_terms):
                    met_requirements.append(req)
                else:
                    unmet_requirements.append(req)
            
            total_requirements = len(requirements['must_have'])
            met_count = len(met_requirements)
            
            requirements_score = (met_count / total_requirements * 100) if total_requirements > 0 else 100.0
            
            return {
                'requirements': requirements,
                'met_requirements': met_requirements,
                'unmet_requirements': unmet_requirements,
                'requirements_score': requirements_score,
                'total_requirements': total_requirements,
                'met_count': met_count
            }
            
        except Exception as e:
            logger.error("Requirements analysis failed", error=str(e))
            return {'requirements_score': 50.0}
    
    def _calculate_score_breakdown(
        self,
        keyword_analysis: Dict[str, Any],
        semantic_analysis: Dict[str, Any],
        quantification_analysis: Dict[str, Any],
        seniority_analysis: Dict[str, Any],
        requirements_analysis: Dict[str, Any],
        input_data: ATSInput
    ) -> ATSScoreBreakdown:
        """Calculate detailed score breakdown."""
        
        # Extract individual scores
        keyword_score = keyword_analysis.get('score_data', {}).get('overall_score', 0.0)
        semantic_score = semantic_analysis.get('overall_score', 0.0)
        quantification_score = quantification_analysis.get('quantification_score', 0.0)
        seniority_score = seniority_analysis.get('match_score', 0.0)
        requirements_score = requirements_analysis.get('requirements_score', 0.0)
        
        return ATSScoreBreakdown(
            keyword_coverage=keyword_score,
            semantic_match=semantic_score,
            impact_quantification=quantification_score,
            seniority_fit=seniority_score,
            hard_requirements=requirements_score
        )
    
    async def _generate_ats_report(
        self,
        score_breakdown: ATSScoreBreakdown,
        keyword_analysis: Dict[str, Any],
        semantic_analysis: Dict[str, Any],
        requirements_analysis: Dict[str, Any],
        input_data: ATSInput
    ) -> ATSReport:
        """Generate comprehensive ATS report."""
        
        # Calculate overall score using weights
        weights = {
            "keyword_coverage": input_data.keyword_weight,
            "semantic_match": input_data.semantic_weight,
            "impact_quantification": input_data.quantification_weight,
            "seniority_fit": input_data.seniority_weight,
            "hard_requirements": input_data.requirements_weight
        }
        
        overall_score = (
            score_breakdown.keyword_coverage * weights["keyword_coverage"] +
            score_breakdown.semantic_match * weights["semantic_match"] +
            score_breakdown.impact_quantification * weights["impact_quantification"] +
            score_breakdown.seniority_fit * weights["seniority_fit"] +
            score_breakdown.hard_requirements * weights["hard_requirements"]
        )
        
        # Determine grade
        grade = self._calculate_grade(overall_score)
        
        # Generate gaps
        top_gaps = self._generate_top_gaps(
            keyword_analysis, requirements_analysis, score_breakdown
        )
        
        # Extract missing items
        missing_keywords = keyword_analysis.get('score_data', {}).get('missing_keywords', [])
        missing_skills = requirements_analysis.get('unmet_requirements', [])
        
        # Generate evidence
        keyword_matches = self._generate_keyword_evidence(keyword_analysis)
        semantic_matches = self._generate_semantic_evidence(semantic_analysis)
        
        # Priority improvements
        priority_improvements = self._generate_priority_improvements(score_breakdown)
        
        # Estimate score increase potential
        estimated_increase = self._estimate_score_increase(score_breakdown, top_gaps)
        
        return ATSReport(
            overall_score=overall_score,
            grade=grade,
            score_breakdown=score_breakdown,
            score_weights=weights,
            top_gaps=top_gaps,
            missing_keywords=missing_keywords[:10],  # Limit to top 10
            missing_skills=missing_skills[:10],
            keyword_matches=keyword_matches,
            semantic_matches=semantic_matches,
            priority_improvements=priority_improvements,
            estimated_score_increase=estimated_increase,
            job_requirements_count=requirements_analysis.get('total_requirements', 0)
        )
    
    def _calculate_grade(self, score: float) -> str:
        """Calculate letter grade from score."""
        if score >= 90:
            return "A+"
        elif score >= 85:
            return "A"
        elif score >= 80:
            return "A-"
        elif score >= 75:
            return "B+"
        elif score >= 70:
            return "B"
        elif score >= 65:
            return "B-"
        elif score >= 60:
            return "C+"
        elif score >= 55:
            return "C"
        elif score >= 50:
            return "C-"
        elif score >= 40:
            return "D"
        else:
            return "F"
    
    def _generate_top_gaps(
        self,
        keyword_analysis: Dict[str, Any],
        requirements_analysis: Dict[str, Any],
        score_breakdown: ATSScoreBreakdown
    ) -> List[ATSGap]:
        """Generate top gaps to address."""
        gaps = []
        
        # Keyword gaps
        missing_keywords = keyword_analysis.get('score_data', {}).get('missing_keywords', [])
        for keyword in missing_keywords[:5]:  # Top 5 missing keywords
            gaps.append(ATSGap(
                type="keyword",
                item=keyword,
                importance="high" if keyword.lower() in ['python', 'java', 'react', 'aws'] else "medium",
                suggestions=[f"Add '{keyword}' to skills section or work experience"],
                evidence=[f"Job description mentions '{keyword}' as requirement"]
            ))
        
        # Requirements gaps
        unmet_requirements = requirements_analysis.get('unmet_requirements', [])
        for req in unmet_requirements[:3]:  # Top 3 unmet requirements
            gaps.append(ATSGap(
                type="requirement",
                item=req[:100],  # Truncate for display
                importance="high",
                suggestions=["Address this requirement in relevant resume section"],
                evidence=["Listed as hard requirement in job description"]
            ))
        
        # Score-based gaps
        if score_breakdown.impact_quantification < 50:
            gaps.append(ATSGap(
                type="quantification",
                item="Lack of quantified achievements",
                importance="high",
                suggestions=[
                    "Add specific metrics and numbers to achievements",
                    "Include percentages, dollar amounts, and timeframes"
                ],
                evidence=["Low quantification score indicates missing metrics"]
            ))
        
        return gaps
    
    def _generate_keyword_evidence(self, keyword_analysis: Dict[str, Any]) -> List[ATSEvidence]:
        """Generate keyword matching evidence."""
        evidence = []
        
        score_data = keyword_analysis.get('score_data', {})
        exact_matches = score_data.get('exact_matches', [])
        
        for match in exact_matches[:5]:  # Top 5 matches
            evidence.append(ATSEvidence(
                resume_spans=[f"Resume contains: {match}"],
                job_spans=[f"Job requires: {match}"],
                similarity_score=1.0,  # Exact match
                keywords=[match]
            ))
        
        return evidence
    
    def _generate_semantic_evidence(self, semantic_analysis: Dict[str, Any]) -> List[ATSEvidence]:
        """Generate semantic matching evidence."""
        evidence = []
        
        top_matches = semantic_analysis.get('top_matches', [])
        
        for match in top_matches[:3]:  # Top 3 semantic matches
            evidence.append(ATSEvidence(
                resume_spans=[match.get('resume_chunk', '')[:100]],
                job_spans=[match.get('job_chunk', '')[:100]],
                similarity_score=match.get('similarity', 0.0),
                keywords=[]
            ))
        
        return evidence
    
    def _generate_priority_improvements(self, score_breakdown: ATSScoreBreakdown) -> List[str]:
        """Generate priority improvement areas."""
        improvements = []
        
        # Check each score component
        scores = {
            'keyword_coverage': score_breakdown.keyword_coverage,
            'semantic_match': score_breakdown.semantic_match,
            'impact_quantification': score_breakdown.impact_quantification,
            'seniority_fit': score_breakdown.seniority_fit,
            'hard_requirements': score_breakdown.hard_requirements
        }
        
        # Sort by lowest score first
        sorted_scores = sorted(scores.items(), key=lambda x: x[1])
        
        improvement_messages = {
            'keyword_coverage': "Add missing keywords and technical skills",
            'semantic_match': "Improve content relevance and context matching",
            'impact_quantification': "Add quantified achievements and metrics",
            'seniority_fit': "Adjust experience level presentation",
            'hard_requirements': "Address missing hard requirements"
        }
        
        for area, score in sorted_scores:
            if score < 70:  # Focus on areas below 70%
                improvements.append(improvement_messages[area])
        
        return improvements[:5]  # Top 5 priorities
    
    def _estimate_score_increase(
        self,
        score_breakdown: ATSScoreBreakdown,
        gaps: List[ATSGap]
    ) -> float:
        """Estimate potential score increase."""
        
        # Calculate improvement potential based on current gaps
        potential_improvements = 0.0
        
        # Keyword improvements
        if score_breakdown.keyword_coverage < 80:
            potential_improvements += (80 - score_breakdown.keyword_coverage) * 0.35
        
        # Semantic improvements
        if score_breakdown.semantic_match < 75:
            potential_improvements += (75 - score_breakdown.semantic_match) * 0.30
        
        # Quantification improvements
        if score_breakdown.impact_quantification < 60:
            potential_improvements += (60 - score_breakdown.impact_quantification) * 0.15
        
        # Requirements improvements
        if score_breakdown.hard_requirements < 90:
            potential_improvements += (90 - score_breakdown.hard_requirements) * 0.10
        
        return min(potential_improvements, 30.0)  # Cap at 30 point improvement
    
    def _generate_optimization_recommendations(
        self,
        score_breakdown: ATSScoreBreakdown,
        keyword_analysis: Dict[str, Any],
        semantic_analysis: Dict[str, Any],
        requirements_analysis: Dict[str, Any]
    ) -> Tuple[List[str], Dict[str, float]]:
        """Generate optimization recommendations and estimates."""
        
        priority = []
        estimates = {}
        
        # Analyze each component for optimization potential
        scores = {
            'keywords': score_breakdown.keyword_coverage,
            'semantics': score_breakdown.semantic_match,
            'quantification': score_breakdown.impact_quantification,
            'requirements': score_breakdown.hard_requirements,
            'seniority': score_breakdown.seniority_fit
        }
        
        # Sort by improvement potential (lowest scores first)
        sorted_areas = sorted(scores.items(), key=lambda x: x[1])
        
        for area, score in sorted_areas:
            if score < 75:  # Areas with significant improvement potential
                if area == 'keywords':
                    priority.append("Optimize keyword density and technical skills")
                    estimates[area] = min(15.0, 80 - score)
                elif area == 'semantics':
                    priority.append("Improve content relevance and context")
                    estimates[area] = min(12.0, 75 - score)
                elif area == 'quantification':
                    priority.append("Add quantified achievements and metrics")
                    estimates[area] = min(20.0, 70 - score)
                elif area == 'requirements':
                    priority.append("Address missing hard requirements")
                    estimates[area] = min(25.0, 90 - score)
                elif area == 'seniority':
                    priority.append("Adjust experience level presentation")
                    estimates[area] = min(10.0, 80 - score)
        
        return priority[:5], estimates  # Top 5 priorities
    
    def _perform_gap_analysis(
        self,
        keyword_analysis: Dict[str, Any],
        requirements_analysis: Dict[str, Any],
        resume_data
    ) -> Dict[str, Any]:
        """Perform detailed gap analysis."""
        
        gap_analysis = {
            'critical_gaps': [],
            'improvement_areas': [],
            'strengths': [],
            'recommendations': []
        }
        
        # Critical gaps (missing hard requirements)
        unmet_requirements = requirements_analysis.get('unmet_requirements', [])
        for req in unmet_requirements:
            gap_analysis['critical_gaps'].append({
                'type': 'missing_requirement',
                'description': req[:150],
                'impact': 'high',
                'action': 'Add relevant experience or skills'
            })
        
        # Missing important keywords
        missing_keywords = keyword_analysis.get('score_data', {}).get('missing_keywords', [])
        important_keywords = [kw for kw in missing_keywords if len(kw) > 2][:10]
        
        for keyword in important_keywords:
            gap_analysis['improvement_areas'].append({
                'type': 'missing_keyword',
                'description': f"Missing keyword: {keyword}",
                'impact': 'medium',
                'action': f"Include '{keyword}' in relevant sections"
            })
        
        # Identify strengths
        exact_matches = keyword_analysis.get('score_data', {}).get('exact_matches', [])
        for match in exact_matches[:5]:
            gap_analysis['strengths'].append({
                'type': 'keyword_match',
                'description': f"Strong match: {match}",
                'impact': 'positive'
            })
        
        # Generate recommendations
        if len(gap_analysis['critical_gaps']) > 0:
            gap_analysis['recommendations'].append(
                "Priority: Address missing hard requirements to meet minimum qualifications"
            )
        
        if len(important_keywords) > 5:
            gap_analysis['recommendations'].append(
                "Add missing technical keywords to improve ATS matching"
            )
        
        gap_analysis['recommendations'].append(
            "Include quantified achievements to demonstrate impact"
        )
        
        return gap_analysis
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for ATS analysis."""
        return """You are an expert ATS (Applicant Tracking System) analyzer. Your task is to provide detailed analysis of how well a resume matches a job description.

Key responsibilities:
1. Analyze keyword matching and coverage
2. Assess semantic similarity and relevance
3. Evaluate quantified achievements and impact metrics
4. Check seniority level alignment
5. Verify hard requirements compliance

Provide actionable insights and specific recommendations for improvement."""
    
    def _build_user_prompt(self, input_data: ATSInput) -> str:
        """Build user prompt for ATS analysis."""
        return f"""Analyze ATS compatibility between resume and job description:

JOB TITLE: {input_data.job_title or 'Not specified'}
COMPANY: {input_data.company_name or 'Not specified'}

Focus on: {', '.join(input_data.focus_areas)}

Provide detailed analysis with specific improvement recommendations."""