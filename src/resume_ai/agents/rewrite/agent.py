"""Rewrite agent implementation for generating resume improvement suggestions."""

import asyncio
import time
import uuid
from typing import Any, Dict, List, Optional, Type, Tuple
from datetime import datetime

from ...core.logging import get_logger
from ...core.exceptions import AgentError
from ...schemas.workflow import AgentType
from ...schemas.agents import (
    RewriteSuggestion,
    RewriteVariant,
    JSONPatchOperation
)
from ..base.agent import BaseAgent
from .schemas import RewriteInput, RewriteOutput
from .optimizers import KeywordOptimizer, ImpactEnhancer, ClarityImprover

logger = get_logger(__name__)


class PatchGenerator:
    """Generate JSON Patch operations for resume updates."""
    
    def __init__(self):
        self.operation_types = ['replace', 'add', 'remove', 'move', 'copy', 'test']
    
    def generate_patches(
        self,
        section_type: str,
        section_index: int,
        field_path: str,
        original_value: str,
        new_value: str,
        item_id: Optional[str] = None
    ) -> List[JSONPatchOperation]:
        """Generate JSON patch operations for a specific change."""
        
        patches = []
        
        # Construct the JSON path
        if item_id:
            # For specific items within arrays (e.g., work experience entries)
            base_path = f"/{section_type}"
            
            # Find the array index for the item with this ID
            item_path = f"{base_path}/{section_index}/{field_path}"
        else:
            # For direct field updates
            item_path = f"/{section_type}/{field_path}"
        
        # Create replace operation
        patch = JSONPatchOperation(
            op="replace",
            path=item_path,
            value=new_value
        )
        
        patches.append(patch)
        
        return patches
    
    def generate_addition_patch(
        self,
        section_type: str,
        field_path: str,
        new_value: Any
    ) -> JSONPatchOperation:
        """Generate patch for adding new content."""
        
        return JSONPatchOperation(
            op="add",
            path=f"/{section_type}/{field_path}",
            value=new_value
        )
    
    def generate_removal_patch(
        self,
        section_type: str,
        field_path: str
    ) -> JSONPatchOperation:
        """Generate patch for removing content."""
        
        return JSONPatchOperation(
            op="remove",
            path=f"/{section_type}/{field_path}"
        )


