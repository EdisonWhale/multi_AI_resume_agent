"""ATS matching algorithms and scoring utilities."""

import asyncio
import re
import math
from typing import Any, Dict, List, Optional, Set, Tuple
from collections import Counter, defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer

from ...core.logging import get_logger
from ...core.exceptions import MatchingError

logger = get_logger(__name__)


class KeywordMatcher:
    """Advanced keyword matching with BM25 and exact matching."""
    
    def __init__(self):
        self.skill_synonyms = {
            'javascript': ['js', 'node.js', 'nodejs', 'es6', 'es2015'],
            'python': ['py', 'python3', 'django', 'flask'],
            'react': ['reactjs', 'react.js'],
            'angular': ['angularjs', 'angular.js'],
            'vue': ['vuejs', 'vue.js'],
            'docker': ['containerization', 'containers'],
            'kubernetes': ['k8s', 'container orchestration'],
            'aws': ['amazon web services', 'cloud computing'],
            'machine learning': ['ml', 'artificial intelligence', 'ai'],
            'data science': ['data analysis', 'analytics', 'big data'],
        }
        
        # Common variations
        self.title_variations = {
            'senior': ['sr', 'sr.', 'lead', 'principal'],
            'junior': ['jr', 'jr.', 'entry', 'associate'],
            'engineer': ['developer', 'dev', 'programmer'],
            'manager': ['mgr', 'lead', 'director'],
        }
    
    def extract_keywords(self, text: str) -> Dict[str, Any]:
        """Extract keywords and phrases from text."""
        text = text.lower()
        
        # Extract technical skills
        technical_keywords = self._extract_technical_skills(text)
        
        # Extract job titles and roles
        job_titles = self._extract_job_titles(text)
        
        # Extract technologies and tools
        technologies = self._extract_technologies(text)
        
        # Extract soft skills
        soft_skills = self._extract_soft_skills(text)
        
        # Extract quantifiable metrics
        metrics = self._extract_metrics(text)
        
        return {
            'technical_skills': technical_keywords,
            'job_titles': job_titles,
            'technologies': technologies,
            'soft_skills': soft_skills,
            'metrics': metrics,
            'all_keywords': (
                technical_keywords + job_titles + 
                technologies + soft_skills
            )
        }
    
    def calculate_keyword_score(
        self,
        resume_keywords: Dict[str, List[str]],
        job_keywords: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        """Calculate comprehensive keyword matching score."""
        
        # Convert to sets for easier comparison
        resume_all = set(kw.lower() for kw in resume_keywords['all_keywords'])
        job_all = set(kw.lower() for kw in job_keywords['all_keywords'])
        
        # Expand with synonyms
        resume_expanded = self._expand_with_synonyms(resume_all)
        job_expanded = self._expand_with_synonyms(job_all)
        
        # Calculate exact matches
        exact_matches = resume_expanded.intersection(job_expanded)
        
        # Calculate category-wise scores
        category_scores = {}
        
        for category in ['technical_skills', 'technologies', 'soft_skills']:
            resume_cat = set(kw.lower() for kw in resume_keywords.get(category, []))
            job_cat = set(kw.lower() for kw in job_keywords.get(category, []))
            
            if job_cat:
                # Expand with synonyms
                resume_cat_exp = self._expand_with_synonyms(resume_cat)
                job_cat_exp = self._expand_with_synonyms(job_cat)
                
                matches = resume_cat_exp.intersection(job_cat_exp)
                score = len(matches) / len(job_cat_exp) if job_cat_exp else 0.0
                
                category_scores[category] = {
                    'score': score,
                    'matches': list(matches),
                    'missing': list(job_cat_exp - resume_cat_exp),
                    'total_required': len(job_cat_exp)
                }
            else:
                category_scores[category] = {
                    'score': 1.0,  # No requirements in this category
                    'matches': [],
                    'missing': [],
                    'total_required': 0
                }
        
        # Calculate overall score
        if job_expanded:
            overall_score = len(exact_matches) / len(job_expanded)
        else:
            overall_score = 1.0
        
        # BM25 score for ranking
        bm25_score = self._calculate_bm25_score(
            resume_keywords['all_keywords'],
            job_keywords['all_keywords']
        )
        
        return {
            'overall_score': overall_score * 100,  # Convert to percentage
            'bm25_score': bm25_score,
            'exact_matches': list(exact_matches),
            'missing_keywords': list(job_expanded - resume_expanded),
            'category_scores': category_scores,
            'match_ratio': len(exact_matches) / len(job_expanded) if job_expanded else 1.0
        }
    
    def _extract_technical_skills(self, text: str) -> List[str]:
        """Extract technical skills from text."""
        technical_patterns = [
            r'\b(?:python|java|javascript|typescript|c\+\+|c#|php|ruby|go|rust|swift|kotlin)\b',
            r'\b(?:react|angular|vue|svelte|ember)\b',
            r'\b(?:node\.?js|express|django|flask|spring|laravel)\b',
            r'\b(?:mysql|postgresql|mongodb|redis|elasticsearch)\b',
            r'\b(?:aws|azure|gcp|docker|kubernetes|terraform)\b',
            r'\b(?:git|jenkins|circleci|travis|github|gitlab)\b',
            r'\b(?:linux|unix|windows|macos)\b',
            r'\b(?:agile|scrum|kanban|devops|ci/cd)\b'
        ]
        
        skills = []
        for pattern in technical_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            skills.extend(matches)
        
        return list(set(skills))
    
    def _extract_job_titles(self, text: str) -> List[str]:
        """Extract job titles and roles."""
        title_patterns = [
            r'\b(?:senior|junior|lead|principal|staff)\s+(?:engineer|developer|architect|manager)\b',
            r'\b(?:software|web|mobile|frontend|backend|fullstack|full-stack)\s+(?:engineer|developer)\b',
            r'\b(?:data|machine learning|ai|devops|security)\s+engineer\b',
            r'\b(?:product|project|engineering|technical)\s+manager\b',
            r'\b(?:cto|cio|vp|director)\b'
        ]
        
        titles = []
        for pattern in title_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            titles.extend(matches)
        
        return list(set(titles))
    
    def _extract_technologies(self, text: str) -> List[str]:
        """Extract technologies and tools."""
        tech_patterns = [
            r'\b(?:tensorflow|pytorch|scikit-learn|pandas|numpy)\b',
            r'\b(?:vscode|intellij|eclipse|sublime|atom)\b',
            r'\b(?:slack|jira|confluence|notion|trello)\b',
            r'\b(?:postman|swagger|graphql|rest|api)\b'
        ]
        
        technologies = []
        for pattern in tech_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            technologies.extend(matches)
        
        return list(set(technologies))
    
    def _extract_soft_skills(self, text: str) -> List[str]:
        """Extract soft skills."""
        soft_skill_patterns = [
            r'\b(?:leadership|communication|teamwork|collaboration)\b',
            r'\b(?:problem.solving|analytical|critical.thinking)\b',
            r'\b(?:mentoring|coaching|training|teaching)\b',
            r'\b(?:project.management|time.management|organization)\b'
        ]
        
        soft_skills = []
        for pattern in soft_skill_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            soft_skills.extend(matches)
        
        return list(set(soft_skills))
    
    def _extract_metrics(self, text: str) -> List[str]:
        """Extract quantifiable metrics."""
        metric_patterns = [
            r'\d+%\s*(?:increase|improvement|reduction|growth)',
            r'\$\d+(?:k|m|b)?\s*(?:revenue|savings|budget)',
            r'\d+\s*(?:years?|months?)\s*(?:experience|exp)',
            r'\d+\+?\s*(?:team|people|members|users|customers)',
            r'\d+x\s*(?:faster|improvement|increase)'
        ]
        
        metrics = []
        for pattern in metric_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            metrics.extend(matches)
        
        return list(set(metrics))
    
    def _expand_with_synonyms(self, keywords: Set[str]) -> Set[str]:
        """Expand keywords with synonyms."""
        expanded = set(keywords)
        
        for keyword in keywords:
            # Check direct synonyms
            for main_term, synonyms in self.skill_synonyms.items():
                if keyword == main_term or keyword in synonyms:
                    expanded.add(main_term)
                    expanded.update(synonyms)
            
            # Check title variations
            for main_title, variations in self.title_variations.items():
                if keyword == main_title or keyword in variations:
                    expanded.add(main_title)
                    expanded.update(variations)
        
        return expanded
    
    def _calculate_bm25_score(
        self,
        resume_keywords: List[str],
        job_keywords: List[str]
    ) -> float:
        """Calculate BM25 score for ranking."""
        if not resume_keywords or not job_keywords:
            return 0.0
        
        # Simple BM25 implementation
        k1, b = 1.2, 0.75
        
        resume_text = ' '.join(resume_keywords)
        job_text = ' '.join(job_keywords)
        
        corpus = [resume_text, job_text]
        
        try:
            vectorizer = TfidfVectorizer()
            tfidf_matrix = vectorizer.fit_transform(corpus)
            
            # Calculate cosine similarity as BM25 approximation
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
            return float(similarity[0][0])
            
        except Exception as e:
            logger.warning("BM25 calculation failed", error=str(e))
            return 0.0


class SemanticMatcher:
    """Semantic similarity matching using embeddings."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        try:
            self.model = SentenceTransformer(model_name)
            logger.info("Semantic model loaded", model=model_name)
        except Exception as e:
            logger.error("Failed to load semantic model", error=str(e))
            self.model = None
    
    async def calculate_semantic_score(
        self,
        resume_text: str,
        job_description: str
    ) -> Dict[str, Any]:
        """Calculate semantic similarity score."""
        if not self.model:
            logger.warning("Semantic model not available, returning default score")
            return {
                'overall_score': 50.0,  # Default neutral score
                'section_scores': {},
                'similarity_matrix': None,
                'top_matches': []
            }
        
        try:
            # Chunk texts for better analysis
            resume_chunks = self._chunk_text(resume_text)
            job_chunks = self._chunk_text(job_description)
            
            # Generate embeddings
            resume_embeddings = self.model.encode(resume_chunks)
            job_embeddings = self.model.encode(job_chunks)
            
            # Calculate similarity matrix
            similarity_matrix = cosine_similarity(resume_embeddings, job_embeddings)
            
            # Find best matches for each job requirement
            best_matches = []
            for i, job_chunk in enumerate(job_chunks):
                similarities = similarity_matrix[:, i]
                best_idx = np.argmax(similarities)
                best_score = similarities[best_idx]
                
                if best_score > 0.3:  # Threshold for meaningful similarity
                    best_matches.append({
                        'job_chunk': job_chunk,
                        'resume_chunk': resume_chunks[best_idx],
                        'similarity': float(best_score)
                    })
            
            # Calculate overall score
            if similarity_matrix.size > 0:
                # Use average of maximum similarities for each job chunk
                max_similarities = np.max(similarity_matrix, axis=0)
                overall_score = np.mean(max_similarities) * 100
            else:
                overall_score = 0.0
            
            # Section-wise analysis
            section_scores = await self._analyze_sections(
                resume_text, job_description
            )
            
            return {
                'overall_score': float(overall_score),
                'section_scores': section_scores,
                'similarity_matrix': similarity_matrix.tolist(),
                'top_matches': sorted(
                    best_matches, 
                    key=lambda x: x['similarity'], 
                    reverse=True
                )[:5]
            }
            
        except Exception as e:
            logger.error("Semantic analysis failed", error=str(e))
            return {
                'overall_score': 0.0,
                'section_scores': {},
                'similarity_matrix': None,
                'top_matches': []
            }
    
    def _chunk_text(self, text: str, max_length: int = 200) -> List[str]:
        """Chunk text into smaller pieces for analysis."""
        sentences = re.split(r'[.!?]+', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            if len(current_chunk) + len(sentence) < max_length:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks or [text[:max_length]]
    
    async def _analyze_sections(
        self,
        resume_text: str,
        job_description: str
    ) -> Dict[str, float]:
        """Analyze semantic similarity by resume sections."""
        if not self.model:
            return {}
        
        try:
            # Define section patterns
            sections = {
                'experience': r'(?:experience|employment|work history)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
                'education': r'(?:education|academic)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
                'skills': r'(?:skills|competencies|technologies)[\s\S]*?(?=\n\n|\n[A-Z]|$)',
                'projects': r'(?:projects|portfolio)[\s\S]*?(?=\n\n|\n[A-Z]|$)'
            }
            
            section_scores = {}
            
            for section_name, pattern in sections.items():
                section_match = re.search(pattern, resume_text, re.IGNORECASE)
                
                if section_match:
                    section_text = section_match.group(0)
                    
                    # Calculate similarity
                    section_embedding = self.model.encode([section_text])
                    job_embedding = self.model.encode([job_description])
                    
                    similarity = cosine_similarity(section_embedding, job_embedding)
                    section_scores[section_name] = float(similarity[0][0]) * 100
                else:
                    section_scores[section_name] = 0.0
            
            return section_scores
            
        except Exception as e:
            logger.error("Section analysis failed", error=str(e))
            return {}


class QuantificationAnalyzer:
    """Analyze quantified achievements and metrics."""
    
    def __init__(self):
        self.metric_patterns = [
            # Percentage improvements
            (r'(\d+(?:\.\d+)?)%\s*(?:increase|improvement|growth|boost|rise)', 'percentage_improvement'),
            (r'(\d+(?:\.\d+)?)%\s*(?:reduction|decrease|cut|save)', 'percentage_reduction'),
            
            # Revenue/financial
            (r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(?:k|thousand)', 'revenue_thousands'),
            (r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(?:m|million)', 'revenue_millions'),
            (r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(?:b|billion)', 'revenue_billions'),
            
            # Team/people metrics
            (r'(?:led|managed|supervised)\s+(\d+)\s*(?:people|team|members|engineers)', 'team_size'),
            (r'(\d+)\s*(?:person|member)\s+team', 'team_size'),
            
            # Time/efficiency
            (r'(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)\s*(?:per|\/)\s*(?:week|day)', 'time_efficiency'),
            (r'(\d+(?:\.\d+)?)x\s*(?:faster|quicker|improvement)', 'speed_improvement'),
            
            # Scale/volume
            (r'(\d+(?:,\d{3})*)\s*(?:users?|customers?|clients?)', 'user_scale'),
            (r'(\d+(?:,\d{3})*)\s*(?:requests?|transactions?|queries?)', 'volume_scale'),
            
            # Experience/time
            (r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:experience|exp)', 'experience_years'),
        ]
    
    def analyze_quantification(self, text: str) -> Dict[str, Any]:
        """Analyze quantified achievements in text."""
        metrics_found = []
        metric_categories = defaultdict(list)
        
        for pattern, category in self.metric_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            
            for match in matches:
                value = match.group(1)
                full_match = match.group(0)
                
                metric_data = {
                    'category': category,
                    'value': value,
                    'full_text': full_match,
                    'position': match.span()
                }
                
                metrics_found.append(metric_data)
                metric_categories[category].append(metric_data)
        
        # Calculate quantification score
        total_sentences = len(re.split(r'[.!?]+', text))
        quantified_sentences = len(set(
            self._get_sentence_containing_position(text, metric['position'][0])
            for metric in metrics_found
        ))
        
        quantification_ratio = quantified_sentences / total_sentences if total_sentences > 0 else 0
        
        # Score based on quantity and quality of metrics
        base_score = min(quantification_ratio * 100, 80)  # Cap at 80 for ratio alone
        
        # Bonus for high-impact metrics
        impact_bonus = 0
        for category, metrics in metric_categories.items():
            if category in ['percentage_improvement', 'revenue_millions', 'team_size']:
                impact_bonus += len(metrics) * 5  # 5 points per high-impact metric
        
        final_score = min(base_score + impact_bonus, 100)
        
        return {
            'quantification_score': final_score,
            'metrics_found': metrics_found,
            'metrics_by_category': dict(metric_categories),
            'quantified_sentences': quantified_sentences,
            'total_sentences': total_sentences,
            'quantification_ratio': quantification_ratio
        }
    
    def _get_sentence_containing_position(self, text: str, position: int) -> str:
        """Get the sentence containing a specific character position."""
        # Find sentence boundaries
        sentences = re.split(r'[.!?]+', text)
        
        current_pos = 0
        for sentence in sentences:
            sentence_end = current_pos + len(sentence)
            
            if current_pos <= position <= sentence_end:
                return sentence.strip()
            
            current_pos = sentence_end + 1  # +1 for the delimiter
        
        return ""


class SeniorityMatcher:
    """Analyze seniority level matching."""
    
    def __init__(self):
        self.seniority_keywords = {
            'entry': ['entry', 'junior', 'jr', 'associate', 'intern', 'graduate', '0-2 years'],
            'mid': ['mid', 'intermediate', 'experienced', '2-5 years', '3-7 years'],
            'senior': ['senior', 'sr', 'lead', 'expert', '5+ years', '7+ years'],
            'principal': ['principal', 'staff', 'architect', 'distinguished', '10+ years'],
            'executive': ['director', 'vp', 'cto', 'cio', 'head', 'chief']
        }
    
    def analyze_seniority_match(
        self,
        resume_text: str,
        job_description: str
    ) -> Dict[str, Any]:
        """Analyze seniority level matching."""
        
        resume_seniority = self._extract_seniority_level(resume_text)
        job_seniority = self._extract_seniority_level(job_description)
        
        # Calculate match score
        match_score = self._calculate_seniority_score(
            resume_seniority, job_seniority
        )
        
        return {
            'match_score': match_score,
            'resume_seniority': resume_seniority,
            'job_seniority': job_seniority,
            'seniority_gap': self._calculate_seniority_gap(
                resume_seniority, job_seniority
            )
        }
    
    def _extract_seniority_level(self, text: str) -> Dict[str, Any]:
        """Extract seniority indicators from text."""
        text_lower = text.lower()
        
        level_scores = {}
        indicators_found = {}
        
        for level, keywords in self.seniority_keywords.items():
            score = 0
            found_indicators = []
            
            for keyword in keywords:
                count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                if count > 0:
                    score += count
                    found_indicators.append(keyword)
            
            level_scores[level] = score
            indicators_found[level] = found_indicators
        
        # Determine primary seniority level
        if level_scores:
            primary_level = max(level_scores, key=level_scores.get)
            confidence = level_scores[primary_level] / sum(level_scores.values()) if sum(level_scores.values()) > 0 else 0
        else:
            primary_level = 'unknown'
            confidence = 0.0
        
        return {
            'primary_level': primary_level,
            'confidence': confidence,
            'level_scores': level_scores,
            'indicators_found': indicators_found
        }
    
    def _calculate_seniority_score(
        self,
        resume_seniority: Dict[str, Any],
        job_seniority: Dict[str, Any]
    ) -> float:
        """Calculate seniority matching score."""
        resume_level = resume_seniority['primary_level']
        job_level = job_seniority['primary_level']
        
        if resume_level == 'unknown' or job_level == 'unknown':
            return 50.0  # Neutral score for unknown levels
        
        # Seniority hierarchy
        hierarchy = ['entry', 'mid', 'senior', 'principal', 'executive']
        
        try:
            resume_rank = hierarchy.index(resume_level)
            job_rank = hierarchy.index(job_level)
            
            # Perfect match
            if resume_rank == job_rank:
                return 100.0
            
            # Calculate penalty based on distance
            distance = abs(resume_rank - job_rank)
            
            # Prefer slightly over-qualified to under-qualified
            if resume_rank > job_rank:
                penalty = distance * 15  # 15% penalty per level above
            else:
                penalty = distance * 25  # 25% penalty per level below
            
            return max(0.0, 100.0 - penalty)
            
        except ValueError:
            return 50.0  # Default for unknown levels
    
    def _calculate_seniority_gap(
        self,
        resume_seniority: Dict[str, Any],
        job_seniority: Dict[str, Any]
    ) -> str:
        """Calculate seniority gap description."""
        resume_level = resume_seniority['primary_level']
        job_level = job_seniority['primary_level']
        
        if resume_level == job_level:
            return "Perfect match"
        elif resume_level == 'unknown' or job_level == 'unknown':
            return "Cannot determine gap"
        
        hierarchy = ['entry', 'mid', 'senior', 'principal', 'executive']
        
        try:
            resume_rank = hierarchy.index(resume_level)
            job_rank = hierarchy.index(job_level)
            
            if resume_rank > job_rank:
                return f"Over-qualified: {resume_level} vs {job_level}"
            else:
                return f"Under-qualified: {resume_level} vs {job_level}"
                
        except ValueError:
            return "Gap analysis unavailable"