"""
BulletPolisher Agent - Core v1.2 requirement.

Specialized agent for polishing resume bullet points with:
- Impact quantification
- Action verb enhancement  
- ATS keyword integration
- Industry-specific optimization
"""

import json
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from ...core.logging import get_logger
from ...services.simple_llm import get_simple_llm_service
from ...core.exceptions import AgentExecutionError
from ..base_agent import BaseAgent

logger = get_logger(__name__)


class BulletPointAnalysis(BaseModel):
    """Analysis of a single bullet point."""
    original_text: str = Field(..., description="Original bullet point text")
    impact_score: float = Field(..., description="Impact score 0-10", ge=0, le=10)
    has_quantification: bool = Field(..., description="Whether it has quantifiable metrics")
    action_verb_strength: float = Field(..., description="Action verb strength 0-10", ge=0, le=10)
    keyword_density: float = Field(..., description="Industry keyword density 0-10", ge=0, le=10)
    improvement_areas: List[str] = Field(..., description="Areas needing improvement")
    suggested_keywords: List[str] = Field(default_factory=list, description="Suggested keywords to add")


class PolishedBulletPoint(BaseModel):
    """Polished version of a bullet point."""
    original: str = Field(..., description="Original bullet point")
    polished: str = Field(..., description="Polished version")
    improvements: List[str] = Field(..., description="List of improvements made")
    impact_increase: float = Field(..., description="Estimated impact increase percentage")
    keywords_added: List[str] = Field(default_factory=list, description="Keywords added for ATS")
    confidence_score: float = Field(..., description="Confidence in improvements", ge=0, le=1)


class BulletPolishingResult(BaseModel):
    """Result of bullet polishing operation."""
    polished_bullets: List[PolishedBulletPoint] = Field(..., description="Polished bullet points")
    overall_improvement: float = Field(..., description="Overall improvement percentage")
    total_keywords_added: int = Field(..., description="Total keywords added")
    recommendations: List[str] = Field(..., description="Additional recommendations")
    updated_resume: Optional[Dict[str, Any]] = Field(None, description="Updated resume structure")


