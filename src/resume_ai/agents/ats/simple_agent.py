"""
Simple ATS Matcher Agent for v1.2 architecture.

Focused on basic ATS scoring and optimization suggestions without complex dependencies.
"""

import time
from typing import Any, Dict, List, Optional

from ..base_agent import BaseAgent
from ...core.logging import get_logger
from ...core.exceptions import AgentExecutionError

logger = get_logger(__name__)


class ATSMatcherAgent(BaseAgent):
    """Simple ATS Matcher agent for resume-to-job matching and scoring."""
    
    def __init__(self):
        super().__init__(
            agent_name="ATSMatcher",
            agent_type="ats_matcher",
            description="Analyzes resume compatibility with ATS systems and provides optimization scores"
        )
    
    async def execute(
        self,
        resume_data: Optional[Dict[str, Any]] = None,
        job_description: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute ATS matching analysis.
        
        Args:
            resume_data: Structured resume data
            job_description: Target job description
        
        Returns:
            Dict containing ATS score, feedback, and recommendations
        """
        start_time = time.time()
        
        try:
            if not resume_data or not job_description:
                raise AgentExecutionError("Resume data and job description are required for ATS matching")
            
            # Perform ATS analysis
            result = await self._analyze_ats_compatibility(resume_data, job_description)
            
            self._track_execution(start_time, success=True)
            logger.info(f"ATS analysis completed with score: {result.get('ats_score', 0)}")
            
            return result
            
        except Exception as e:
            self._track_execution(start_time, success=False)
            self.last_error = str(e)
            logger.error(f"ATS matching failed: {str(e)}")
            raise AgentExecutionError(f"ATS matching failed: {str(e)}")
    
    async def _analyze_ats_compatibility(
        self, 
        resume_data: Dict[str, Any], 
        job_description: str
    ) -> Dict[str, Any]:
        """Analyze ATS compatibility between resume and job description."""
        
        # Extract key information
        resume_text = self._extract_resume_text(resume_data)
        jd_keywords = self._extract_jd_keywords(job_description)
        
        # Calculate component scores
        keyword_score = self._calculate_keyword_overlap(resume_text, jd_keywords)
        structure_score = self._analyze_resume_structure(resume_data)
        quantification_score = self._analyze_quantification(resume_text)
        
        # Calculate overall ATS score (weighted average)
        ats_score = (
            keyword_score * 0.5 + 
            structure_score * 0.3 + 
            quantification_score * 0.2
        )
        
        # Generate feedback and recommendations
        feedback = self._generate_ats_feedback(keyword_score, structure_score, quantification_score)
        recommendations = self._generate_recommendations(ats_score, keyword_score, quantification_score)
        
        return {
            "ats_score": round(ats_score, 1),
            "keyword_score": round(keyword_score, 1),
            "structure_score": round(structure_score, 1),
            "quantification_score": round(quantification_score, 1),
            "feedback": feedback,
            "missing_keywords": self._identify_missing_keywords(resume_text, jd_keywords),
            "recommendations": recommendations,
            "grade": self._calculate_grade(ats_score)
        }
    
    def _extract_resume_text(self, resume_data: Dict[str, Any]) -> str:
        """Extract searchable text from resume data."""
        text_parts = []
        
        # Extract from various sections
        if "basics" in resume_data:
            basics = resume_data["basics"]
            text_parts.extend([
                basics.get("name", ""),
                basics.get("label", ""),
                basics.get("summary", "")
            ])
        
        if "work" in resume_data:
            for job in resume_data["work"]:
                text_parts.extend([
                    job.get("position", ""),
                    job.get("company", ""),
                    job.get("summary", "")
                ])
                text_parts.extend(job.get("highlights", []))
        
        if "skills" in resume_data:
            for skill_category in resume_data["skills"]:
                text_parts.extend(skill_category.get("keywords", []))
        
        if "education" in resume_data:
            for edu in resume_data["education"]:
                text_parts.extend([
                    edu.get("institution", ""),
                    edu.get("area", ""),
                    edu.get("studyType", "")
                ])
        
        return " ".join(text_parts).lower()
    
    def _extract_jd_keywords(self, job_description: str) -> List[str]:
        """Extract important keywords from job description."""
        # Common technical keywords that are often important
        tech_keywords = [
            "python", "javascript", "react", "nodejs", "java", "sql", "aws", "docker",
            "kubernetes", "git", "agile", "scrum", "rest", "api", "mongodb", "postgresql",
            "redis", "microservices", "ci/cd", "devops", "machine learning", "data analysis"
        ]
        
        jd_lower = job_description.lower()
        found_keywords = []
        
        # Find technical keywords
        for keyword in tech_keywords:
            if keyword in jd_lower:
                found_keywords.append(keyword)
        
        # Extract other important terms (simplified approach)
        words = jd_lower.split()
        important_words = []
        
        for word in words:
            # Filter for potentially important terms
            if (len(word) > 4 and 
                word.isalpha() and 
                word not in ["experience", "required", "preferred", "knowledge", "skills"]):
                important_words.append(word)
        
        # Get top frequency words
        from collections import Counter
        word_freq = Counter(important_words)
        frequent_words = [word for word, count in word_freq.most_common(15)]
        
        return list(set(found_keywords + frequent_words))
    
    def _calculate_keyword_overlap(self, resume_text: str, jd_keywords: List[str]) -> float:
        """Calculate keyword overlap percentage."""
        if not jd_keywords:
            return 50.0  # Default score when no keywords to match
        
        matched_keywords = sum(1 for keyword in jd_keywords if keyword in resume_text)
        overlap_percentage = (matched_keywords / len(jd_keywords)) * 100
        
        return min(overlap_percentage, 100.0)
    
    def _analyze_resume_structure(self, resume_data: Dict[str, Any]) -> float:
        """Analyze resume structure for ATS compatibility."""
        structure_score = 60.0  # Base score
        
        # Check for essential sections
        required_sections = ["basics", "work", "skills"]
        for section in required_sections:
            if section in resume_data and resume_data[section]:
                structure_score += 10
        
        # Check contact information
        if "basics" in resume_data:
            basics = resume_data["basics"]
            if basics.get("email") and basics.get("phone"):
                structure_score += 10
        
        # Check work experience quality
        if "work" in resume_data and resume_data["work"]:
            work_items = resume_data["work"]
            if all("position" in job and "company" in job for job in work_items):
                structure_score += 10
            
            # Bonus for having highlights/bullets
            if any("highlights" in job and job["highlights"] for job in work_items):
                structure_score += 5
        
        return min(structure_score, 100.0)
    
    def _analyze_quantification(self, resume_text: str) -> float:
        """Analyze quantification in resume text."""
        import re
        
        quantification_patterns = [
            r'\d+%',  # Percentages
            r'\$\d+',  # Dollar amounts
            r'\d+[KMB]',  # Large numbers (K, M, B)
            r'\d+\s*(years?|months?)',  # Time periods
            r'\d+\s*(people|users|customers|projects)',  # Counts
            r'increased.*\d+',  # Improvement metrics
            r'reduced.*\d+',
            r'improved.*\d+'
        ]
        
        quantification_count = 0
        for pattern in quantification_patterns:
            matches = re.findall(pattern, resume_text, re.IGNORECASE)
            quantification_count += len(matches)
        
        # Score based on number of quantifications found
        if quantification_count >= 8:
            return 90.0
        elif quantification_count >= 5:
            return 75.0
        elif quantification_count >= 3:
            return 60.0
        elif quantification_count >= 1:
            return 40.0
        else:
            return 20.0
    
    def _generate_ats_feedback(
        self, 
        keyword_score: float, 
        structure_score: float, 
        quantification_score: float
    ) -> Dict[str, Any]:
        """Generate detailed ATS feedback."""
        
        overall_status = "优秀" if all(s > 70 for s in [keyword_score, structure_score, quantification_score]) else \
                        "良好" if all(s > 50 for s in [keyword_score, structure_score, quantification_score]) else \
                        "需要改进"
        
        feedback = {
            "overall_status": overall_status,
            "keyword_analysis": {
                "score": keyword_score,
                "status": "优秀" if keyword_score > 70 else "一般" if keyword_score > 40 else "较差",
                "recommendation": self._get_keyword_recommendation(keyword_score)
            },
            "structure_analysis": {
                "score": structure_score,
                "status": "标准" if structure_score > 80 else "需要优化",
                "recommendation": self._get_structure_recommendation(structure_score)
            },
            "quantification_analysis": {
                "score": quantification_score,
                "status": "充分" if quantification_score > 70 else "不足",
                "recommendation": self._get_quantification_recommendation(quantification_score)
            }
        }
        
        return feedback
    
    def _get_keyword_recommendation(self, score: float) -> str:
        """Get keyword-specific recommendation."""
        if score > 70:
            return "关键词匹配度良好，继续保持"
        elif score > 40:
            return "建议增加更多相关技术关键词"
        else:
            return "需要大量增加目标职位相关关键词"
    
    def _get_structure_recommendation(self, score: float) -> str:
        """Get structure-specific recommendation."""
        if score > 80:
            return "简历结构标准，ATS兼容性强"
        else:
            return "建议优化简历格式和章节结构"
    
    def _get_quantification_recommendation(self, score: float) -> str:
        """Get quantification-specific recommendation."""
        if score > 70:
            return "量化数据充分，展示效果好"
        else:
            return "建议添加更多量化成果和具体数据"
    
    def _identify_missing_keywords(self, resume_text: str, jd_keywords: List[str]) -> List[str]:
        """Identify important missing keywords."""
        missing = [kw for kw in jd_keywords if kw not in resume_text]
        # Sort by importance (length as a simple heuristic for importance)
        missing.sort(key=len, reverse=True)
        return missing[:8]  # Return top 8 missing keywords
    
    def _generate_recommendations(
        self, 
        ats_score: float, 
        keyword_score: float, 
        quantification_score: float
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        if ats_score < 60:
            recommendations.append("💡 简历整体需要大幅优化以提高ATS匹配度")
        
        if keyword_score < 50:
            recommendations.append("🔑 在工作经历中增加更多相关技术关键词")
            recommendations.append("📝 优化技能部分，突出核心技术栈")
        
        if quantification_score < 50:
            recommendations.append("📊 添加具体的数量、百分比和时间等量化数据")
            recommendations.append("🎯 用数字展示工作成果和影响力")
        
        if keyword_score < 70:
            recommendations.append("🏷️ 根据职位描述调整关键词使用频率")
        
        # Always include general best practices
        recommendations.extend([
            "✅ 保持标准的简历格式和清晰的章节结构",
            "📞 确保联系方式完整且格式正确"
        ])
        
        return recommendations[:6]  # Limit to top 6 recommendations
    
    def _calculate_grade(self, ats_score: float) -> str:
        """Calculate letter grade from ATS score."""
        if ats_score >= 90:
            return "A+"
        elif ats_score >= 85:
            return "A"
        elif ats_score >= 80:
            return "A-"
        elif ats_score >= 75:
            return "B+"
        elif ats_score >= 70:
            return "B"
        elif ats_score >= 65:
            return "B-"
        elif ats_score >= 60:
            return "C+"
        elif ats_score >= 55:
            return "C"
        elif ats_score >= 50:
            return "C-"
        elif ats_score >= 40:
            return "D"
        else:
            return "F"