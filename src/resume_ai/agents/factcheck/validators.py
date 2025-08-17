"""Validation engines for fact-checking resume content."""

import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict

from ...core.logging import get_logger
from ...schemas.resume import JSONResume, WorkExperience, Education

logger = get_logger(__name__)


class DateValidator:
    """Validate date consistency and chronological order."""
    
    def __init__(self):
        self.date_formats = [
            '%Y-%m-%d',
            '%Y-%m',
            '%Y',
            '%m/%Y',
            '%m-%Y'
        ]
    
    def validate_chronological_consistency(
        self,
        resume_data: JSONResume
    ) -> Dict[str, Any]:
        """Validate chronological consistency across all sections."""
        
        try:
            issues = []
            warnings = []
            
            # Validate work experience dates
            work_issues = self._validate_work_dates(resume_data.work)
            issues.extend(work_issues)
            
            # Validate education dates
            education_issues = self._validate_education_dates(resume_data.education)
            issues.extend(education_issues)
            
            # Check for overlapping employment
            overlap_issues = self._check_employment_overlaps(resume_data.work)
            issues.extend(overlap_issues)
            
            # Check education-work timeline consistency
            timeline_issues = self._validate_education_work_timeline(
                resume_data.education, resume_data.work
            )
            warnings.extend(timeline_issues)
            
            return {
                'validation_type': 'date_consistency',
                'passed': len(issues) == 0,
                'issues': issues,
                'warnings': warnings,
                'total_issues': len(issues),
                'confidence': self._calculate_date_confidence(issues, warnings)
            }
            
        except Exception as e:
            logger.error("Date validation failed", error=str(e))
            return {
                'validation_type': 'date_consistency',
                'passed': False,
                'error': str(e)
            }
    
    def _validate_work_dates(self, work_experiences: List[WorkExperience]) -> List[str]:
        """Validate work experience date consistency."""
        issues = []
        
        for work in work_experiences:
            if not work.start_date:
                issues.append(f"Missing start date for {work.position} at {work.company or work.name}")
                continue
            
            start_date = self._parse_date(work.start_date)
            end_date = self._parse_date(work.end_date) if work.end_date and work.end_date.lower() != 'present' else None
            
            if not start_date:
                issues.append(f"Invalid start date format for {work.position}: {work.start_date}")
                continue
            
            # Check if start date is in the future
            if start_date > datetime.now():
                issues.append(f"Future start date for {work.position}: {work.start_date}")
            
            # Check end date validity
            if end_date:
                if end_date > datetime.now():
                    issues.append(f"Future end date for {work.position}: {work.end_date}")
                
                if start_date >= end_date:
                    issues.append(f"Start date after end date for {work.position}")
            
            # Check for reasonable employment duration
            if end_date:
                duration = end_date - start_date
                if duration.days < 30:  # Less than a month
                    issues.append(f"Very short employment period for {work.position}: {duration.days} days")
        
        return issues
    
    def _validate_education_dates(self, education_entries: List[Education]) -> List[str]:
        """Validate education date consistency."""
        issues = []
        
        for edu in education_entries:
            if not edu.start_date and not edu.end_date:
                continue  # Skip if no dates provided
            
            start_date = self._parse_date(edu.start_date) if edu.start_date else None
            end_date = self._parse_date(edu.end_date) if edu.end_date else None
            
            if start_date and start_date > datetime.now():
                issues.append(f"Future start date for {edu.institution}: {edu.start_date}")
            
            if end_date and end_date > datetime.now():
                issues.append(f"Future end date for {edu.institution}: {edu.end_date}")
            
            if start_date and end_date and start_date >= end_date:
                issues.append(f"Start date after end date for {edu.institution}")
            
            # Check for reasonable education duration
            if start_date and end_date:
                duration = end_date - start_date
                if duration.days < 90:  # Less than 3 months
                    issues.append(f"Very short education period for {edu.institution}: {duration.days} days")
                elif duration.days > 3650:  # More than 10 years
                    issues.append(f"Very long education period for {edu.institution}: {duration.days / 365:.1f} years")
        
        return issues
    
    def _check_employment_overlaps(self, work_experiences: List[WorkExperience]) -> List[str]:
        """Check for overlapping employment periods."""
        issues = []
        
        # Convert to date ranges
        employment_periods = []
        for work in work_experiences:
            start_date = self._parse_date(work.start_date)
            end_date = self._parse_date(work.end_date) if work.end_date and work.end_date.lower() != 'present' else datetime.now()
            
            if start_date and end_date:
                employment_periods.append({
                    'position': work.position,
                    'company': work.company or work.name,
                    'start': start_date,
                    'end': end_date
                })
        
        # Check for overlaps
        for i, period1 in enumerate(employment_periods):
            for j, period2 in enumerate(employment_periods[i+1:], i+1):
                
                # Check if periods overlap
                if (period1['start'] < period2['end'] and period2['start'] < period1['end']):
                    # Allow small overlaps (up to 30 days) for job transitions
                    overlap_days = min(period1['end'], period2['end']) - max(period1['start'], period2['start'])
                    
                    if overlap_days.days > 30:
                        issues.append(
                            f"Employment overlap between {period1['position']} at {period1['company']} "
                            f"and {period2['position']} at {period2['company']}: {overlap_days.days} days"
                        )
        
        return issues
    
    def _validate_education_work_timeline(
        self,
        education_entries: List[Education],
        work_experiences: List[WorkExperience]
    ) -> List[str]:
        """Validate that education and work timelines make sense together."""
        warnings = []
        
        # Find highest education end date
        latest_education_end = None
        for edu in education_entries:
            if edu.end_date:
                end_date = self._parse_date(edu.end_date)
                if end_date and (not latest_education_end or end_date > latest_education_end):
                    latest_education_end = end_date
        
        # Find earliest work start date
        earliest_work_start = None
        for work in work_experiences:
            if work.start_date:
                start_date = self._parse_date(work.start_date)
                if start_date and (not earliest_work_start or start_date < earliest_work_start):
                    earliest_work_start = start_date
        
        # Check if work started before education ended (unusual but not impossible)
        if latest_education_end and earliest_work_start:
            if earliest_work_start < latest_education_end:
                # Only warn if significant overlap
                overlap = latest_education_end - earliest_work_start
                if overlap.days > 365:  # More than a year
                    warnings.append(
                        f"Work experience started significantly before education ended: "
                        f"{overlap.days // 365} years overlap"
                    )
        
        return warnings
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse date string to datetime object."""
        if not date_str or date_str.lower() == 'present':
            return None
        
        # Try different date formats
        for fmt in self.date_formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        # Try to extract year from string
        year_match = re.search(r'\b(19|20)\d{2}\b', date_str)
        if year_match:
            try:
                return datetime(int(year_match.group()), 1, 1)
            except ValueError:
                pass
        
        return None
    
    def _calculate_date_confidence(self, issues: List[str], warnings: List[str]) -> float:
        """Calculate confidence score for date validation."""
        
        # Start with perfect confidence
        confidence = 1.0
        
        # Deduct for issues and warnings
        confidence -= len(issues) * 0.2  # Major deduction for issues
        confidence -= len(warnings) * 0.05  # Minor deduction for warnings
        
        return max(0.0, min(1.0, confidence))


class ContentValidator:
    """Validate content plausibility and consistency."""
    
    def __init__(self):
        self.achievement_patterns = {
            'percentage': r'(\d+(?:\.\d+)?)%',
            'money': r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)',
            'scale': r'(\d+(?:,\d{3})*)\s*(?:users?|customers?|projects?|teams?|members?)',
            'time': r'(\d+)\s*(?:hours?|days?|weeks?|months?|years?)',
            'multiplier': r'(\d+(?:\.\d+)?)x'
        }
        
        self.implausible_thresholds = {
            'percentage_improvement': 500,  # 500% improvement seems implausible
            'team_size': 1000,  # Managing 1000+ people is very rare
            'project_count': 100,  # 100+ concurrent projects unlikely
            'cost_savings': 10000000,  # $10M+ savings rare for individual contributor
        }
    
    def validate_achievement_plausibility(
        self,
        resume_data: JSONResume,
        job_level: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate that achievements are plausible for the role level."""
        
        try:
            flags = []
            warnings = []
            
            # Check work experience achievements
            for work in resume_data.work:
                work_flags = self._validate_work_achievements(work, job_level)
                flags.extend(work_flags)
            
            # Check project achievements
            for project in resume_data.projects:
                project_flags = self._validate_project_achievements(project)
                flags.extend(project_flags)
            
            return {
                'validation_type': 'achievement_plausibility',
                'passed': len(flags) == 0,
                'flags': flags,
                'warnings': warnings,
                'confidence': self._calculate_plausibility_confidence(flags)
            }
            
        except Exception as e:
            logger.error("Achievement validation failed", error=str(e))
            return {
                'validation_type': 'achievement_plausibility',
                'passed': False,
                'error': str(e)
            }
    
    def _validate_work_achievements(
        self,
        work: WorkExperience,
        job_level: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Validate achievements for a work experience entry."""
        flags = []
        
        for highlight in work.highlights:
            # Extract and validate metrics
            metrics = self._extract_metrics(highlight)
            
            for metric_type, value in metrics.items():
                flag = self._check_metric_plausibility(
                    metric_type, value, work.position, job_level
                )
                if flag:
                    flag['location'] = f"{work.position} at {work.company or work.name}"
                    flag['context'] = highlight
                    flags.append(flag)
        
        return flags
    
    def _validate_project_achievements(self, project) -> List[Dict[str, Any]]:
        """Validate project achievements."""
        flags = []
        
        for highlight in project.highlights:
            metrics = self._extract_metrics(highlight)
            
            for metric_type, value in metrics.items():
                # Projects typically have different thresholds than work
                flag = self._check_project_metric_plausibility(metric_type, value)
                if flag:
                    flag['location'] = f"Project: {project.name}"
                    flag['context'] = highlight
                    flags.append(flag)
        
        return flags
    
    def _extract_metrics(self, text: str) -> Dict[str, float]:
        """Extract quantifiable metrics from text."""
        metrics = {}
        
        for metric_type, pattern in self.achievement_patterns.items():
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        value = float(match[0].replace(',', ''))
                    else:
                        value = float(match.replace(',', ''))
                    
                    metrics[metric_type] = value
                except ValueError:
                    continue
        
        return metrics
    
    def _check_metric_plausibility(
        self,
        metric_type: str,
        value: float,
        position: str,
        job_level: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        """Check if a metric value is plausible for the context."""
        
        # Adjust thresholds based on job level
        level_multiplier = self._get_level_multiplier(job_level)
        
        if metric_type == 'percentage':
            # Check for extreme percentage improvements
            if value > self.implausible_thresholds['percentage_improvement']:
                return {
                    'type': 'implausible_percentage',
                    'severity': 'high',
                    'description': f"{value}% improvement seems unusually high",
                    'metric_value': value
                }
        
        elif metric_type == 'scale':
            # Check team/user scale against position level
            threshold = self.implausible_thresholds['team_size'] * level_multiplier
            
            if 'manage' in position.lower() or 'lead' in position.lower():
                if value > threshold:
                    return {
                        'type': 'implausible_scale',
                        'severity': 'medium',
                        'description': f"Managing {value} people seems high for this role",
                        'metric_value': value
                    }
            else:
                # Individual contributor with very large numbers
                if value > threshold / 2:
                    return {
                        'type': 'questionable_scale',
                        'severity': 'low',
                        'description': f"Scale of {value} is large for individual contributor",
                        'metric_value': value
                    }
        
        elif metric_type == 'money':
            # Check cost savings/revenue impact
            threshold = self.implausible_thresholds['cost_savings'] * level_multiplier
            
            if value > threshold:
                return {
                    'type': 'implausible_financial_impact',
                    'severity': 'high',
                    'description': f"${value:,.0f} impact seems very high for this role level",
                    'metric_value': value
                }
        
        return None
    
    def _check_project_metric_plausibility(
        self,
        metric_type: str,
        value: float
    ) -> Optional[Dict[str, Any]]:
        """Check project metric plausibility."""
        
        # Project-specific validation with more lenient thresholds
        if metric_type == 'percentage' and value > 1000:  # 1000%+ improvement
            return {
                'type': 'extreme_project_improvement',
                'severity': 'medium',
                'description': f"{value}% improvement in project seems extreme",
                'metric_value': value
            }
        
        return None
    
    def _get_level_multiplier(self, job_level: Optional[str]) -> float:
        """Get multiplier for thresholds based on job level."""
        
        if not job_level:
            return 1.0
        
        level_lower = job_level.lower()
        
        if any(word in level_lower for word in ['entry', 'junior', 'associate']):
            return 0.3
        elif any(word in level_lower for word in ['senior', 'lead', 'principal']):
            return 2.0
        elif any(word in level_lower for word in ['director', 'vp', 'manager']):
            return 5.0
        elif any(word in level_lower for word in ['cto', 'ceo', 'president']):
            return 10.0
        else:
            return 1.0  # Default/mid-level
    
    def _calculate_plausibility_confidence(self, flags: List[Dict[str, Any]]) -> float:
        """Calculate confidence score for plausibility validation."""
        
        if not flags:
            return 1.0
        
        # Weight flags by severity
        severity_weights = {'high': 0.3, 'medium': 0.2, 'low': 0.1}
        
        total_deduction = sum(
            severity_weights.get(flag.get('severity', 'medium'), 0.2)
            for flag in flags
        )
        
        return max(0.0, 1.0 - total_deduction)


class SkillValidator:
    """Validate skill claims and technical consistency."""
    
    def __init__(self):
        self.skill_categories = {
            'programming_languages': [
                'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go', 'rust',
                'php', 'ruby', 'swift', 'kotlin', 'scala', 'r', 'matlab'
            ],
            'frameworks': [
                'react', 'angular', 'vue', 'django', 'flask', 'express', 'spring',
                'laravel', 'rails', 'node.js', 'tensorflow', 'pytorch'
            ],
            'databases': [
                'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch',
                'cassandra', 'oracle', 'sql server', 'sqlite'
            ],
            'cloud_platforms': [
                'aws', 'azure', 'gcp', 'google cloud', 'heroku', 'digitalocean'
            ],
            'tools': [
                'docker', 'kubernetes', 'jenkins', 'git', 'jira', 'confluence',
                'slack', 'figma', 'sketch', 'photoshop'
            ]
        }
        
        # Skills that commonly appear together
        self.skill_relationships = {
            'react': ['javascript', 'jsx', 'node.js', 'npm'],
            'django': ['python', 'postgresql', 'linux'],
            'kubernetes': ['docker', 'linux', 'yaml'],
            'aws': ['cloud computing', 'linux', 'networking'],
            'machine learning': ['python', 'tensorflow', 'pytorch', 'numpy', 'pandas']
        }
    
    def validate_skill_consistency(
        self,
        resume_data: JSONResume,
        industry_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate that claimed skills are consistent with experience."""
        
        try:
            inconsistencies = []
            warnings = []
            
            # Extract all skills
            claimed_skills = self._extract_all_skills(resume_data)
            
            # Extract skills mentioned in experience
            experience_skills = self._extract_experience_skills(resume_data)
            
            # Check for skill-experience alignment
            alignment_issues = self._check_skill_experience_alignment(
                claimed_skills, experience_skills
            )
            inconsistencies.extend(alignment_issues)
            
            # Check for skill relationship consistency
            relationship_issues = self._check_skill_relationships(claimed_skills)
            warnings.extend(relationship_issues)
            
            # Check for industry relevance
            if industry_context:
                relevance_warnings = self._check_industry_relevance(
                    claimed_skills, industry_context
                )
                warnings.extend(relevance_warnings)
            
            return {
                'validation_type': 'skill_consistency',
                'passed': len(inconsistencies) == 0,
                'inconsistencies': inconsistencies,
                'warnings': warnings,
                'skill_coverage': self._calculate_skill_coverage(claimed_skills, experience_skills),
                'confidence': self._calculate_skill_confidence(inconsistencies, warnings)
            }
            
        except Exception as e:
            logger.error("Skill validation failed", error=str(e))
            return {
                'validation_type': 'skill_consistency',
                'passed': False,
                'error': str(e)
            }
    
    def _extract_all_skills(self, resume_data: JSONResume) -> List[str]:
        """Extract all claimed skills from resume."""
        skills = []
        
        for skill in resume_data.skills:
            if hasattr(skill, 'name'):
                skills.append(skill.name.lower())
            if hasattr(skill, 'keywords'):
                skills.extend([kw.lower() for kw in skill.keywords])
        
        return list(set(skills))  # Remove duplicates
    
    def _extract_experience_skills(self, resume_data: JSONResume) -> List[str]:
        """Extract skills mentioned in work experience and projects."""
        experience_skills = []
        
        # From work experience
        for work in resume_data.work:
            text = f"{work.position} {work.summary or ''} {' '.join(work.highlights)}"
            skills = self._extract_skills_from_text(text)
            experience_skills.extend(skills)
        
        # From projects
        for project in resume_data.projects:
            text = f"{project.description or ''} {' '.join(project.highlights)} {' '.join(project.keywords)}"
            skills = self._extract_skills_from_text(text)
            experience_skills.extend(skills)
        
        return list(set(experience_skills))
    
    def _extract_skills_from_text(self, text: str) -> List[str]:
        """Extract technical skills mentioned in text."""
        text_lower = text.lower()
        found_skills = []
        
        # Check against all known skills
        for category, skills in self.skill_categories.items():
            for skill in skills:
                if skill in text_lower:
                    found_skills.append(skill)
        
        return found_skills
    
    def _check_skill_experience_alignment(
        self,
        claimed_skills: List[str],
        experience_skills: List[str]
    ) -> List[Dict[str, Any]]:
        """Check alignment between claimed and demonstrated skills."""
        
        inconsistencies = []
        
        # Skills claimed but not demonstrated
        undemonstrated_skills = [
            skill for skill in claimed_skills
            if skill not in experience_skills
        ]
        
        # Only flag if it's a significant portion of claimed skills
        if len(undemonstrated_skills) > len(claimed_skills) * 0.4:  # 40% threshold
            inconsistencies.append({
                'type': 'undemonstrated_skills',
                'severity': 'medium',
                'description': f"{len(undemonstrated_skills)} skills claimed but not demonstrated in experience",
                'skills': undemonstrated_skills[:5]  # Show first 5
            })
        
        return inconsistencies
    
    def _check_skill_relationships(self, claimed_skills: List[str]) -> List[Dict[str, Any]]:
        """Check for missing related skills."""
        
        warnings = []
        
        for skill, related_skills in self.skill_relationships.items():
            if skill in claimed_skills:
                missing_related = [
                    related for related in related_skills
                    if related not in claimed_skills
                ]
                
                if len(missing_related) > len(related_skills) * 0.7:  # 70% missing
                    warnings.append({
                        'type': 'missing_related_skills',
                        'description': f"Claims {skill} but missing common related skills",
                        'missing_skills': missing_related
                    })
        
        return warnings
    
    def _check_industry_relevance(
        self,
        claimed_skills: List[str],
        industry_context: str
    ) -> List[Dict[str, Any]]:
        """Check if skills are relevant to industry context."""
        
        warnings = []
        
        # This is a simplified check - in practice, you'd have more sophisticated
        # industry skill mappings
        industry_lower = industry_context.lower()
        
        irrelevant_count = 0
        
        # Simple heuristics for common industry mismatches
        if 'finance' in industry_lower:
            irrelevant_skills = ['photoshop', 'sketch', 'figma']
            irrelevant_count = sum(1 for skill in claimed_skills if skill in irrelevant_skills)
        elif 'design' in industry_lower:
            irrelevant_skills = ['kubernetes', 'docker', 'aws']
            irrelevant_count = sum(1 for skill in claimed_skills if skill in irrelevant_skills)
        
        if irrelevant_count > 3:
            warnings.append({
                'type': 'industry_skill_mismatch',
                'description': f"Some skills may not be relevant to {industry_context} industry"
            })
        
        return warnings
    
    def _calculate_skill_coverage(
        self,
        claimed_skills: List[str],
        experience_skills: List[str]
    ) -> float:
        """Calculate percentage of claimed skills that are demonstrated."""
        
        if not claimed_skills:
            return 1.0
        
        demonstrated_count = sum(
            1 for skill in claimed_skills
            if skill in experience_skills
        )
        
        return demonstrated_count / len(claimed_skills)
    
    def _calculate_skill_confidence(
        self,
        inconsistencies: List[Dict[str, Any]],
        warnings: List[Dict[str, Any]]
    ) -> float:
        """Calculate confidence score for skill validation."""
        
        confidence = 1.0
        
        # Deduct for inconsistencies
        for inconsistency in inconsistencies:
            severity = inconsistency.get('severity', 'medium')
            if severity == 'high':
                confidence -= 0.3
            elif severity == 'medium':
                confidence -= 0.2
            else:
                confidence -= 0.1
        
        # Minor deduction for warnings
        confidence -= len(warnings) * 0.05
        
        return max(0.0, min(1.0, confidence))


class ChangeValidator:
    """Validate proposed changes for accuracy and consistency."""
    
    def __init__(self):
        self.change_types = {
            'factual_addition': 'low_risk',
            'quantification_enhancement': 'medium_risk',
            'keyword_integration': 'low_risk',
            'achievement_modification': 'high_risk',
            'date_change': 'high_risk',
            'title_change': 'medium_risk'
        }
    
    def validate_proposed_changes(
        self,
        original_content: Dict[str, Any],
        proposed_changes: List[Dict[str, Any]],
        strictness: str = 'standard'
    ) -> Dict[str, Any]:
        """Validate proposed changes against original content."""
        
        try:
            validated_changes = []
            rejected_changes = []
            warnings = []
            
            for change in proposed_changes:
                validation_result = self._validate_single_change(
                    change, original_content, strictness
                )
                
                if validation_result['approved']:
                    validated_changes.append({
                        **change,
                        'validation_notes': validation_result['notes']
                    })
                else:
                    rejected_changes.append({
                        **change,
                        'rejection_reason': validation_result['reason']
                    })
                
                if validation_result.get('warnings'):
                    warnings.extend(validation_result['warnings'])
            
            return {
                'validation_type': 'change_validation',
                'total_changes': len(proposed_changes),
                'approved_changes': validated_changes,
                'rejected_changes': rejected_changes,
                'warnings': warnings,
                'approval_rate': len(validated_changes) / len(proposed_changes) if proposed_changes else 1.0
            }
            
        except Exception as e:
            logger.error("Change validation failed", error=str(e))
            return {
                'validation_type': 'change_validation',
                'error': str(e)
            }
    
    def _validate_single_change(
        self,
        change: Dict[str, Any],
        original_content: Dict[str, Any],
        strictness: str
    ) -> Dict[str, Any]:
        """Validate a single proposed change."""
        
        change_type = change.get('type', 'unknown')
        original_text = change.get('original_text', '')
        new_text = change.get('new_text', '')
        
        # Base validation
        if not new_text or new_text == original_text:
            return {
                'approved': False,
                'reason': 'No meaningful change detected'
            }
        
        # Check for fact preservation
        fact_check = self._check_fact_preservation(original_text, new_text)
        if not fact_check['facts_preserved']:
            return {
                'approved': False,
                'reason': f"Facts not preserved: {fact_check['issue']}"
            }
        
        # Check change magnitude
        magnitude_check = self._check_change_magnitude(original_text, new_text, strictness)
        if not magnitude_check['acceptable']:
            return {
                'approved': False,
                'reason': f"Change too significant: {magnitude_check['issue']}"
            }
        
        # Check for plausibility
        plausibility_check = self._check_change_plausibility(new_text)
        warnings = []
        if not plausibility_check['plausible']:
            if strictness == 'strict':
                return {
                    'approved': False,
                    'reason': f"Implausible content: {plausibility_check['issue']}"
                }
            else:
                warnings.append(f"Plausibility concern: {plausibility_check['issue']}")
        
        return {
            'approved': True,
            'notes': f"Change approved with {change_type} modification",
            'warnings': warnings
        }
    
    def _check_fact_preservation(self, original: str, modified: str) -> Dict[str, Any]:
        """Check if core facts are preserved in the modification."""
        
        # Extract key factual elements (numbers, dates, company names, etc.)
        original_facts = self._extract_factual_elements(original)
        modified_facts = self._extract_factual_elements(modified)
        
        # Check for removed or significantly changed facts
        for fact_type, original_values in original_facts.items():
            modified_values = modified_facts.get(fact_type, [])
            
            # For numbers, allow reasonable enhancement but not complete changes
            if fact_type == 'numbers':
                for orig_num in original_values:
                    # Check if original number is preserved or reasonably enhanced
                    if not any(self._is_reasonable_numeric_change(orig_num, mod_num) 
                              for mod_num in modified_values):
                        return {
                            'facts_preserved': False,
                            'issue': f"Original number {orig_num} significantly changed or removed"
                        }
            
            # For dates and names, require exact preservation
            elif fact_type in ['dates', 'companies']:
                for orig_value in original_values:
                    if orig_value not in modified_values:
                        return {
                            'facts_preserved': False,
                            'issue': f"Original {fact_type[:-1]} '{orig_value}' removed or changed"
                        }
        
        return {'facts_preserved': True}
    
    def _extract_factual_elements(self, text: str) -> Dict[str, List[str]]:
        """Extract factual elements from text."""
        
        facts = {
            'numbers': [],
            'dates': [],
            'companies': [],
            'percentages': []
        }
        
        # Extract numbers
        number_pattern = r'\b\d+(?:,\d{3})*(?:\.\d+)?\b'
        facts['numbers'] = re.findall(number_pattern, text)
        
        # Extract percentages
        percentage_pattern = r'\d+(?:\.\d+)?%'
        facts['percentages'] = re.findall(percentage_pattern, text)
        
        # Extract years (dates)
        year_pattern = r'\b(19|20)\d{2}\b'
        facts['dates'] = re.findall(year_pattern, text)
        
        # Extract potential company names (capitalized words)
        company_pattern = r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b'
        potential_companies = re.findall(company_pattern, text)
        # Filter out common non-company words
        exclude_words = {'January', 'February', 'March', 'April', 'May', 'June',
                        'July', 'August', 'September', 'October', 'November', 'December',
                        'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'}
        facts['companies'] = [comp for comp in potential_companies if comp not in exclude_words]
        
        return facts
    
    def _is_reasonable_numeric_change(self, original: str, modified: str) -> bool:
        """Check if numeric change is reasonable (not fabricated)."""
        
        try:
            orig_val = float(original.replace(',', ''))
            mod_val = float(modified.replace(',', ''))
            
            # Allow up to 20% increase (for reasonable rounding/enhancement)
            # but don't allow decreases or large increases
            ratio = mod_val / orig_val if orig_val > 0 else float('inf')
            
            return 1.0 <= ratio <= 1.2  # 0% to 20% increase allowed
            
        except (ValueError, ZeroDivisionError):
            return False
    
    def _check_change_magnitude(self, original: str, modified: str, strictness: str) -> Dict[str, Any]:
        """Check if change magnitude is appropriate."""
        
        # Calculate text similarity
        original_words = set(original.lower().split())
        modified_words = set(modified.lower().split())
        
        # Jaccard similarity
        intersection = len(original_words & modified_words)
        union = len(original_words | modified_words)
        similarity = intersection / union if union > 0 else 0
        
        # Set thresholds based on strictness
        min_similarity = {
            'lenient': 0.3,
            'standard': 0.5,
            'strict': 0.7
        }.get(strictness, 0.5)
        
        if similarity < min_similarity:
            return {
                'acceptable': False,
                'issue': f"Change too significant (similarity: {similarity:.2f})"
            }
        
        return {'acceptable': True}
    
    def _check_change_plausibility(self, text: str) -> Dict[str, Any]:
        """Check if modified content is plausible."""
        
        # Check for extreme claims that might be fabricated
        extreme_patterns = [
            (r'(\d+)%', 500, 'percentage'),  # >500% improvement
            (r'\$(\d+(?:,\d{3})*)', 1000000, 'dollar_amount'),  # >$1M
            (r'(\d+)x', 10, 'multiplier'),  # >10x improvement
        ]
        
        for pattern, threshold, claim_type in extreme_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    value = float(match.replace(',', ''))
                    if value > threshold:
                        return {
                            'plausible': False,
                            'issue': f"Extreme {claim_type} claim: {value}"
                        }
                except ValueError:
                    continue
        
        return {'plausible': True}