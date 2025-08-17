"""HR analysis components for candidate evaluation."""

import re
import statistics
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, Counter

from ...core.logging import get_logger
from ...schemas.resume import JSONResume, WorkExperience

logger = get_logger(__name__)


class ExperienceAnalyzer:
    """Analyze work experience patterns and progression."""
    
    def __init__(self):
        self.seniority_indicators = {
            'entry': ['intern', 'junior', 'associate', 'entry', 'trainee', 'graduate'],
            'mid': ['developer', 'engineer', 'analyst', 'specialist', 'consultant'],
            'senior': ['senior', 'sr', 'lead', 'principal', 'staff', 'expert'],
            'management': ['manager', 'director', 'head', 'vp', 'chief', 'cto', 'cio'],
        }
        
        self.progression_patterns = {
            'positive': ['promotion', 'promoted', 'advanced', 'elevated', 'progressed'],
            'lateral': ['transferred', 'moved', 'transitioned', 'shifted'],
            'negative': ['demoted', 'reduced', 'stepped down']
        }
    
    def analyze_career_progression(self, work_experiences: List[WorkExperience]) -> Dict[str, Any]:
        """Analyze career progression and growth patterns."""
        if not work_experiences:
            return {
                'progression_score': 0.0,
                'career_trajectory': 'unknown',
                'progression_indicators': [],
                'concerns': ['No work experience provided']
            }
        
        try:
            # Sort experiences by start date (most recent first)
            sorted_experiences = self._sort_experiences_by_date(work_experiences)
            
            # Analyze seniority progression
            seniority_progression = self._analyze_seniority_progression(sorted_experiences)
            
            # Analyze job stability
            stability_analysis = self._analyze_job_stability(sorted_experiences)
            
            # Analyze role complexity growth
            complexity_growth = self._analyze_role_complexity(sorted_experiences)
            
            # Calculate overall progression score
            progression_score = self._calculate_progression_score(
                seniority_progression,
                stability_analysis,
                complexity_growth
            )
            
            # Determine career trajectory
            trajectory = self._determine_career_trajectory(
                seniority_progression,
                stability_analysis
            )
            
            return {
                'progression_score': progression_score,
                'career_trajectory': trajectory,
                'seniority_progression': seniority_progression,
                'stability_analysis': stability_analysis,
                'complexity_growth': complexity_growth,
                'total_experience_years': self._calculate_total_experience(sorted_experiences),
                'average_tenure': stability_analysis.get('average_tenure_months', 0) / 12,
                'progression_indicators': self._extract_progression_indicators(sorted_experiences)
            }
            
        except Exception as e:
            logger.error("Career progression analysis failed", error=str(e))
            return {
                'progression_score': 0.0,
                'career_trajectory': 'analysis_failed',
                'error': str(e)
            }
    
    def _sort_experiences_by_date(self, experiences: List[WorkExperience]) -> List[WorkExperience]:
        """Sort experiences by start date (most recent first)."""
        def parse_date(date_str: Optional[str]) -> datetime:
            if not date_str:
                return datetime.min
            
            try:
                # Handle various date formats
                if date_str.lower() == 'present':
                    return datetime.now()
                
                # Try YYYY-MM-DD format
                if len(date_str) >= 7:
                    if '-' in date_str:
                        parts = date_str.split('-')
                        year = int(parts[0])
                        month = int(parts[1]) if len(parts) > 1 else 1
                        return datetime(year, month, 1)
                    elif '/' in date_str:
                        parts = date_str.split('/')
                        if len(parts) >= 2:
                            month = int(parts[0])
                            year = int(parts[1])
                            return datetime(year, month, 1)
                
                # Try just year
                if date_str.isdigit() and len(date_str) == 4:
                    return datetime(int(date_str), 1, 1)
                
                return datetime.min
                
            except (ValueError, IndexError):
                return datetime.min
        
        return sorted(
            experiences,
            key=lambda exp: parse_date(exp.start_date),
            reverse=True
        )
    
    def _analyze_seniority_progression(self, experiences: List[WorkExperience]) -> Dict[str, Any]:
        """Analyze seniority level progression over time."""
        seniority_timeline = []
        
        for exp in experiences:
            position = exp.position.lower()
            seniority_level = self._classify_seniority_level(position)
            
            seniority_timeline.append({
                'position': exp.position,
                'company': exp.company or exp.name or 'Unknown',
                'seniority_level': seniority_level,
                'start_date': exp.start_date,
                'end_date': exp.end_date
            })
        
        # Reverse to get chronological order
        seniority_timeline.reverse()
        
        # Analyze progression pattern
        levels = [entry['seniority_level'] for entry in seniority_timeline]
        level_hierarchy = ['entry', 'mid', 'senior', 'management']
        
        progression_pattern = []
        for i in range(1, len(levels)):
            prev_level = levels[i-1]
            curr_level = levels[i]
            
            if prev_level in level_hierarchy and curr_level in level_hierarchy:
                prev_rank = level_hierarchy.index(prev_level)
                curr_rank = level_hierarchy.index(curr_level)
                
                if curr_rank > prev_rank:
                    progression_pattern.append('promotion')
                elif curr_rank == prev_rank:
                    progression_pattern.append('lateral')
                else:
                    progression_pattern.append('regression')
            else:
                progression_pattern.append('unclear')
        
        return {
            'seniority_timeline': seniority_timeline,
            'progression_pattern': progression_pattern,
            'current_level': levels[-1] if levels else 'unknown',
            'promotions_count': progression_pattern.count('promotion'),
            'lateral_moves': progression_pattern.count('lateral'),
            'regressions_count': progression_pattern.count('regression')
        }
    
    def _classify_seniority_level(self, position: str) -> str:
        """Classify position into seniority level."""
        position_lower = position.lower()
        
        for level, indicators in self.seniority_indicators.items():
            if any(indicator in position_lower for indicator in indicators):
                return level
        
        return 'mid'  # Default assumption
    
    def _analyze_job_stability(self, experiences: List[WorkExperience]) -> Dict[str, Any]:
        """Analyze job stability and tenure patterns."""
        tenures = []
        gaps = []
        
        for i, exp in enumerate(experiences):
            # Calculate tenure
            tenure_months = self._calculate_tenure_months(exp.start_date, exp.end_date)
            if tenure_months > 0:
                tenures.append(tenure_months)
            
            # Check for gaps between jobs
            if i < len(experiences) - 1:
                current_end = self._parse_date(exp.end_date)
                next_start = self._parse_date(experiences[i + 1].start_date)
                
                if current_end and next_start and current_end < next_start:
                    gap_months = (next_start - current_end).days / 30.44
                    if gap_months > 1:  # Only consider gaps > 1 month
                        gaps.append(gap_months)
        
        # Calculate stability metrics
        if tenures:
            avg_tenure = statistics.mean(tenures)
            min_tenure = min(tenures)
            max_tenure = max(tenures)
            tenure_variance = statistics.variance(tenures) if len(tenures) > 1 else 0
        else:
            avg_tenure = min_tenure = max_tenure = tenure_variance = 0
        
        # Stability assessment
        stability_score = self._calculate_stability_score(tenures, gaps)
        
        return {
            'average_tenure_months': avg_tenure,
            'min_tenure_months': min_tenure,
            'max_tenure_months': max_tenure,
            'tenure_variance': tenure_variance,
            'job_changes_count': len(experiences) - 1 if len(experiences) > 1 else 0,
            'employment_gaps': gaps,
            'stability_score': stability_score,
            'stability_assessment': self._assess_stability(stability_score, avg_tenure)
        }
    
    def _calculate_tenure_months(self, start_date: Optional[str], end_date: Optional[str]) -> float:
        """Calculate tenure in months."""
        start = self._parse_date(start_date)
        end = self._parse_date(end_date) or datetime.now()
        
        if start and end and end > start:
            return (end - start).days / 30.44  # Average days per month
        
        return 0.0
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse date string to datetime object."""
        if not date_str:
            return None
        
        if date_str.lower() == 'present':
            return datetime.now()
        
        try:
            # Try various formats
            formats = [
                '%Y-%m-%d',
                '%Y-%m',
                '%Y',
                '%m/%Y',
                '%m-%Y'
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
            
            # If all formats fail, try extracting year
            year_match = re.search(r'\b(19|20)\d{2}\b', date_str)
            if year_match:
                return datetime(int(year_match.group()), 1, 1)
                
        except Exception:
            pass
        
        return None
    
    def _calculate_stability_score(self, tenures: List[float], gaps: List[float]) -> float:
        """Calculate job stability score (0-100)."""
        if not tenures:
            return 0.0
        
        # Base score from average tenure
        avg_tenure = statistics.mean(tenures)
        tenure_score = min(avg_tenure * 10, 70)  # Max 70 points for tenure
        
        # Penalty for short tenures
        short_tenure_penalty = sum(max(0, 12 - tenure) for tenure in tenures if tenure < 12)
        tenure_score -= short_tenure_penalty * 2
        
        # Penalty for employment gaps
        gap_penalty = sum(min(gap, 6) for gap in gaps) * 3  # 3 points per month gap, max 6 months
        
        # Bonus for consistency
        if len(tenures) > 1:
            consistency_bonus = max(0, 20 - statistics.variance(tenures))
        else:
            consistency_bonus = 0
        
        final_score = max(0, min(100, tenure_score - gap_penalty + consistency_bonus))
        return final_score
    
    def _assess_stability(self, stability_score: float, avg_tenure: float) -> str:
        """Provide stability assessment."""
        if stability_score >= 80:
            return "excellent"
        elif stability_score >= 60:
            return "good"
        elif stability_score >= 40:
            return "fair"
        else:
            return "concerning"
    
    def _analyze_role_complexity(self, experiences: List[WorkExperience]) -> Dict[str, Any]:
        """Analyze growth in role complexity and responsibilities."""
        complexity_indicators = {
            'team_leadership': ['led', 'managed', 'supervised', 'directed', 'coordinated'],
            'strategic_work': ['strategy', 'planning', 'roadmap', 'vision', 'architect'],
            'cross_functional': ['cross-functional', 'collaborate', 'stakeholder', 'partner'],
            'technical_depth': ['designed', 'implemented', 'architected', 'optimized', 'scaled'],
            'business_impact': ['revenue', 'cost', 'efficiency', 'growth', 'impact']
        }
        
        complexity_scores = []
        
        for exp in experiences:
            score = 0
            description_text = f"{exp.position} {exp.summary or ''} {' '.join(exp.highlights)}"
            description_lower = description_text.lower()
            
            for category, indicators in complexity_indicators.items():
                matches = sum(1 for indicator in indicators if indicator in description_lower)
                score += matches
            
            complexity_scores.append({
                'position': exp.position,
                'complexity_score': score,
                'start_date': exp.start_date
            })
        
        # Reverse to chronological order
        complexity_scores.reverse()
        
        # Calculate growth trend
        scores = [item['complexity_score'] for item in complexity_scores]
        growth_trend = self._calculate_growth_trend(scores)
        
        return {
            'complexity_timeline': complexity_scores,
            'growth_trend': growth_trend,
            'current_complexity': scores[-1] if scores else 0,
            'max_complexity': max(scores) if scores else 0,
            'complexity_growth': scores[-1] - scores[0] if len(scores) > 1 else 0
        }
    
    def _calculate_growth_trend(self, scores: List[int]) -> str:
        """Calculate overall growth trend."""
        if len(scores) < 2:
            return "insufficient_data"
        
        # Simple linear trend analysis
        increases = sum(1 for i in range(1, len(scores)) if scores[i] > scores[i-1])
        decreases = sum(1 for i in range(1, len(scores)) if scores[i] < scores[i-1])
        
        if increases > decreases:
            return "growing"
        elif decreases > increases:
            return "declining"
        else:
            return "stable"
    
    def _calculate_progression_score(
        self,
        seniority_progression: Dict[str, Any],
        stability_analysis: Dict[str, Any],
        complexity_growth: Dict[str, Any]
    ) -> float:
        """Calculate overall career progression score."""
        
        # Seniority progression score (40%)
        promotions = seniority_progression.get('promotions_count', 0)
        regressions = seniority_progression.get('regressions_count', 0)
        seniority_score = max(0, (promotions * 20) - (regressions * 30))
        
        # Stability score (30%)
        stability_score = stability_analysis.get('stability_score', 0) * 0.3
        
        # Complexity growth score (30%)
        growth_trend = complexity_growth.get('growth_trend', 'stable')
        complexity_score = {
            'growing': 30,
            'stable': 15,
            'declining': 0,
            'insufficient_data': 10
        }.get(growth_trend, 10)
        
        total_score = min(100, seniority_score + stability_score + complexity_score)
        return total_score
    
    def _determine_career_trajectory(
        self,
        seniority_progression: Dict[str, Any],
        stability_analysis: Dict[str, Any]
    ) -> str:
        """Determine overall career trajectory."""
        
        promotions = seniority_progression.get('promotions_count', 0)
        stability_score = stability_analysis.get('stability_score', 0)
        avg_tenure = stability_analysis.get('average_tenure_months', 0)
        
        if promotions >= 2 and stability_score >= 60:
            return "excellent"
        elif promotions >= 1 and stability_score >= 50:
            return "good"
        elif avg_tenure >= 24 and stability_score >= 40:
            return "stable"
        elif stability_score < 30:
            return "concerning"
        else:
            return "average"
    
    def _extract_progression_indicators(self, experiences: List[WorkExperience]) -> List[str]:
        """Extract specific indicators of career progression."""
        indicators = []
        
        for exp in experiences:
            description = f"{exp.position} {exp.summary or ''} {' '.join(exp.highlights)}"
            description_lower = description.lower()
            
            for pattern_type, patterns in self.progression_patterns.items():
                for pattern in patterns:
                    if pattern in description_lower:
                        indicators.append(f"{pattern_type}: {pattern}")
        
        return indicators
    
    def _calculate_total_experience(self, experiences: List[WorkExperience]) -> float:
        """Calculate total years of experience."""
        total_months = 0
        
        for exp in experiences:
            tenure = self._calculate_tenure_months(exp.start_date, exp.end_date)
            total_months += tenure
        
        return total_months / 12


class CommunicationAnalyzer:
    """Analyze communication skills and presentation quality."""
    
    def __init__(self):
        self.communication_indicators = {
            'clarity': ['clear', 'concise', 'articulate', 'communicate', 'explain'],
            'leadership': ['led', 'presented', 'facilitated', 'mentored', 'trained'],
            'collaboration': ['collaborated', 'coordinated', 'partnered', 'worked with'],
            'documentation': ['documented', 'wrote', 'authored', 'published', 'created'],
            'public_speaking': ['presented', 'spoke', 'keynote', 'conference', 'workshop']
        }
        
        self.quality_indicators = {
            'grammar_issues': [
                r'\b(there|their|they\'re)\b.*\b(there|their|they\'re)\b',  # Mixed usage
                r'\b(your|you\'re)\b.*\b(your|you\'re)\b',  # Mixed usage
                r'[a-z]\.[A-Z]',  # Missing space after period
                r'\s{2,}',  # Multiple spaces
                r'^[a-z]',  # Sentence not starting with capital
            ],
            'formatting_issues': [
                r'([.!?])[a-z]',  # No space after punctuation
                r'\s+[.!?]',  # Space before punctuation
                r'([A-Z]){3,}',  # Excessive caps
            ]
        }
    
    def analyze_communication_skills(self, resume_data: JSONResume) -> Dict[str, Any]:
        """Analyze communication skills from resume content."""
        try:
            # Extract all text content
            all_text = self._extract_all_text(resume_data)
            
            # Analyze communication indicators
            communication_score = self._analyze_communication_indicators(all_text)
            
            # Analyze writing quality
            writing_quality = self._analyze_writing_quality(all_text)
            
            # Analyze presentation quality
            presentation_quality = self._analyze_presentation_quality(resume_data)
            
            # Calculate overall communication score
            overall_score = self._calculate_communication_score(
                communication_score,
                writing_quality,
                presentation_quality
            )
            
            return {
                'overall_score': overall_score,
                'communication_indicators': communication_score,
                'writing_quality': writing_quality,
                'presentation_quality': presentation_quality,
                'recommendations': self._generate_communication_recommendations(
                    communication_score,
                    writing_quality,
                    presentation_quality
                )
            }
            
        except Exception as e:
            logger.error("Communication analysis failed", error=str(e))
            return {
                'overall_score': 50.0,
                'error': str(e)
            }
    
    def _extract_all_text(self, resume_data: JSONResume) -> str:
        """Extract all text from resume for analysis."""
        text_parts = []
        
        # Basic info
        if resume_data.basics:
            if resume_data.basics.summary:
                text_parts.append(resume_data.basics.summary)
        
        # Work experience
        for work in resume_data.work:
            if work.summary:
                text_parts.append(work.summary)
            text_parts.extend(work.highlights)
        
        # Education
        for edu in resume_data.education:
            text_parts.extend(edu.courses)
        
        # Projects
        for project in resume_data.projects:
            if project.description:
                text_parts.append(project.description)
            text_parts.extend(project.highlights)
        
        return " ".join(text_parts)
    
    def _analyze_communication_indicators(self, text: str) -> Dict[str, Any]:
        """Analyze presence of communication skill indicators."""
        text_lower = text.lower()
        
        indicator_counts = {}
        total_indicators = 0
        
        for category, indicators in self.communication_indicators.items():
            count = sum(1 for indicator in indicators if indicator in text_lower)
            indicator_counts[category] = count
            total_indicators += count
        
        # Calculate scores by category
        word_count = len(text.split())
        indicator_density = (total_indicators / word_count * 100) if word_count > 0 else 0
        
        return {
            'indicator_counts': indicator_counts,
            'total_indicators': total_indicators,
            'indicator_density': indicator_density,
            'strong_areas': [cat for cat, count in indicator_counts.items() if count >= 2],
            'weak_areas': [cat for cat, count in indicator_counts.items() if count == 0]
        }
    
    def _analyze_writing_quality(self, text: str) -> Dict[str, Any]:
        """Analyze writing quality and grammar."""
        issues = {
            'grammar_issues': [],
            'formatting_issues': []
        }
        
        # Check for common issues
        for issue_type, patterns in self.quality_indicators.items():
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    issues[issue_type].extend(matches)
        
        # Calculate quality metrics
        total_issues = sum(len(issue_list) for issue_list in issues.values())
        word_count = len(text.split())
        
        # Calculate quality score
        if word_count > 0:
            issue_density = total_issues / word_count
            quality_score = max(0, 100 - (issue_density * 100))
        else:
            quality_score = 0
        
        # Analyze sentence structure
        sentences = re.split(r'[.!?]+', text)
        sentence_lengths = [len(sentence.split()) for sentence in sentences if sentence.strip()]
        
        if sentence_lengths:
            avg_sentence_length = statistics.mean(sentence_lengths)
            sentence_variety = statistics.stdev(sentence_lengths) if len(sentence_lengths) > 1 else 0
        else:
            avg_sentence_length = sentence_variety = 0
        
        return {
            'quality_score': quality_score,
            'total_issues': total_issues,
            'issues_by_type': {k: len(v) for k, v in issues.items()},
            'word_count': word_count,
            'sentence_count': len([s for s in sentences if s.strip()]),
            'avg_sentence_length': avg_sentence_length,
            'sentence_variety': sentence_variety,
            'specific_issues': issues
        }
    
    def _analyze_presentation_quality(self, resume_data: JSONResume) -> Dict[str, Any]:
        """Analyze overall presentation and structure quality."""
        quality_factors = {
            'has_summary': bool(resume_data.basics and resume_data.basics.summary),
            'has_contact_info': bool(resume_data.basics and resume_data.basics.email),
            'has_work_experience': bool(resume_data.work),
            'has_education': bool(resume_data.education),
            'has_skills': bool(resume_data.skills),
            'quantified_achievements': self._has_quantified_achievements(resume_data),
            'consistent_formatting': self._check_formatting_consistency(resume_data),
            'appropriate_length': self._check_resume_length(resume_data)
        }
        
        # Calculate presentation score
        total_factors = len(quality_factors)
        met_factors = sum(1 for factor in quality_factors.values() if factor)
        presentation_score = (met_factors / total_factors * 100) if total_factors > 0 else 0
        
        return {
            'presentation_score': presentation_score,
            'quality_factors': quality_factors,
            'missing_elements': [
                factor for factor, present in quality_factors.items() if not present
            ]
        }
    
    def _has_quantified_achievements(self, resume_data: JSONResume) -> bool:
        """Check if resume has quantified achievements."""
        all_text = self._extract_all_text(resume_data)
        
        # Look for numbers and percentages
        number_patterns = [
            r'\d+%',  # Percentages
            r'\$\d+',  # Dollar amounts
            r'\d+[kKmM]',  # Large numbers with suffixes
            r'\d+x',  # Multipliers
            r'\d+\+',  # Plus indicators
        ]
        
        return any(re.search(pattern, all_text) for pattern in number_patterns)
    
    def _check_formatting_consistency(self, resume_data: JSONResume) -> bool:
        """Check for consistent formatting across sections."""
        # This is a simplified check - in a real implementation,
        # you'd analyze actual formatting consistency
        
        # Check date formats in work experience
        date_formats = set()
        for work in resume_data.work:
            if work.start_date:
                if '-' in work.start_date:
                    date_formats.add('dash')
                elif '/' in work.start_date:
                    date_formats.add('slash')
                else:
                    date_formats.add('other')
        
        # Consistent if only one format is used
        return len(date_formats) <= 1
    
    def _check_resume_length(self, resume_data: JSONResume) -> bool:
        """Check if resume length is appropriate."""
        total_content = len(self._extract_all_text(resume_data))
        
        # Rough estimate: 500-3000 characters for good length
        return 500 <= total_content <= 3000
    
    def _calculate_communication_score(
        self,
        communication_indicators: Dict[str, Any],
        writing_quality: Dict[str, Any],
        presentation_quality: Dict[str, Any]
    ) -> float:
        """Calculate overall communication score."""
        
        # Weight the different components
        indicator_score = min(100, communication_indicators.get('indicator_density', 0) * 20)
        quality_score = writing_quality.get('quality_score', 0)
        presentation_score = presentation_quality.get('presentation_score', 0)
        
        # Weighted average
        overall_score = (
            indicator_score * 0.3 +
            quality_score * 0.4 +
            presentation_score * 0.3
        )
        
        return min(100, max(0, overall_score))
    
    def _generate_communication_recommendations(
        self,
        communication_indicators: Dict[str, Any],
        writing_quality: Dict[str, Any],
        presentation_quality: Dict[str, Any]
    ) -> List[str]:
        """Generate recommendations for improving communication presentation."""
        recommendations = []
        
        # Communication indicators recommendations
        weak_areas = communication_indicators.get('weak_areas', [])
        if 'leadership' in weak_areas:
            recommendations.append("Add examples of leadership and mentoring experiences")
        if 'documentation' in weak_areas:
            recommendations.append("Include examples of technical writing and documentation")
        
        # Writing quality recommendations
        if writing_quality.get('total_issues', 0) > 5:
            recommendations.append("Review and correct grammar and formatting issues")
        
        if writing_quality.get('avg_sentence_length', 0) > 25:
            recommendations.append("Use shorter, more concise sentences")
        
        # Presentation recommendations
        missing_elements = presentation_quality.get('missing_elements', [])
        if 'has_summary' in missing_elements:
            recommendations.append("Add a professional summary section")
        if 'quantified_achievements' in missing_elements:
            recommendations.append("Include specific metrics and quantified achievements")
        
        return recommendations


class CultureFitAnalyzer:
    """Analyze culture fit indicators from resume content."""
    
    def __init__(self):
        self.culture_indicators = {
            'collaboration': ['team', 'collaborate', 'partner', 'cross-functional', 'stakeholder'],
            'innovation': ['innovative', 'creative', 'pioneered', 'developed', 'designed'],
            'leadership': ['led', 'managed', 'mentored', 'guided', 'directed'],
            'learning': ['learned', 'trained', 'studied', 'researched', 'explored'],
            'adaptability': ['adapted', 'flexible', 'agile', 'pivoted', 'transitioned'],
            'ownership': ['owned', 'responsible', 'accountable', 'initiative', 'drove'],
            'impact': ['improved', 'increased', 'reduced', 'optimized', 'enhanced'],
            'communication': ['presented', 'wrote', 'documented', 'communicated', 'facilitated']
        }
        
        self.company_culture_types = {
            'innovative': ['innovation', 'creativity', 'learning', 'adaptability'],
            'collaborative': ['collaboration', 'communication', 'team-oriented'],
            'results_driven': ['impact', 'ownership', 'leadership'],
            'learning_focused': ['learning', 'innovation', 'adaptability'],
            'leadership_focused': ['leadership', 'ownership', 'impact']
        }
    
    def analyze_culture_fit(
        self,
        resume_data: JSONResume,
        company_culture: Optional[str] = None
    ) -> Dict[str, Any]:
        """Analyze culture fit indicators."""
        try:
            # Extract text content
            all_text = self._extract_all_text(resume_data)
            
            # Analyze culture indicators
            indicator_analysis = self._analyze_culture_indicators(all_text)
            
            # Analyze company culture match if provided
            culture_match = None
            if company_culture:
                culture_match = self._analyze_company_culture_match(
                    indicator_analysis, company_culture
                )
            
            # Generate culture profile
            culture_profile = self._generate_culture_profile(indicator_analysis)
            
            return {
                'culture_indicators': indicator_analysis,
                'culture_profile': culture_profile,
                'company_culture_match': culture_match,
                'fit_score': self._calculate_culture_fit_score(indicator_analysis),
                'recommendations': self._generate_culture_recommendations(indicator_analysis)
            }
            
        except Exception as e:
            logger.error("Culture fit analysis failed", error=str(e))
            return {
                'fit_score': 50.0,
                'error': str(e)
            }
    
    def _extract_all_text(self, resume_data: JSONResume) -> str:
        """Extract all relevant text for culture analysis."""
        text_parts = []
        
        # Work experience descriptions
        for work in resume_data.work:
            if work.summary:
                text_parts.append(work.summary)
            text_parts.extend(work.highlights)
        
        # Project descriptions
        for project in resume_data.projects:
            if project.description:
                text_parts.append(project.description)
            text_parts.extend(project.highlights)
        
        # Volunteer experience
        for volunteer in resume_data.volunteer:
            if volunteer.summary:
                text_parts.append(volunteer.summary)
            text_parts.extend(volunteer.highlights)
        
        return " ".join(text_parts)
    
    def _analyze_culture_indicators(self, text: str) -> Dict[str, Any]:
        """Analyze presence of culture fit indicators."""
        text_lower = text.lower()
        
        indicator_scores = {}
        total_indicators = 0
        
        for trait, keywords in self.culture_indicators.items():
            count = sum(1 for keyword in keywords if keyword in text_lower)
            indicator_scores[trait] = count
            total_indicators += count
        
        # Calculate trait strengths
        word_count = len(text.split())
        trait_strengths = {}
        
        for trait, count in indicator_scores.items():
            if word_count > 0:
                density = count / word_count * 100
                if density > 0.5:
                    trait_strengths[trait] = 'strong'
                elif density > 0.2:
                    trait_strengths[trait] = 'moderate'
                else:
                    trait_strengths[trait] = 'weak'
            else:
                trait_strengths[trait] = 'weak'
        
        return {
            'indicator_counts': indicator_scores,
            'trait_strengths': trait_strengths,
            'total_indicators': total_indicators,
            'strongest_traits': sorted(
                indicator_scores.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3],
            'weakest_traits': [
                trait for trait, strength in trait_strengths.items()
                if strength == 'weak'
            ]
        }
    
    def _analyze_company_culture_match(
        self,
        indicator_analysis: Dict[str, Any],
        company_culture: str
    ) -> Dict[str, Any]:
        """Analyze match with specific company culture."""
        company_culture_lower = company_culture.lower()
        
        # Identify company culture type
        culture_type = self._identify_culture_type(company_culture_lower)
        
        # Get required traits for this culture type
        required_traits = self.company_culture_types.get(culture_type, [])
        
        # Calculate match score
        trait_strengths = indicator_analysis.get('trait_strengths', {})
        
        match_scores = {}
        for trait in required_traits:
            strength = trait_strengths.get(trait, 'weak')
            if strength == 'strong':
                match_scores[trait] = 100
            elif strength == 'moderate':
                match_scores[trait] = 60
            else:
                match_scores[trait] = 20
        
        overall_match = statistics.mean(match_scores.values()) if match_scores else 50
        
        return {
            'culture_type': culture_type,
            'required_traits': required_traits,
            'trait_matches': match_scores,
            'overall_match_score': overall_match,
            'strong_matches': [
                trait for trait, score in match_scores.items() if score >= 80
            ],
            'weak_matches': [
                trait for trait, score in match_scores.items() if score < 40
            ]
        }
    
    def _identify_culture_type(self, culture_description: str) -> str:
        """Identify company culture type from description."""
        culture_keywords = {
            'innovative': ['innovation', 'creative', 'startup', 'fast-paced', 'cutting-edge'],
            'collaborative': ['team', 'collaboration', 'inclusive', 'together', 'partnership'],
            'results_driven': ['results', 'performance', 'metrics', 'achievement', 'excellence'],
            'learning_focused': ['learning', 'growth', 'development', 'continuous', 'education'],
            'leadership_focused': ['leadership', 'ownership', 'responsibility', 'autonomy', 'initiative']
        }
        
        scores = {}
        for culture_type, keywords in culture_keywords.items():
            score = sum(1 for keyword in keywords if keyword in culture_description)
            scores[culture_type] = score
        
        # Return the culture type with highest score, or 'collaborative' as default
        return max(scores, key=scores.get) if any(scores.values()) else 'collaborative'
    
    def _generate_culture_profile(self, indicator_analysis: Dict[str, Any]) -> Dict[str, str]:
        """Generate candidate culture profile."""
        trait_strengths = indicator_analysis.get('trait_strengths', {})
        
        profile = {}
        
        # Categorize traits
        strong_traits = [trait for trait, strength in trait_strengths.items() if strength == 'strong']
        moderate_traits = [trait for trait, strength in trait_strengths.items() if strength == 'moderate']
        
        profile['primary_strengths'] = strong_traits[:3]
        profile['secondary_strengths'] = moderate_traits[:3]
        
        # Generate profile description
        if strong_traits:
            profile['description'] = f"Strong in {', '.join(strong_traits[:2])}"
        elif moderate_traits:
            profile['description'] = f"Moderate strengths in {', '.join(moderate_traits[:2])}"
        else:
            profile['description'] = "Culture fit indicators need strengthening"
        
        return profile
    
    def _calculate_culture_fit_score(self, indicator_analysis: Dict[str, Any]) -> float:
        """Calculate overall culture fit score."""
        trait_strengths = indicator_analysis.get('trait_strengths', {})
        
        # Score based on trait distribution
        strong_count = sum(1 for strength in trait_strengths.values() if strength == 'strong')
        moderate_count = sum(1 for strength in trait_strengths.values() if strength == 'moderate')
        weak_count = sum(1 for strength in trait_strengths.values() if strength == 'weak')
        
        # Calculate score
        score = (strong_count * 15) + (moderate_count * 8) + (weak_count * 2)
        
        return min(100, max(0, score))
    
    def _generate_culture_recommendations(self, indicator_analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations for improving culture fit presentation."""
        recommendations = []
        
        weakest_traits = indicator_analysis.get('weakest_traits', [])
        
        trait_recommendations = {
            'collaboration': "Add examples of teamwork and cross-functional collaboration",
            'innovation': "Include examples of creative problem-solving and innovation",
            'leadership': "Highlight leadership experiences and team management",
            'learning': "Emphasize continuous learning and skill development",
            'adaptability': "Showcase examples of adapting to change and new challenges",
            'ownership': "Demonstrate taking initiative and owning results",
            'impact': "Quantify your impact and improvements made",
            'communication': "Include examples of effective communication and presentation"
        }
        
        for trait in weakest_traits[:3]:  # Focus on top 3 weak areas
            if trait in trait_recommendations:
                recommendations.append(trait_recommendations[trait])
        
        return recommendations