class ContentAnalyzer:
    """Analyze resume content to identify optimization opportunities."""
    
    def __init__(self):
        self.section_priorities = {
            'work': 1.0,      # Highest priority
            'summary': 0.9,
            'skills': 0.8,
            'projects': 0.7,
            'education': 0.6,
            'certifications': 0.5,
            'volunteer': 0.4,
            'interests': 0.3   # Lowest priority
        }
    
    def analyze_optimization_opportunities(
        self,
        resume_data,
        ats_report: Optional[Dict[str, Any]] = None,
        hr_feedback: Optional[Dict[str, Any]] = None,
        target_keywords: List[str] = None
    ) -> Dict[str, Any]:
        """Analyze resume for optimization opportunities."""
        
        try:
            opportunities = {
                'section_opportunities': {},
                'global_opportunities': [],
                'priority_scores': {},
                'impact_potential': {}
            }
            
            # Analyze each section
            for section_name in self.section_priorities.keys():
                section_data = getattr(resume_data, section_name, None)
                
                if section_data:
                    section_analysis = self._analyze_section(
                        section_name, section_data, ats_report, hr_feedback, target_keywords
                    )
                    opportunities['section_opportunities'][section_name] = section_analysis
            
            # Identify global opportunities
            opportunities['global_opportunities'] = self._identify_global_opportunities(
                resume_data, ats_report, hr_feedback
            )
            
            # Calculate priority scores
            opportunities['priority_scores'] = self._calculate_priority_scores(
                opportunities['section_opportunities']
            )
            
            # Estimate impact potential
            opportunities['impact_potential'] = self._estimate_impact_potential(
                opportunities, ats_report
            )
            
            return opportunities
            
        except Exception as e:
            logger.error("Content analysis failed", error=str(e))
            return {}
    
    def _analyze_section(
        self,
        section_name: str,
        section_data: Any,
        ats_report: Optional[Dict[str, Any]],
        hr_feedback: Optional[Dict[str, Any]],
        target_keywords: List[str]
    ) -> Dict[str, Any]:
        """Analyze a specific resume section."""
        
        analysis = {
            'content_quality': 0.0,
            'keyword_optimization': 0.0,
            'improvement_potential': 0.0,
            'specific_issues': [],
            'recommendations': []
        }
        
        if section_name == 'work':
            analysis = self._analyze_work_section(section_data, ats_report, target_keywords)
        elif section_name == 'summary':
            analysis = self._analyze_summary_section(section_data, target_keywords)
        elif section_name == 'skills':
            analysis = self._analyze_skills_section(section_data, ats_report, target_keywords)
        elif section_name == 'projects':
            analysis = self._analyze_projects_section(section_data, target_keywords)
        
        return analysis
    
    def _analyze_work_section(
        self,
        work_data: List,
        ats_report: Optional[Dict[str, Any]],
        target_keywords: List[str]
    ) -> Dict[str, Any]:
        """Analyze work experience section."""
        
        analysis = {
            'content_quality': 0.0,
            'keyword_optimization': 0.0,
            'improvement_potential': 0.0,
            'specific_issues': [],
            'recommendations': []
        }
        
        if not work_data:
            analysis['specific_issues'].append("No work experience provided")
            analysis['recommendations'].append("Add work experience entries")
            return analysis
        
        total_score = 0
        item_count = 0
        
        for work_item in work_data:
            item_score = 0
            
            # Check for highlights/bullet points
            if hasattr(work_item, 'highlights') and work_item.highlights:
                item_score += 30
                
                # Check for quantification in highlights
                quantified_count = sum(
                    1 for highlight in work_item.highlights
                    if self._has_quantification(highlight)
                )
                
                if quantified_count > 0:
                    item_score += 20 * (quantified_count / len(work_item.highlights))
                else:
                    analysis['specific_issues'].append(f"No quantified achievements in {work_item.position}")
                    analysis['recommendations'].append("Add specific metrics and numbers to achievements")
            else:
                analysis['specific_issues'].append(f"No highlights/achievements for {work_item.position}")
                analysis['recommendations'].append("Add bullet points describing key achievements")
            
            # Check for complete information
            if work_item.start_date and work_item.position and (work_item.company or work_item.name):
                item_score += 20
            else:
                analysis['specific_issues'].append(f"Incomplete information for {work_item.position}")
            
            # Check for keyword presence if target keywords provided
            if target_keywords:
                work_text = f"{work_item.position} {work_item.summary or ''} {' '.join(work_item.highlights or [])}"
                keyword_matches = sum(1 for keyword in target_keywords if keyword.lower() in work_text.lower())
                
                if keyword_matches > 0:
                    item_score += 30 * (keyword_matches / len(target_keywords))
                
            total_score += item_score
            item_count += 1
        
        analysis['content_quality'] = (total_score / item_count) if item_count > 0 else 0
        analysis['improvement_potential'] = 100 - analysis['content_quality']
        
        return analysis
    
    def _analyze_summary_section(
        self,
        summary_data: Any,
        target_keywords: List[str]
    ) -> Dict[str, Any]:
        """Analyze summary/objective section."""
        
        analysis = {
            'content_quality': 0.0,
            'keyword_optimization': 0.0,
            'improvement_potential': 0.0,
            'specific_issues': [],
            'recommendations': []
        }
        
        if not summary_data or not hasattr(summary_data, 'summary') or not summary_data.summary:
            analysis['specific_issues'].append("No professional summary provided")
            analysis['recommendations'].append("Add a compelling professional summary")
            return analysis
        
        summary_text = summary_data.summary
        score = 0
        
        # Check length (optimal: 50-150 words)
        word_count = len(summary_text.split())
        if 50 <= word_count <= 150:
            score += 30
        elif 30 <= word_count <= 200:
            score += 20
        else:
            analysis['specific_issues'].append(f"Summary length ({word_count} words) not optimal")
            analysis['recommendations'].append("Aim for 50-150 words in professional summary")
        
        # Check for keyword presence
        if target_keywords:
            keyword_matches = sum(1 for keyword in target_keywords if keyword.lower() in summary_text.lower())
            keyword_score = (keyword_matches / len(target_keywords)) * 40
            score += keyword_score
            
            if keyword_score < 20:
                analysis['recommendations'].append("Include more relevant keywords in summary")
        
        # Check for quantification
        if self._has_quantification(summary_text):
            score += 30
        else:
            analysis['recommendations'].append("Add quantified achievements to summary")
        
        analysis['content_quality'] = score
        analysis['improvement_potential'] = 100 - score
        
        return analysis
    
    def _analyze_skills_section(
        self,
        skills_data: List,
        ats_report: Optional[Dict[str, Any]],
        target_keywords: List[str]
    ) -> Dict[str, Any]:
        """Analyze skills section."""
        
        analysis = {
            'content_quality': 0.0,
            'keyword_optimization': 0.0,
            'improvement_potential': 0.0,
            'specific_issues': [],
            'recommendations': []
        }
        
        if not skills_data:
            analysis['specific_issues'].append("No skills section provided")
            analysis['recommendations'].append("Add a comprehensive skills section")
            return analysis
        
        # Get all skill names
        all_skills = []
        for skill in skills_data:
            if hasattr(skill, 'name'):
                all_skills.append(skill.name)
            if hasattr(skill, 'keywords'):
                all_skills.extend(skill.keywords)
        
        score = 0
        
        # Check skill count (optimal: 8-20 skills)
        if 8 <= len(all_skills) <= 20:
            score += 40
        elif 5 <= len(all_skills) <= 30:
            score += 25
        else:
            analysis['specific_issues'].append(f"Skills count ({len(all_skills)}) not optimal")
            analysis['recommendations'].append("Include 8-20 relevant technical skills")
        
        # Check for target keyword coverage
        if target_keywords:
            skill_names_lower = [skill.lower() for skill in all_skills]
            keyword_matches = sum(1 for keyword in target_keywords if keyword.lower() in skill_names_lower)
            
            if keyword_matches > 0:
                score += 60 * (keyword_matches / len(target_keywords))
            else:
                analysis['recommendations'].append("Add missing technical skills from job requirements")
        
        analysis['content_quality'] = score
        analysis['improvement_potential'] = 100 - score
        
        return analysis
    
    def _analyze_projects_section(
        self,
        projects_data: List,
        target_keywords: List[str]
    ) -> Dict[str, Any]:
        """Analyze projects section."""
        
        analysis = {
            'content_quality': 0.0,
            'keyword_optimization': 0.0,
            'improvement_potential': 0.0,
            'specific_issues': [],
            'recommendations': []
        }
        
        if not projects_data:
            analysis['specific_issues'].append("No projects section provided")
            analysis['recommendations'].append("Add relevant projects to showcase skills")
            return analysis
        
        total_score = 0
        
        for project in projects_data:
            project_score = 0
            
            # Check for description
            if hasattr(project, 'description') and project.description:
                project_score += 25
            
            # Check for highlights
            if hasattr(project, 'highlights') and project.highlights:
                project_score += 25
                
                # Check for quantification
                quantified = sum(1 for highlight in project.highlights if self._has_quantification(highlight))
                if quantified > 0:
                    project_score += 25
            
            # Check for technologies/keywords
            if hasattr(project, 'keywords') and project.keywords:
                project_score += 25
            
            total_score += project_score
        
        analysis['content_quality'] = total_score / len(projects_data) if projects_data else 0
        analysis['improvement_potential'] = 100 - analysis['content_quality']
        
        return analysis
    
    def _has_quantification(self, text: str) -> bool:
        """Check if text contains quantifiable metrics."""
        import re
        
        patterns = [
            r'\d+%',
            r'\$\d+',
            r'\d+[kKmM]',
            r'\d+x',
            r'\d+\+',
            r'\d+ (users?|customers?|projects?|teams?|members?)'
        ]
        
        return any(re.search(pattern, text) for pattern in patterns)
    
    def _identify_global_opportunities(
        self,
        resume_data,
        ats_report: Optional[Dict[str, Any]],
        hr_feedback: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify global optimization opportunities."""
        
        opportunities = []
        
        # Check overall ATS score
        if ats_report:
            overall_score = ats_report.get('overall_score', 0)
            
            if overall_score < 70:
                opportunities.append({
                    'type': 'ats_optimization',
                    'priority': 'high',
                    'description': f"ATS score ({overall_score}%) needs improvement",
                    'impact': 'high'
                })
        
        # Check for missing sections
        critical_sections = ['work', 'skills']
        for section in critical_sections:
            if not hasattr(resume_data, section) or not getattr(resume_data, section):
                opportunities.append({
                    'type': 'missing_section',
                    'priority': 'high',
                    'description': f"Missing critical section: {section}",
                    'impact': 'high'
                })
        
        return opportunities
    
    def _calculate_priority_scores(self, section_opportunities: Dict[str, Any]) -> Dict[str, float]:
        """Calculate priority scores for each section."""
        
        priority_scores = {}
        
        for section_name, analysis in section_opportunities.items():
            section_priority = self.section_priorities.get(section_name, 0.5)
            improvement_potential = analysis.get('improvement_potential', 0)
            
            # Priority = section importance * improvement potential
            priority_score = section_priority * improvement_potential
            priority_scores[section_name] = priority_score
        
        return priority_scores
    
    def _estimate_impact_potential(
        self,
        opportunities: Dict[str, Any],
        ats_report: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Estimate the impact potential of optimizations."""
        
        impact_potential = {
            'ats_score_improvement': 0.0,
            'readability_improvement': 0.0,
            'keyword_optimization': 0.0,
            'overall_impact': 0.0
        }
        
        # Base estimates on section improvement potential
        section_opportunities = opportunities.get('section_opportunities', {})
        
        total_improvement = sum(
            analysis.get('improvement_potential', 0)
            for analysis in section_opportunities.values()
        )
        
        section_count = len(section_opportunities)
        
        if section_count > 0:
            avg_improvement = total_improvement / section_count
            
            # Estimate ATS score improvement (conservative estimate)
            impact_potential['ats_score_improvement'] = min(25.0, avg_improvement * 0.3)
            
            # Estimate readability improvement
            impact_potential['readability_improvement'] = min(30.0, avg_improvement * 0.4)
            
            # Estimate keyword optimization
            impact_potential['keyword_optimization'] = min(20.0, avg_improvement * 0.25)
            
            # Overall impact
            impact_potential['overall_impact'] = (
                impact_potential['ats_score_improvement'] +
                impact_potential['readability_improvement'] +
                impact_potential['keyword_optimization']
            ) / 3
        
        return impact_potential


class RewriteAgent(BaseAgent[RewriteInput, RewriteOutput]):
    """Agent for generating resume rewrite suggestions and improvements."""
    
    def __init__(self, **kwargs):
        super().__init__(
            agent_type=AgentType.REWRITE,
            model=kwargs.get('model', 'gpt-4o'),
            temperature=0.4,  # Moderate creativity for rewriting
            max_tokens=4000,  # Higher limit for multiple suggestions
            timeout_seconds=120  # Longer timeout for complex rewriting
        )
        
        # Initialize optimization components
        self.keyword_optimizer = KeywordOptimizer()
        self.impact_enhancer = ImpactEnhancer()
        self.clarity_improver = ClarityImprover()
        self.content_analyzer = ContentAnalyzer()
        self.patch_generator = PatchGenerator()
        
        logger.info("Rewrite agent initialized with all optimization components")
    
    @property
    def input_schema(self) -> Type[RewriteInput]:
        return RewriteInput
    
    @property
    def output_schema(self) -> Type[RewriteOutput]:
        return RewriteOutput
    
    async def _execute_core_logic(self, input_data: RewriteInput) -> RewriteOutput:
        """Core rewrite logic implementation."""
        start_time = time.time()
        
        try:
            # Analyze content for optimization opportunities
            optimization_analysis = self.content_analyzer.analyze_optimization_opportunities(
                input_data.resume_data,
                input_data.ats_report,
                input_data.hr_feedback,
                input_data.target_keywords
            )
            
            # Generate rewrite suggestions for each focus section
            all_suggestions = []
            
            for section_name in input_data.focus_sections:
                section_data = getattr(input_data.resume_data, section_name, None)
                
                if section_data:
                    suggestions = await self._generate_section_suggestions(
                        section_name,
                        section_data,
                        input_data,
                        optimization_analysis
                    )
                    all_suggestions.extend(suggestions)
            
            # Prioritize suggestions
            prioritized_suggestions = self._prioritize_suggestions(
                all_suggestions, optimization_analysis
            )
            
            # Calculate impact assessment
            impact_assessment = self._calculate_impact_assessment(
                prioritized_suggestions, optimization_analysis
            )
            
            # Identify high priority and quick wins
            high_priority, quick_wins = self._categorize_suggestions(prioritized_suggestions)
            
            # Generate summary
            rewrite_summary = self._generate_rewrite_summary(
                prioritized_suggestions, impact_assessment
            )
            
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            logger.info(
                "Rewrite suggestions generated",
                suggestion_count=len(prioritized_suggestions),
                high_priority_count=len(high_priority),
                quick_wins_count=len(quick_wins),
                processing_time_ms=processing_time_ms
            )
            
            return RewriteOutput(
                suggestions=prioritized_suggestions,
                optimization_analysis=optimization_analysis,
                impact_assessment=impact_assessment,
                high_priority_suggestions=high_priority,
                quick_wins=quick_wins,
                rewrite_summary=rewrite_summary
            )
            
        except Exception as e:
            logger.error("Rewrite generation failed", error=str(e))
            
            # Return minimal output on failure
            return RewriteOutput(
                suggestions=[],
                optimization_analysis={'error': str(e)},
                impact_assessment={'error': str(e)},
                high_priority_suggestions=[],
                quick_wins=[],
                rewrite_summary={'error': 'Rewrite generation failed'}
            )
    
    async def _generate_section_suggestions(
        self,
        section_name: str,
        section_data: Any,
        input_data: RewriteInput,
        optimization_analysis: Dict[str, Any]
    ) -> List[RewriteSuggestion]:
        """Generate rewrite suggestions for a specific section."""
        
        suggestions = []
        
        try:
            if section_name == 'work':
                suggestions = await self._generate_work_suggestions(
                    section_data, input_data, optimization_analysis
                )
            elif section_name == 'summary':
                suggestions = await self._generate_summary_suggestions(
                    section_data, input_data, optimization_analysis
                )
            elif section_name == 'skills':
                suggestions = await self._generate_skills_suggestions(
                    section_data, input_data, optimization_analysis
                )
            elif section_name == 'projects':
                suggestions = await self._generate_projects_suggestions(
                    section_data, input_data, optimization_analysis
                )
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Failed to generate {section_name} suggestions", error=str(e))
            return []
    
    async def _generate_work_suggestions(
        self,
        work_data: List,
        input_data: RewriteInput,
        optimization_analysis: Dict[str, Any]
    ) -> List[RewriteSuggestion]:
        """Generate suggestions for work experience section."""
        
        suggestions = []
        
        for i, work_item in enumerate(work_data):
            if not hasattr(work_item, 'highlights') or not work_item.highlights:
                continue
            
            for j, highlight in enumerate(work_item.highlights):
                # Generate enhanced versions using optimizers
                keyword_optimization = self.keyword_optimizer.optimize_for_keywords(
                    highlight, input_data.target_keywords
                )
                
                impact_enhancement = self.impact_enhancer.enhance_bullet_points([highlight])
                clarity_improvement = self.clarity_improver.improve_clarity(highlight)
                
                # Create variants based on optimization goals
                variants = []
                
                # Variant 1: Keyword optimized
                if ('ats_optimization' in input_data.optimization_goals and 
                    keyword_optimization.get('optimization_suggestions')):
                    
                    keyword_variant = await self._create_keyword_variant(
                        highlight, keyword_optimization, input_data
                    )
                    if keyword_variant:
                        variants.append(keyword_variant)
                
                # Variant 2: Impact enhanced
                if ('impact_enhancement' in input_data.optimization_goals and 
                    impact_enhancement):
                    
                    impact_variant = await self._create_impact_variant(
                        highlight, impact_enhancement[0], input_data
                    )
                    if impact_variant:
                        variants.append(impact_variant)
                
                # Variant 3: Clarity improved
                if ('clarity_improvement' in input_data.optimization_goals and 
                    clarity_improvement.get('improved_versions')):
                    
                    clarity_variant = await self._create_clarity_variant(
                        highlight, clarity_improvement, input_data
                    )
                    if clarity_variant:
                        variants.append(clarity_variant)
                
                # Create suggestion if we have variants
                if variants:
                    suggestion = RewriteSuggestion(
                        section_id=f"work_{i}",
                        bullet_id=f"highlight_{j}",
                        variants=variants[:input_data.max_variants_per_item],
                        recommended_variant=0,  # First variant is typically best
                        json_patches=self.patch_generator.generate_patches(
                            "work", i, f"highlights/{j}", highlight, variants[0].rewritten_text, work_item.id
                        ),
                        rationale=f"Enhanced bullet point for {work_item.position} to improve ATS matching and impact",
                        target_keywords=input_data.target_keywords,
                        ats_impact=f"Expected to improve keyword matching by {len(input_data.target_keywords)} terms",
                        confidence_score=0.85,
                        requires_user_confirmation=input_data.require_user_approval,
                        agent_reasoning="Based on keyword analysis, impact enhancement, and clarity optimization"
                    )
                    
                    suggestions.append(suggestion)
        
        return suggestions
    
    async def _create_keyword_variant(
        self,
        original_text: str,
        keyword_optimization: Dict[str, Any],
        input_data: RewriteInput
    ) -> Optional[RewriteVariant]:
        """Create a keyword-optimized variant."""
        
        try:
            # Use LLM to intelligently integrate keywords
            system_prompt = self._build_keyword_optimization_prompt()
            user_prompt = f"""
Original text: {original_text}

Target keywords to integrate: {', '.join(input_data.target_keywords)}

Optimization suggestions: {keyword_optimization.get('optimization_suggestions', [])}

Please rewrite this bullet point to naturally integrate the missing keywords while maintaining accuracy and impact.
"""
            
            rewritten_text = await self._make_llm_call(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=200
            )
            
            if rewritten_text and rewritten_text != original_text:
                return RewriteVariant(
                    original_text=original_text,
                    rewritten_text=rewritten_text,
                    improvements=["Integrated target keywords", "Improved ATS compatibility"],
                    added_keywords=input_data.target_keywords,
                    quantification_added=False,
                    impact_score=7.5
                )
            
        except Exception as e:
            logger.error("Keyword variant creation failed", error=str(e))
        
        return None
    
    async def _create_impact_variant(
        self,
        original_text: str,
        impact_enhancement: Dict[str, Any],
        input_data: RewriteInput
    ) -> Optional[RewriteVariant]:
        """Create an impact-enhanced variant."""
        
        enhanced_versions = impact_enhancement.get('enhanced_versions', [])
        
        if enhanced_versions:
            best_version = enhanced_versions[0]  # Take the first/best version
            
            return RewriteVariant(
                original_text=original_text,
                rewritten_text=best_version['text'],
                improvements=best_version['changes'],
                added_keywords=[],
                quantification_added='quantification' in best_version['enhancement_type'],
                impact_score=best_version['impact_score']
            )
        
        return None
    
    async def _create_clarity_variant(
        self,
        original_text: str,
        clarity_improvement: Dict[str, Any],
        input_data: RewriteInput
    ) -> Optional[RewriteVariant]:
        """Create a clarity-improved variant."""
        
        improved_versions = clarity_improvement.get('improved_versions', [])
        
        if improved_versions:
            best_version = improved_versions[0]
            
            return RewriteVariant(
                original_text=original_text,
                rewritten_text=best_version['text'],
                improvements=[best_version['description']],
                added_keywords=[],
                quantification_added=False,
                impact_score=6.5
            )
        
        return None
    
    async def _generate_summary_suggestions(
        self,
        summary_data: Any,
        input_data: RewriteInput,
        optimization_analysis: Dict[str, Any]
    ) -> List[RewriteSuggestion]:
        """Generate suggestions for summary section."""
        
        suggestions = []
        
        if not hasattr(summary_data, 'summary') or not summary_data.summary:
            return suggestions
        
        original_summary = summary_data.summary
        
        # Generate enhanced summary using LLM
        try:
            system_prompt = self._build_summary_optimization_prompt()
            user_prompt = f"""
Current summary: {original_summary}

Target keywords: {', '.join(input_data.target_keywords)}
Target role: {input_data.target_role or 'Not specified'}

Please create 2-3 improved versions of this professional summary that:
1. Include relevant keywords naturally
2. Are 50-150 words
3. Highlight key achievements
4. Are compelling and professional
"""
            
            enhanced_summaries = await self._make_llm_call(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=600
            )
            
            if enhanced_summaries:
                # Parse the response to extract multiple versions
                summary_versions = self._parse_summary_versions(enhanced_summaries)
                
                variants = []
                for i, version in enumerate(summary_versions[:input_data.max_variants_per_item]):
                    variants.append(RewriteVariant(
                        original_text=original_summary,
                        rewritten_text=version,
                        improvements=["Enhanced keyword integration", "Improved professional impact"],
                        added_keywords=input_data.target_keywords,
                        quantification_added=self._has_quantification(version),
                        impact_score=8.0
                    ))
                
                if variants:
                    suggestion = RewriteSuggestion(
                        section_id="basics",
                        bullet_id="summary",
                        variants=variants,
                        recommended_variant=0,
                        json_patches=self.patch_generator.generate_patches(
                            "basics", 0, "summary", original_summary, variants[0].rewritten_text
                        ),
                        rationale="Enhanced professional summary for better keyword matching and impact",
                        target_keywords=input_data.target_keywords,
                        ats_impact="Improved keyword density and professional presentation",
                        confidence_score=0.9,
                        requires_user_confirmation=input_data.require_user_approval,
                        agent_reasoning="Optimized summary for ATS compatibility and professional impact"
                    )
                    
                    suggestions.append(suggestion)
        
        except Exception as e:
            logger.error("Summary suggestion generation failed", error=str(e))
        
        return suggestions
    
    async def _generate_skills_suggestions(
        self,
        skills_data: List,
        input_data: RewriteInput,
        optimization_analysis: Dict[str, Any]
    ) -> List[RewriteSuggestion]:
        """Generate suggestions for skills section."""
        
        suggestions = []
        
        # Identify missing keywords that could be added as skills
        existing_skills = []
        for skill in skills_data:
            if hasattr(skill, 'name'):
                existing_skills.append(skill.name)
            if hasattr(skill, 'keywords'):
                existing_skills.extend(skill.keywords)
        
        missing_keywords = [
            keyword for keyword in input_data.target_keywords
            if keyword.lower() not in [skill.lower() for skill in existing_skills]
        ]
        
        if missing_keywords:
            # Create suggestion to add missing skills
            variants = [RewriteVariant(
                original_text="Current skills list",
                rewritten_text=f"Add skills: {', '.join(missing_keywords)}",
                improvements=["Added missing technical skills from job requirements"],
                added_keywords=missing_keywords,
                quantification_added=False,
                impact_score=7.0
            )]
            
            suggestion = RewriteSuggestion(
                section_id="skills",
                bullet_id="skills_addition",
                variants=variants,
                recommended_variant=0,
                json_patches=[self.patch_generator.generate_addition_patch(
                    "skills", "-", {
                        "name": "Additional Skills",
                        "keywords": missing_keywords
                    }
                )],
                rationale="Add missing skills to improve ATS keyword matching",
                target_keywords=missing_keywords,
                ats_impact=f"Expected to improve keyword coverage by {len(missing_keywords)} terms",
                confidence_score=0.8,
                requires_user_confirmation=input_data.require_user_approval,
                agent_reasoning="Identified missing skills from job requirements analysis"
            )
            
            suggestions.append(suggestion)
        
        return suggestions
    
    async def _generate_projects_suggestions(
        self,
        projects_data: List,
        input_data: RewriteInput,
        optimization_analysis: Dict[str, Any]
    ) -> List[RewriteSuggestion]:
        """Generate suggestions for projects section."""
        
        suggestions = []
        
        for i, project in enumerate(projects_data):
            if hasattr(project, 'highlights') and project.highlights:
                # Similar to work experience, enhance project highlights
                for j, highlight in enumerate(project.highlights):
                    if len(highlight.split()) < 8:  # Only enhance short highlights
                        
                        try:
                            system_prompt = self._build_project_enhancement_prompt()
                            user_prompt = f"""
Project: {project.name}
Current highlight: {highlight}
Target keywords: {', '.join(input_data.target_keywords)}

Please enhance this project highlight to be more impactful and include relevant keywords.
"""
                            
                            enhanced_highlight = await self._make_llm_call(
                                system_prompt=system_prompt,
                                user_prompt=user_prompt,
                                max_tokens=150
                            )
                            
                            if enhanced_highlight and enhanced_highlight != highlight:
                                variant = RewriteVariant(
                                    original_text=highlight,
                                    rewritten_text=enhanced_highlight,
                                    improvements=["Enhanced project impact", "Added technical details"],
                                    added_keywords=[],
                                    quantification_added=self._has_quantification(enhanced_highlight),
                                    impact_score=6.5
                                )
                                
                                suggestion = RewriteSuggestion(
                                    section_id=f"projects_{i}",
                                    bullet_id=f"highlight_{j}",
                                    variants=[variant],
                                    recommended_variant=0,
                                    json_patches=self.patch_generator.generate_patches(
                                        "projects", i, f"highlights/{j}", highlight, enhanced_highlight, project.name
                                    ),
                                    rationale=f"Enhanced project highlight for {project.name}",
                                    target_keywords=input_data.target_keywords,
                                    ats_impact="Improved technical keyword presence",
                                    confidence_score=0.75,
                                    requires_user_confirmation=input_data.require_user_approval,
                                    agent_reasoning="Enhanced project description for better technical showcase"
                                )
                                
                                suggestions.append(suggestion)
                        
                        except Exception as e:
                            logger.error("Project suggestion generation failed", error=str(e))
        
        return suggestions
    
    def _prioritize_suggestions(
        self,
        suggestions: List[RewriteSuggestion],
        optimization_analysis: Dict[str, Any]
    ) -> List[RewriteSuggestion]:
        """Prioritize suggestions based on impact and importance."""
        
        def calculate_priority_score(suggestion: RewriteSuggestion) -> float:
            # Base score from confidence
            score = suggestion.confidence_score * 100
            
            # Boost score for high-impact variants
            if suggestion.variants:
                max_impact = max(variant.impact_score for variant in suggestion.variants)
                score += max_impact * 10
            
            # Boost score for work experience (highest priority section)
            if suggestion.section_id.startswith('work'):
                score += 20
            elif suggestion.section_id == 'basics':  # Summary
                score += 15
            elif suggestion.section_id == 'skills':
                score += 10
            
            # Boost score for keyword additions
            total_keywords = sum(len(variant.added_keywords) for variant in suggestion.variants)
            score += total_keywords * 5
            
            return score
        
        # Sort by priority score (highest first)
        return sorted(suggestions, key=calculate_priority_score, reverse=True)
    
    def _calculate_impact_assessment(
        self,
        suggestions: List[RewriteSuggestion],
        optimization_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate expected impact of all suggestions."""
        
        impact_assessment = {
            'total_suggestions': len(suggestions),
            'keyword_additions': 0,
            'quantification_additions': 0,
            'estimated_ats_improvement': 0.0,
            'sections_affected': set(),
            'implementation_complexity': 'medium'
        }
        
        for suggestion in suggestions:
            impact_assessment['sections_affected'].add(suggestion.section_id.split('_')[0])
            
            for variant in suggestion.variants:
                impact_assessment['keyword_additions'] += len(variant.added_keywords)
                if variant.quantification_added:
                    impact_assessment['quantification_additions'] += 1
        
        # Convert set to list for JSON serialization
        impact_assessment['sections_affected'] = list(impact_assessment['sections_affected'])
        
        # Estimate ATS improvement (conservative estimate)
        keyword_boost = min(15.0, impact_assessment['keyword_additions'] * 2)
        quantification_boost = min(10.0, impact_assessment['quantification_additions'] * 3)
        impact_assessment['estimated_ats_improvement'] = keyword_boost + quantification_boost
        
        # Assess implementation complexity
        if len(suggestions) <= 5:
            impact_assessment['implementation_complexity'] = 'low'
        elif len(suggestions) <= 15:
            impact_assessment['implementation_complexity'] = 'medium'
        else:
            impact_assessment['implementation_complexity'] = 'high'
        
        return impact_assessment
    
    def _categorize_suggestions(
        self,
        suggestions: List[RewriteSuggestion]
    ) -> Tuple[List[str], List[str]]:
        """Categorize suggestions into high priority and quick wins."""
        
        high_priority = []
        quick_wins = []
        
        for suggestion in suggestions:
            suggestion_id = f"{suggestion.section_id}_{suggestion.bullet_id}"
            
            # High priority: high confidence and high impact
            if (suggestion.confidence_score >= 0.8 and 
                suggestion.variants and 
                max(v.impact_score for v in suggestion.variants) >= 8.0):
                high_priority.append(suggestion_id)
            
            # Quick wins: simple changes with good impact
            if (suggestion.section_id == 'skills' or  # Skills additions are usually quick
                (suggestion.variants and 
                 len(suggestion.variants[0].improvements) == 1 and  # Single improvement
                 suggestion.variants[0].impact_score >= 6.0)):
                quick_wins.append(suggestion_id)
        
        return high_priority, quick_wins
    
    def _generate_rewrite_summary(
        self,
        suggestions: List[RewriteSuggestion],
        impact_assessment: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate summary of all rewrite suggestions."""
        
        summary = {
            'total_suggestions': len(suggestions),
            'sections_optimized': len(impact_assessment['sections_affected']),
            'expected_improvements': {
                'ats_score': impact_assessment['estimated_ats_improvement'],
                'keyword_coverage': impact_assessment['keyword_additions'],
                'quantified_achievements': impact_assessment['quantification_additions']
            },
            'implementation_effort': impact_assessment['implementation_complexity'],
            'recommendation': self._generate_implementation_recommendation(suggestions, impact_assessment)
        }
        
        return summary
    
    def _generate_implementation_recommendation(
        self,
        suggestions: List[RewriteSuggestion],
        impact_assessment: Dict[str, Any]
    ) -> str:
        """Generate implementation recommendation."""
        
        if len(suggestions) == 0:
            return "No significant improvements identified. Resume appears well-optimized."
        
        if impact_assessment['estimated_ats_improvement'] >= 15:
            return "High impact improvements available. Recommend implementing all suggestions for significant ATS boost."
        elif impact_assessment['estimated_ats_improvement'] >= 8:
            return "Moderate improvements available. Focus on high-priority suggestions first."
        else:
            return "Minor optimizations available. Consider implementing for incremental improvements."
    
    def _parse_summary_versions(self, llm_response: str) -> List[str]:
        """Parse LLM response to extract multiple summary versions."""
        
        # Simple parsing - look for numbered versions or paragraphs
        versions = []
        
        # Split by common delimiters
        lines = llm_response.split('\n')
        current_version = ""
        
        for line in lines:
            line = line.strip()
            
            # Check if this starts a new version (numbered or versioned)
            if (line.startswith(('1.', '2.', '3.', 'Version', 'Option')) or
                (len(current_version) > 100 and line and not current_version.endswith('.'))):
                
                if current_version:
                    versions.append(current_version.strip())
                    current_version = ""
                
                # Remove numbering/version prefixes
                line = re.sub(r'^[\d\w\.\s\-:]+', '', line).strip()
            
            if line:
                current_version += line + " "
        
        # Add the last version
        if current_version:
            versions.append(current_version.strip())
        
        # If no clear versions found, return the whole response as one version
        if not versions:
            versions.append(llm_response.strip())
        
        return versions[:3]  # Maximum 3 versions
    
    def _has_quantification(self, text: str) -> bool:
        """Check if text contains quantifiable metrics."""
        import re
        
        patterns = [
            r'\d+%',
            r'\$\d+',
            r'\d+[kKmM]',
            r'\d+x',
            r'\d+\+',
            r'\d+ (users?|customers?|projects?|teams?|members?)'
        ]
        
        return any(re.search(pattern, text) for pattern in patterns)
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for rewrite operations."""
        return """You are an expert resume writer and career advisor. Your task is to improve resume content for better ATS compatibility and professional impact.

Key objectives:
1. Maintain factual accuracy - never fabricate information
2. Enhance keyword density naturally
3. Improve quantification and impact metrics
4. Ensure professional and clear language
5. Optimize for ATS parsing while keeping human readability

Guidelines:
- Use strong action verbs
- Include specific metrics and numbers where appropriate
- Integrate keywords naturally into existing content
- Maintain the candidate's authentic voice
- Focus on achievements and results

Always preserve the truthfulness of the original content while enhancing its presentation."""
    
    def _build_user_prompt(self, input_data: RewriteInput) -> str:
        """Build user prompt for rewrite operations."""
        return f"""Optimize resume content for: {input_data.target_role or 'target position'}

Optimization goals: {', '.join(input_data.optimization_goals)}
Target keywords: {', '.join(input_data.target_keywords)}
Creativity level: {input_data.creativity_level}

Please generate improved versions that enhance ATS compatibility while maintaining accuracy."""
    
    def _build_keyword_optimization_prompt(self) -> str:
        """Build prompt for keyword optimization."""
        return """You are optimizing resume bullet points for ATS keyword matching. 

Your task:
1. Naturally integrate missing keywords into existing content
2. Maintain the factual accuracy of achievements
3. Ensure the integration feels natural and professional
4. Preserve the impact and meaning of the original text

Do not fabricate new achievements or exaggerate claims. Only enhance the presentation of existing accomplishments."""
    
    def _build_summary_optimization_prompt(self) -> str:
        """Build prompt for summary optimization."""
        return """You are creating optimized professional summaries for resume improvement.

Requirements:
1. 50-150 words in length
2. Include relevant keywords naturally
3. Highlight key strengths and achievements
4. Professional and compelling tone
5. Industry-appropriate language

Create multiple versions with different approaches (e.g., skills-focused, achievement-focused, experience-focused)."""
    
    def _build_project_enhancement_prompt(self) -> str:
        """Build prompt for project enhancement."""
        return """You are enhancing project descriptions for technical resumes.

Goals:
1. Add technical depth and specificity
2. Include relevant technologies and methodologies
3. Quantify impact where possible
4. Demonstrate problem-solving abilities
5. Show technical expertise

Enhance the description while maintaining accuracy about the project scope and achievements."""