class BulletPolisherAgent(BaseAgent):
    """
    BulletPolisher Agent for resume optimization.
    
    Core capabilities:
    - Analyzes bullet points for impact and clarity
    - Quantifies achievements where possible  
    - Enhances action verbs for stronger impact
    - Integrates ATS-friendly keywords
    - Maintains factual accuracy (no fabrication)
    """
    
    def __init__(self):
        super().__init__(
            agent_name="BulletPolisher",
            agent_type="bullet_polisher",
            description="Specialized agent for polishing resume bullet points with quantification and keyword optimization"
        )
        
        # Action verb categories for enhancement
        self.action_verbs = {
            "leadership": ["led", "managed", "directed", "supervised", "coordinated", "orchestrated", "spearheaded"],
            "achievement": ["achieved", "accomplished", "delivered", "exceeded", "surpassed", "optimized", "improved"],
            "creation": ["created", "developed", "designed", "built", "established", "implemented", "launched"],
            "analysis": ["analyzed", "evaluated", "assessed", "investigated", "researched", "identified", "diagnosed"],
            "collaboration": ["collaborated", "partnered", "facilitated", "coordinated", "liaised", "engaged", "unified"],
            "technical": ["engineered", "programmed", "configured", "automated", "integrated", "deployed", "architected"]
        }
        
        # Common quantification patterns
        self.quantification_patterns = {
            "percentage": r'(\d+(?:\.\d+)?)\s*%',
            "dollar_amount": r'\$\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*([KMB])?',
            "time_period": r'(\d+)\s*(weeks?|months?|years?|days?)',
            "count": r'(\d+(?:,\d+)*)\s*(people|users|customers|projects|systems?|applications?)',
            "multiplier": r'(\d+(?:\.\d+)?)\s*[xX×]'
        }
    
    async def execute(
        self,
        resume_data: Optional[Dict[str, Any]] = None,
        job_description: Optional[str] = None,
        user_preferences: Optional[Dict[str, Any]] = None,
        focus_areas: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Execute bullet polishing workflow.
        
        Args:
            resume_data: Structured resume data
            job_description: Target job description for ATS optimization
            user_preferences: User preferences for style and tone
            focus_areas: Specific areas to focus on (e.g., ['quantification', 'keywords'])
        
        Returns:
            BulletPolishingResult with polished bullets and analysis
        """
        try:
            logger.info("Starting BulletPolisher execution")
            
            if not resume_data:
                raise AgentExecutionError("No resume data provided for bullet polishing")
            
            # Extract bullet points from resume
            bullet_points = self._extract_bullet_points(resume_data)
            
            if not bullet_points:
                logger.warning("No bullet points found in resume")
                return {
                    "polished_bullets": [],
                    "overall_improvement": 0.0,
                    "total_keywords_added": 0,
                    "recommendations": ["添加具体的工作成果和项目经验要点"]
                }
            
            # Analyze current bullet points
            analyses = await self._analyze_bullet_points(bullet_points, job_description)
            
            # Polish each bullet point
            polished_results = await self._polish_bullet_points(
                analyses, 
                job_description, 
                user_preferences or {},
                focus_areas or ["quantification", "keywords", "impact"]
            )
            
            # Generate overall recommendations
            recommendations = self._generate_recommendations(analyses, polished_results)
            
            # Update resume structure with polished bullets
            updated_resume = self._update_resume_with_polished_bullets(
                resume_data, 
                polished_results
            )
            
            # Calculate metrics
            total_keywords = sum(len(p.keywords_added) for p in polished_results)
            avg_improvement = sum(p.impact_increase for p in polished_results) / len(polished_results)
            
            result = BulletPolishingResult(
                polished_bullets=polished_results,
                overall_improvement=avg_improvement,
                total_keywords_added=total_keywords,
                recommendations=recommendations,
                updated_resume=updated_resume
            )
            
            logger.info(f"BulletPolisher completed: {len(polished_results)} bullets polished, "
                       f"{avg_improvement:.1f}% avg improvement")
            
            return result.dict()
            
        except Exception as e:
            logger.error(f"BulletPolisher execution failed: {str(e)}", exc_info=True)
            raise AgentExecutionError(f"BulletPolisher failed: {str(e)}")
    
    def _extract_bullet_points(self, resume_data: Dict[str, Any]) -> List[str]:
        """Extract all bullet points from resume data."""
        bullet_points = []
        
        try:
            # Extract from experience section
            work_experience = resume_data.get("work", [])
            for job in work_experience:
                highlights = job.get("highlights", [])
                bullet_points.extend(highlights)
            
            # Extract from projects section
            projects = resume_data.get("projects", [])
            for project in projects:
                highlights = project.get("highlights", [])
                if highlights:
                    bullet_points.extend(highlights)
                description = project.get("description", "")
                if description and description not in bullet_points:
                    bullet_points.append(description)
            
            # Extract from volunteer section
            volunteer = resume_data.get("volunteer", [])
            for vol in volunteer:
                highlights = vol.get("highlights", [])
                bullet_points.extend(highlights)
            
            # Clean and filter bullet points
            cleaned_bullets = []
            for bullet in bullet_points:
                if isinstance(bullet, str) and len(bullet.strip()) > 10:
                    cleaned_bullets.append(bullet.strip())
            
            logger.debug(f"Extracted {len(cleaned_bullets)} bullet points from resume")
            return cleaned_bullets
            
        except Exception as e:
            logger.error(f"Bullet point extraction failed: {str(e)}")
            return []
    
    async def _analyze_bullet_points(
        self, 
        bullet_points: List[str], 
        job_description: Optional[str] = None
    ) -> List[BulletPointAnalysis]:
        """Analyze bullet points for improvement opportunities."""
        try:
            analyses = []
            
            for bullet in bullet_points:
                analysis = BulletPointAnalysis(
                    original_text=bullet,
                    impact_score=self._calculate_impact_score(bullet),
                    has_quantification=self._has_quantification(bullet),
                    action_verb_strength=self._assess_action_verb_strength(bullet),
                    keyword_density=self._calculate_keyword_density(bullet, job_description),
                    improvement_areas=self._identify_improvement_areas(bullet),
                    suggested_keywords=self._suggest_keywords(bullet, job_description)
                )
                analyses.append(analysis)
            
            logger.debug(f"Analyzed {len(analyses)} bullet points")
            return analyses
            
        except Exception as e:
            logger.error(f"Bullet point analysis failed: {str(e)}")
            return []
    
    async def _polish_bullet_points(
        self,
        analyses: List[BulletPointAnalysis],
        job_description: Optional[str] = None,
        user_preferences: Dict[str, Any] = None,
        focus_areas: List[str] = None
    ) -> List[PolishedBulletPoint]:
        """Polish bullet points using LLM with structured prompts."""
        try:
            polished_results = []
            
            # Get LLM service
            llm_service = await get_simple_llm_service()
            
            for analysis in analyses:
                # Create polishing prompt
                prompt = self._create_polishing_prompt(
                    analysis, job_description, user_preferences, focus_areas
                )
                
                # Get LLM response
                response = await llm_service.generate_structured_response(
                    messages=[SystemMessage(content=prompt)],
                    response_schema=PolishedBulletPoint
                )
                
                if response:
                    polished_results.append(response)
                else:
                    # Fallback: basic polishing without LLM
                    fallback_result = self._basic_polish(analysis)
                    polished_results.append(fallback_result)
            
            logger.debug(f"Polished {len(polished_results)} bullet points")
            return polished_results
            
        except Exception as e:
            logger.error(f"Bullet polishing failed: {str(e)}")
            # Return fallback results
            return [self._basic_polish(analysis) for analysis in analyses]
    
    def _create_polishing_prompt(
        self,
        analysis: BulletPointAnalysis,
        job_description: Optional[str] = None,
        user_preferences: Dict[str, Any] = None,
        focus_areas: List[str] = None
    ) -> str:
        """Create structured prompt for bullet point polishing."""
        
        prompt = f"""你是一个专业的简历优化专家。请优化以下简历要点，严格遵守以下原则：

**原始要点**: {analysis.original_text}

**当前分析**:
- 影响力得分: {analysis.impact_score}/10
- 有量化数据: {'是' if analysis.has_quantification else '否'}
- 动词强度: {analysis.action_verb_strength}/10
- 关键词密度: {analysis.keyword_density}/10
- 改进领域: {', '.join(analysis.improvement_areas)}

**优化原则**:
1. **绝对禁止编造**: 不得添加任何虚假数据、数字或事实
2. **保持真实性**: 只能基于原有信息进行表达优化
3. **量化优化**: 如果原文有数字，可以用更专业的方式表达
4. **动词增强**: 使用更有力的动作动词
5. **关键词整合**: 自然地融入行业关键词
6. **结构优化**: 采用 "动词 + 具体行为 + 量化结果 + 业务影响" 结构

**建议关键词**: {', '.join(analysis.suggested_keywords)}

**用户偏好**:
- 语言风格: {user_preferences.get('tone', '专业简洁')}
- 行业领域: {user_preferences.get('industry', '通用')}

**目标职位信息**:
{job_description[:500] + '...' if job_description and len(job_description) > 500 else job_description or '未提供'}

请返回优化后的要点，确保：
1. 保持原意不变
2. 提升表达力度和专业性
3. 自然融入相关关键词
4. 不添加任何虚假信息

格式要求：返回 PolishedBulletPoint JSON 结构，包含：
- original: 原文
- polished: 优化版本  
- improvements: 改进列表
- impact_increase: 预估影响力提升百分比
- keywords_added: 添加的关键词列表
- confidence_score: 优化信心度 (0-1)
"""

        return prompt
    
    def _basic_polish(self, analysis: BulletPointAnalysis) -> PolishedBulletPoint:
        """Basic polishing without LLM as fallback."""
        original = analysis.original_text
        polished = original
        improvements = []
        keywords_added = []
        
        # Basic enhancements
        if analysis.action_verb_strength < 7:
            # Try to enhance action verb
            first_word = original.split()[0].lower() if original.split() else ""
            if first_word in ["did", "was", "helped", "worked"]:
                stronger_verbs = {"did": "执行", "was": "负责", "helped": "协助", "worked": "参与"}
                if first_word in stronger_verbs:
                    polished = polished.replace(first_word, stronger_verbs[first_word], 1)
                    improvements.append("增强了动作动词")
        
        if not analysis.has_quantification:
            improvements.append("建议添加具体数据量化")
        
        if analysis.keyword_density < 5:
            improvements.append("建议增加行业关键词")
        
        return PolishedBulletPoint(
            original=original,
            polished=polished,
            improvements=improvements,
            impact_increase=5.0,  # Conservative estimate
            keywords_added=keywords_added,
            confidence_score=0.6
        )
    
    def _calculate_impact_score(self, bullet_point: str) -> float:
        """Calculate impact score of a bullet point."""
        score = 5.0  # Base score
        
        # Check for quantification
        if self._has_quantification(bullet_point):
            score += 2.0
        
        # Check for strong action verbs
        first_word = bullet_point.split()[0].lower() if bullet_point.split() else ""
        strong_verbs = ["led", "managed", "created", "developed", "improved", "increased", "achieved"]
        if first_word in strong_verbs:
            score += 1.5
        
        # Check for business impact words
        impact_words = ["增长", "提升", "优化", "节省", "改进", "创新", "leadership", "revenue", "efficiency"]
        if any(word in bullet_point.lower() for word in impact_words):
            score += 1.0
        
        # Length consideration (too short or too long reduces impact)
        length = len(bullet_point.split())
        if 8 <= length <= 20:
            score += 0.5
        elif length < 5 or length > 30:
            score -= 1.0
        
        return min(max(score, 0), 10)
    
    def _has_quantification(self, bullet_point: str) -> bool:
        """Check if bullet point contains quantifiable metrics."""
        for pattern in self.quantification_patterns.values():
            if re.search(pattern, bullet_point, re.IGNORECASE):
                return True
        
        # Check for other numeric indicators
        numeric_indicators = [r'\d+%', r'\$\d+', r'\d+[KMB]', r'\d+\s*(times|x)', r'\d+\s*people']
        for pattern in numeric_indicators:
            if re.search(pattern, bullet_point, re.IGNORECASE):
                return True
        
        return False
    
    def _assess_action_verb_strength(self, bullet_point: str) -> float:
        """Assess the strength of action verbs used."""
        first_word = bullet_point.split()[0].lower() if bullet_point.split() else ""
        
        # Strong action verbs
        if first_word in ["led", "managed", "directed", "spearheaded", "orchestrated"]:
            return 9.0
        elif first_word in ["created", "developed", "built", "designed", "implemented"]:
            return 8.0
        elif first_word in ["improved", "optimized", "enhanced", "streamlined", "automated"]:
            return 7.5
        elif first_word in ["achieved", "delivered", "completed", "executed", "performed"]:
            return 7.0
        elif first_word in ["collaborated", "coordinated", "facilitated", "supported"]:
            return 6.0
        elif first_word in ["helped", "assisted", "participated", "contributed"]:
            return 4.0
        elif first_word in ["was", "did", "worked", "handled"]:
            return 2.0
        
        return 5.0  # Default for other verbs
    
    def _calculate_keyword_density(self, bullet_point: str, job_description: Optional[str] = None) -> float:
        """Calculate keyword density score."""
        if not job_description:
            return 5.0  # Neutral score without JD context
        
        # Extract keywords from job description (simplified)
        jd_words = set(word.lower() for word in job_description.split() if len(word) > 3)
        bullet_words = set(word.lower() for word in bullet_point.split())
        
        # Calculate overlap
        overlap = len(jd_words.intersection(bullet_words))
        total_jd_keywords = len(jd_words)
        
        if total_jd_keywords > 0:
            density_ratio = overlap / min(total_jd_keywords, 20)  # Cap at 20 for calculation
            return min(density_ratio * 10, 10)
        
        return 5.0
    
    def _identify_improvement_areas(self, bullet_point: str) -> List[str]:
        """Identify areas that need improvement."""
        areas = []
        
        if not self._has_quantification(bullet_point):
            areas.append("缺少量化数据")
        
        if self._assess_action_verb_strength(bullet_point) < 6:
            areas.append("动作动词可以更强")
        
        if len(bullet_point.split()) < 8:
            areas.append("内容过于简短")
        elif len(bullet_point.split()) > 25:
            areas.append("内容过长需要精简")
        
        if not any(word in bullet_point.lower() for word in ["项目", "团队", "系统", "流程", "客户", "产品"]):
            areas.append("缺少具体业务场景")
        
        return areas
    
    def _suggest_keywords(self, bullet_point: str, job_description: Optional[str] = None) -> List[str]:
        """Suggest keywords that could be naturally integrated."""
        suggestions = []
        
        # Industry-specific keywords based on bullet context
        if any(word in bullet_point.lower() for word in ["开发", "系统", "技术"]):
            suggestions.extend(["软件开发", "系统架构", "技术优化", "代码质量"])
        
        if any(word in bullet_point.lower() for word in ["管理", "团队", "领导"]):
            suggestions.extend(["项目管理", "团队协作", "领导力", "跨部门沟通"])
        
        if any(word in bullet_point.lower() for word in ["分析", "数据", "报告"]):
            suggestions.extend(["数据分析", "业务洞察", "决策支持", "KPI追踪"])
        
        # Extract relevant keywords from job description
        if job_description:
            jd_lower = job_description.lower()
            common_keywords = ["agile", "scrum", "ci/cd", "云计算", "微服务", "DevOps", "产品管理"]
            for keyword in common_keywords:
                if keyword.lower() in jd_lower and keyword not in bullet_point:
                    suggestions.append(keyword)
        
        return suggestions[:5]  # Limit to top 5 suggestions
    
    def _generate_recommendations(
        self, 
        analyses: List[BulletPointAnalysis], 
        polished_results: List[PolishedBulletPoint]
    ) -> List[str]:
        """Generate overall recommendations based on analysis."""
        recommendations = []
        
        # Analyze patterns across all bullets
        avg_impact = sum(a.impact_score for a in analyses) / len(analyses)
        quantified_count = sum(1 for a in analyses if a.has_quantification)
        strong_verbs_count = sum(1 for a in analyses if a.action_verb_strength >= 7)
        
        if avg_impact < 6:
            recommendations.append("建议增加具体的工作成果和业务影响描述")
        
        if quantified_count < len(analyses) * 0.6:
            recommendations.append("建议在更多要点中添加量化数据（如百分比、数字、时间等）")
        
        if strong_verbs_count < len(analyses) * 0.7:
            recommendations.append("建议使用更有力的动作动词开头（如：主导、创建、优化等）")
        
        # Check overall improvement potential
        avg_improvement = sum(p.impact_increase for p in polished_results) / len(polished_results)
        if avg_improvement > 20:
            recommendations.append(f"预计整体简历影响力可提升 {avg_improvement:.1f}%")
        
        return recommendations
    
    def _update_resume_with_polished_bullets(
        self,
        resume_data: Dict[str, Any],
        polished_results: List[PolishedBulletPoint]
    ) -> Dict[str, Any]:
        """Update resume structure with polished bullets."""
        try:
            updated_resume = resume_data.copy()
            
            # Create mapping of original to polished
            polish_map = {result.original: result.polished for result in polished_results}
            
            # Update work experience
            if "work" in updated_resume:
                for job in updated_resume["work"]:
                    if "highlights" in job:
                        job["highlights"] = [
                            polish_map.get(highlight, highlight) 
                            for highlight in job["highlights"]
                        ]
            
            # Update projects
            if "projects" in updated_resume:
                for project in updated_resume["projects"]:
                    if "highlights" in project:
                        project["highlights"] = [
                            polish_map.get(highlight, highlight)
                            for highlight in project["highlights"]
                        ]
                    if "description" in project and project["description"] in polish_map:
                        project["description"] = polish_map[project["description"]]
            
            # Update volunteer experience
            if "volunteer" in updated_resume:
                for vol in updated_resume["volunteer"]:
                    if "highlights" in vol:
                        vol["highlights"] = [
                            polish_map.get(highlight, highlight)
                            for highlight in vol["highlights"]
                        ]
            
            # Add metadata
            updated_resume["_polishing_metadata"] = {
                "polished_at": datetime.utcnow().isoformat(),
                "bullets_polished": len(polished_results),
                "avg_improvement": sum(p.impact_increase for p in polished_results) / len(polished_results),
                "total_keywords_added": sum(len(p.keywords_added) for p in polished_results)
            }
            
            return updated_resume
            
        except Exception as e:
            logger.error(f"Resume update failed: {str(e)}")
            return resume_data