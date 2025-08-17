"""Resume optimization engines for different improvement strategies."""

import re
import random
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict

from ...core.logging import get_logger
from ...schemas.resume import JSONResume, WorkExperience

logger = get_logger(__name__)


class KeywordOptimizer:
    """Optimize content for keyword density and ATS compatibility."""
    
    def __init__(self):
        self.keyword_synonyms = {
            'javascript': ['JS', 'ECMAScript', 'Node.js', 'ES6+'],
            'python': ['Python 3', 'Django', 'Flask', 'FastAPI'],
            'react': ['React.js', 'ReactJS', 'React Native'],
            'angular': ['Angular.js', 'AngularJS'],
            'machine learning': ['ML', 'AI', 'artificial intelligence'],
            'data science': ['analytics', 'big data', 'data analysis'],
            'cloud computing': ['AWS', 'Azure', 'GCP', 'cloud services'],
            'devops': ['CI/CD', 'containerization', 'automation'],
        }
        
        self.impact_verbs = [
            'achieved', 'accelerated', 'accomplished', 'advanced', 'amplified',
            'boosted', 'built', 'captured', 'centralized', 'collaborated',
            'delivered', 'demonstrated', 'developed', 'directed', 'drove',
            'enhanced', 'established', 'exceeded', 'executed', 'expanded',
            'generated', 'improved', 'increased', 'launched', 'led',
            'maximized', 'optimized', 'orchestrated', 'pioneered', 'produced',
            'reduced', 'revolutionized', 'scaled', 'spearheaded', 'streamlined',
            'strengthened', 'transformed', 'upgraded'
        ]
    
    def optimize_for_keywords(
        self,
        text: str,
        target_keywords: List[str],
        existing_keywords: List[str] = None
    ) -> Dict[str, Any]:
        """Optimize text for specific keywords while maintaining readability."""
        
        try:
            existing_keywords = existing_keywords or []
            
            # Analyze current keyword density
            current_analysis = self._analyze_keyword_density(text, target_keywords)
            
            # Generate optimization suggestions
            suggestions = []
            
            for keyword in target_keywords:
                if keyword.lower() not in [k.lower() for k in existing_keywords]:
                    optimization = self._suggest_keyword_integration(text, keyword)
                    if optimization:
                        suggestions.append(optimization)
            
            # Enhance with synonyms
            synonym_suggestions = self._suggest_synonym_variations(text, target_keywords)
            suggestions.extend(synonym_suggestions)
            
            # Improve action verbs
            verb_suggestions = self._suggest_stronger_verbs(text)
            suggestions.extend(verb_suggestions)
            
            return {
                'current_analysis': current_analysis,
                'optimization_suggestions': suggestions,
                'keyword_gaps': self._identify_keyword_gaps(target_keywords, existing_keywords),
                'density_recommendations': self._calculate_optimal_density(text, target_keywords)
            }
            
        except Exception as e:
            logger.error("Keyword optimization failed", error=str(e))
            return {'error': str(e)}
    
    def _analyze_keyword_density(self, text: str, keywords: List[str]) -> Dict[str, Any]:
        """Analyze current keyword density in text."""
        text_lower = text.lower()
        word_count = len(text.split())
        
        density_analysis = {}
        
        for keyword in keywords:
            count = len(re.findall(r'\b' + re.escape(keyword.lower()) + r'\b', text_lower))
            density = (count / word_count * 100) if word_count > 0 else 0
            
            density_analysis[keyword] = {
                'count': count,
                'density': density,
                'status': self._classify_density(density)
            }
        
        return density_analysis
    
    def _classify_density(self, density: float) -> str:
        """Classify keyword density level."""
        if density == 0:
            return 'missing'
        elif density < 0.5:
            return 'low'
        elif density < 2.0:
            return 'optimal'
        elif density < 4.0:
            return 'high'
        else:
            return 'excessive'
    
    def _suggest_keyword_integration(self, text: str, keyword: str) -> Optional[Dict[str, Any]]:
        """Suggest how to integrate a missing keyword."""
        
        # Find suitable integration points
        sentences = re.split(r'[.!?]+', text)
        integration_opportunities = []
        
        for i, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Look for technical contexts where keyword could fit
            technical_indicators = ['developed', 'built', 'implemented', 'used', 'worked with', 'expertise in']
            
            if any(indicator in sentence.lower() for indicator in technical_indicators):
                integration_opportunities.append({
                    'sentence_index': i,
                    'sentence': sentence,
                    'integration_type': 'technical_context',
                    'confidence': 0.8
                })
        
        if integration_opportunities:
            best_opportunity = max(integration_opportunities, key=lambda x: x['confidence'])
            
            return {
                'keyword': keyword,
                'integration_point': best_opportunity,
                'suggestion': f"Consider adding '{keyword}' to: {best_opportunity['sentence'][:100]}...",
                'type': 'keyword_integration'
            }
        
        return None
    
    def _suggest_synonym_variations(self, text: str, keywords: List[str]) -> List[Dict[str, Any]]:
        """Suggest synonym variations for keyword diversity."""
        suggestions = []
        
        for keyword in keywords:
            if keyword.lower() in self.keyword_synonyms:
                synonyms = self.keyword_synonyms[keyword.lower()]
                
                # Check which synonyms are already present
                text_lower = text.lower()
                missing_synonyms = [syn for syn in synonyms if syn.lower() not in text_lower]
                
                if missing_synonyms:
                    suggestions.append({
                        'keyword': keyword,
                        'available_synonyms': missing_synonyms,
                        'suggestion': f"Consider using variations like: {', '.join(missing_synonyms[:3])}",
                        'type': 'synonym_variation'
                    })
        
        return suggestions
    
    def _suggest_stronger_verbs(self, text: str) -> List[Dict[str, Any]]:
        """Suggest stronger action verbs for impact."""
        suggestions = []
        
        # Common weak verbs to replace
        weak_verbs = {
            'worked': ['collaborated', 'contributed', 'executed', 'delivered'],
            'helped': ['assisted', 'supported', 'facilitated', 'enabled'],
            'made': ['created', 'developed', 'built', 'established'],
            'did': ['executed', 'performed', 'accomplished', 'completed'],
            'used': ['leveraged', 'utilized', 'applied', 'implemented']
        }
        
        text_lower = text.lower()
        
        for weak_verb, strong_alternatives in weak_verbs.items():
            if weak_verb in text_lower:
                # Find specific instances
                pattern = r'\b' + re.escape(weak_verb) + r'\b'
                matches = list(re.finditer(pattern, text_lower))
                
                if matches:
                    suggestions.append({
                        'weak_verb': weak_verb,
                        'alternatives': strong_alternatives,
                        'occurrences': len(matches),
                        'suggestion': f"Replace '{weak_verb}' with stronger verbs like: {', '.join(strong_alternatives[:3])}",
                        'type': 'verb_enhancement'
                    })
        
        return suggestions
    
    def _identify_keyword_gaps(self, target_keywords: List[str], existing_keywords: List[str]) -> List[str]:
        """Identify missing keywords that should be added."""
        existing_lower = [k.lower() for k in existing_keywords]
        missing = [k for k in target_keywords if k.lower() not in existing_lower]
        
        # Prioritize by importance (this could be made more sophisticated)
        high_priority_keywords = [
            'python', 'javascript', 'react', 'aws', 'docker', 'kubernetes',
            'machine learning', 'data science', 'agile', 'scrum'
        ]
        
        # Sort missing keywords by priority
        prioritized_missing = []
        for keyword in missing:
            if keyword.lower() in high_priority_keywords:
                prioritized_missing.insert(0, keyword)  # High priority first
            else:
                prioritized_missing.append(keyword)
        
        return prioritized_missing
    
    def _calculate_optimal_density(self, text: str, keywords: List[str]) -> Dict[str, float]:
        """Calculate optimal keyword density targets."""
        word_count = len(text.split())
        
        # Base optimal density on text length
        if word_count < 100:
            base_density = 1.5
        elif word_count < 300:
            base_density = 1.0
        else:
            base_density = 0.8
        
        return {keyword: base_density for keyword in keywords}


class ImpactEnhancer:
    """Enhance bullet points for maximum impact and quantification."""
    
    def __init__(self):
        self.quantification_patterns = [
            # Percentage improvements
            (r'improved', ['improved by {0}%', 'increased by {0}%', 'enhanced by {0}%']),
            (r'reduced', ['reduced by {0}%', 'decreased by {0}%', 'cut by {0}%']),
            (r'increased', ['increased by {0}%', 'boosted by {0}%', 'grew by {0}%']),
            
            # Scale indicators
            (r'team', ['team of {0} members', '{0}-person team', 'team spanning {0} people']),
            (r'project', ['{0} projects', 'portfolio of {0} projects', '{0} concurrent projects']),
            (r'users', ['{0} users', '{0}+ active users', 'user base of {0}']),
            
            # Time indicators
            (r'delivered', ['delivered in {0} weeks', 'completed within {0} months', 'shipped in {0} days']),
            (r'developed', ['developed over {0} months', 'built in {0} weeks']),
        ]
        
        self.impact_frameworks = {
            'situation_action_result': {
                'template': 'In {situation}, {action} resulting in {result}',
                'example': 'In a legacy system migration, architected new microservices resulting in 40% performance improvement'
            },
            'challenge_action_result': {
                'template': 'Faced with {challenge}, {action} achieving {result}',
                'example': 'Faced with scaling issues, implemented caching layer achieving 3x throughput increase'
            },
            'action_result_benefit': {
                'template': '{action} {result}, {benefit}',
                'example': 'Optimized database queries reducing response time by 60%, improving user experience'
            }
        }
    
    def enhance_bullet_points(
        self,
        bullet_points: List[str],
        context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Enhance bullet points for maximum impact."""
        
        try:
            enhanced_bullets = []
            
            for i, bullet in enumerate(bullet_points):
                if not bullet.strip():
                    continue
                
                enhancements = self._analyze_bullet_point(bullet)
                enhanced_versions = self._generate_enhanced_versions(bullet, enhancements)
                
                enhanced_bullets.append({
                    'original': bullet,
                    'analysis': enhancements,
                    'enhanced_versions': enhanced_versions,
                    'recommended_version': self._select_best_version(enhanced_versions)
                })
            
            return enhanced_bullets
            
        except Exception as e:
            logger.error("Bullet point enhancement failed", error=str(e))
            return []
    
    def _analyze_bullet_point(self, bullet: str) -> Dict[str, Any]:
        """Analyze a bullet point for enhancement opportunities."""
        analysis = {
            'has_quantification': self._has_quantification(bullet),
            'has_action_verb': self._has_strong_action_verb(bullet),
            'has_result': self._has_result_indicator(bullet),
            'length_score': self._calculate_length_score(bullet),
            'improvement_opportunities': []
        }
        
        # Identify specific improvement opportunities
        if not analysis['has_quantification']:
            analysis['improvement_opportunities'].append('add_quantification')
        
        if not analysis['has_action_verb']:
            analysis['improvement_opportunities'].append('strengthen_action_verb')
        
        if not analysis['has_result']:
            analysis['improvement_opportunities'].append('add_result_metric')
        
        if analysis['length_score'] < 0.5:
            analysis['improvement_opportunities'].append('add_detail')
        elif analysis['length_score'] > 0.9:
            analysis['improvement_opportunities'].append('reduce_length')
        
        return analysis
    
    def _has_quantification(self, text: str) -> bool:
        """Check if text contains quantifiable metrics."""
        quantification_patterns = [
            r'\d+%',  # Percentages
            r'\$\d+',  # Dollar amounts
            r'\d+[kKmM]',  # Large numbers
            r'\d+x',  # Multipliers
            r'\d+\+',  # Plus indicators
            r'\d+ (users?|customers?|projects?|teams?|members?)',  # Count metrics
        ]
        
        return any(re.search(pattern, text) for pattern in quantification_patterns)
    
    def _has_strong_action_verb(self, text: str) -> bool:
        """Check if text starts with a strong action verb."""
        strong_verbs = [
            'achieved', 'accelerated', 'built', 'created', 'delivered', 'developed',
            'drove', 'enhanced', 'established', 'executed', 'improved', 'increased',
            'launched', 'led', 'optimized', 'reduced', 'scaled', 'spearheaded'
        ]
        
        first_word = text.strip().split()[0].lower() if text.strip() else ''
        return first_word in strong_verbs
    
    def _has_result_indicator(self, text: str) -> bool:
        """Check if text indicates results or outcomes."""
        result_indicators = [
            'resulting in', 'leading to', 'achieving', 'improving', 'reducing',
            'increasing', 'enabling', 'enhancing', 'delivering'
        ]
        
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in result_indicators)
    
    def _calculate_length_score(self, text: str) -> float:
        """Calculate length appropriateness score (0-1)."""
        word_count = len(text.split())
        
        # Optimal range: 10-20 words
        if 10 <= word_count <= 20:
            return 1.0
        elif 8 <= word_count <= 25:
            return 0.8
        elif 5 <= word_count <= 30:
            return 0.6
        else:
            return 0.3
    
    def _generate_enhanced_versions(
        self,
        original: str,
        analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate enhanced versions of a bullet point."""
        
        enhanced_versions = []
        opportunities = analysis['improvement_opportunities']
        
        # Version 1: Add quantification if missing
        if 'add_quantification' in opportunities:
            quantified_version = self._add_quantification(original)
            enhanced_versions.append({
                'text': quantified_version,
                'enhancement_type': 'quantification',
                'impact_score': 8.5,
                'changes': ['Added quantifiable metrics']
            })
        
        # Version 2: Strengthen action verb if needed
        if 'strengthen_action_verb' in opportunities:
            action_enhanced = self._strengthen_action_verb(original)
            enhanced_versions.append({
                'text': action_enhanced,
                'enhancement_type': 'action_verb',
                'impact_score': 7.0,
                'changes': ['Strengthened action verb']
            })
        
        # Version 3: Add result metrics if missing
        if 'add_result_metric' in opportunities:
            result_enhanced = self._add_result_metric(original)
            enhanced_versions.append({
                'text': result_enhanced,
                'enhancement_type': 'result_metric',
                'impact_score': 8.0,
                'changes': ['Added result/outcome metric']
            })
        
        # Version 4: Comprehensive enhancement
        comprehensive_version = self._comprehensive_enhancement(original, opportunities)
        if comprehensive_version != original:
            enhanced_versions.append({
                'text': comprehensive_version,
                'enhancement_type': 'comprehensive',
                'impact_score': 9.0,
                'changes': ['Multiple enhancements applied']
            })
        
        return enhanced_versions
    
    def _add_quantification(self, text: str) -> str:
        """Add quantification to text where appropriate."""
        
        # Simple quantification suggestions based on common patterns
        quantification_suggestions = {
            'improved': 'improved by 25%',
            'reduced': 'reduced by 30%',
            'increased': 'increased by 40%',
            'team': 'team of 5',
            'projects': '3 projects',
            'users': '1000+ users',
            'performance': 'performance by 50%',
            'efficiency': 'efficiency by 35%'
        }
        
        enhanced_text = text
        
        for pattern, replacement in quantification_suggestions.items():
            if pattern in text.lower() and not self._has_quantification(text):
                enhanced_text = re.sub(
                    r'\b' + re.escape(pattern) + r'\b',
                    replacement,
                    enhanced_text,
                    count=1,
                    flags=re.IGNORECASE
                )
                break
        
        return enhanced_text
    
    def _strengthen_action_verb(self, text: str) -> str:
        """Replace weak verbs with stronger alternatives."""
        
        verb_replacements = {
            'worked on': 'developed',
            'helped with': 'contributed to',
            'was responsible for': 'managed',
            'participated in': 'collaborated on',
            'assisted with': 'supported',
            'involved in': 'engaged in'
        }
        
        enhanced_text = text
        
        for weak_phrase, strong_verb in verb_replacements.items():
            if weak_phrase in text.lower():
                enhanced_text = re.sub(
                    re.escape(weak_phrase),
                    strong_verb,
                    enhanced_text,
                    count=1,
                    flags=re.IGNORECASE
                )
                break
        
        return enhanced_text
    
    def _add_result_metric(self, text: str) -> str:
        """Add result or outcome metrics to text."""
        
        # If text doesn't have a result indicator, add one
        if not self._has_result_indicator(text):
            result_additions = [
                ', resulting in improved efficiency',
                ', leading to enhanced user experience',
                ', achieving better system performance',
                ', enabling faster development cycles'
            ]
            
            # Choose a contextually appropriate addition
            if 'develop' in text.lower() or 'build' in text.lower():
                addition = ', reducing development time by 30%'
            elif 'optimize' in text.lower() or 'improve' in text.lower():
                addition = ', resulting in 25% performance improvement'
            else:
                addition = random.choice(result_additions)
            
            return text.rstrip('.') + addition
        
        return text
    
    def _comprehensive_enhancement(self, text: str, opportunities: List[str]) -> str:
        """Apply comprehensive enhancements to text."""
        
        enhanced = text
        
        # Apply enhancements in order of impact
        if 'strengthen_action_verb' in opportunities:
            enhanced = self._strengthen_action_verb(enhanced)
        
        if 'add_quantification' in opportunities:
            enhanced = self._add_quantification(enhanced)
        
        if 'add_result_metric' in opportunities:
            enhanced = self._add_result_metric(enhanced)
        
        return enhanced
    
    def _select_best_version(self, versions: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Select the best enhanced version based on impact score."""
        
        if not versions:
            return None
        
        return max(versions, key=lambda v: v['impact_score'])


class ClarityImprover:
    """Improve text clarity, readability, and professional presentation."""
    
    def __init__(self):
        self.clarity_rules = {
            'sentence_length': {'max_words': 25, 'optimal_range': (10, 20)},
            'jargon_density': {'max_percentage': 20},
            'passive_voice': {'max_percentage': 10},
            'word_complexity': {'max_syllables': 3}
        }
        
        self.professional_replacements = {
            'a lot of': 'numerous',
            'lots of': 'multiple',
            'really good': 'excellent',
            'very important': 'critical',
            'pretty much': 'essentially',
            'kind of': 'somewhat',
            'sort of': 'somewhat',
            'stuff': 'components',
            'things': 'elements'
        }
    
    def improve_clarity(self, text: str) -> Dict[str, Any]:
        """Improve text clarity and readability."""
        
        try:
            # Analyze current clarity issues
            clarity_analysis = self._analyze_clarity_issues(text)
            
            # Generate improvement suggestions
            improvements = self._generate_clarity_improvements(text, clarity_analysis)
            
            # Create improved versions
            improved_versions = self._create_improved_versions(text, improvements)
            
            return {
                'clarity_analysis': clarity_analysis,
                'improvements': improvements,
                'improved_versions': improved_versions,
                'readability_score': self._calculate_readability_score(text)
            }
            
        except Exception as e:
            logger.error("Clarity improvement failed", error=str(e))
            return {'error': str(e)}
    
    def _analyze_clarity_issues(self, text: str) -> Dict[str, Any]:
        """Analyze text for clarity and readability issues."""
        
        issues = {
            'long_sentences': self._identify_long_sentences(text),
            'passive_voice': self._identify_passive_voice(text),
            'informal_language': self._identify_informal_language(text),
            'redundancy': self._identify_redundancy(text),
            'unclear_references': self._identify_unclear_references(text)
        }
        
        return issues
    
    def _identify_long_sentences(self, text: str) -> List[Dict[str, Any]]:
        """Identify sentences that are too long."""
        long_sentences = []
        
        sentences = re.split(r'[.!?]+', text)
        
        for i, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if not sentence:
                continue
            
            word_count = len(sentence.split())
            
            if word_count > self.clarity_rules['sentence_length']['max_words']:
                long_sentences.append({
                    'sentence': sentence,
                    'word_count': word_count,
                    'suggestion': 'Consider breaking into shorter sentences'
                })
        
        return long_sentences
    
    def _identify_passive_voice(self, text: str) -> List[str]:
        """Identify passive voice constructions."""
        passive_patterns = [
            r'\bwas\s+\w+ed\b',
            r'\bwere\s+\w+ed\b',
            r'\bbeen\s+\w+ed\b',
            r'\bwas\s+\w+en\b',
            r'\bwere\s+\w+en\b'
        ]
        
        passive_instances = []
        
        for pattern in passive_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                passive_instances.append(match.group())
        
        return passive_instances
    
    def _identify_informal_language(self, text: str) -> List[Dict[str, str]]:
        """Identify informal language that should be professionalized."""
        informal_instances = []
        
        text_lower = text.lower()
        
        for informal, professional in self.professional_replacements.items():
            if informal in text_lower:
                informal_instances.append({
                    'informal': informal,
                    'professional': professional,
                    'context': self._extract_context(text, informal)
                })
        
        return informal_instances
    
    def _identify_redundancy(self, text: str) -> List[str]:
        """Identify redundant phrases and words."""
        redundant_phrases = [
            'in order to',  # can be just 'to'
            'due to the fact that',  # can be 'because'
            'despite the fact that',  # can be 'although'
            'in the event that',  # can be 'if'
            'at this point in time',  # can be 'now'
            'for the reason that',  # can be 'because'
        ]
        
        found_redundancy = []
        text_lower = text.lower()
        
        for phrase in redundant_phrases:
            if phrase in text_lower:
                found_redundancy.append(phrase)
        
        return found_redundancy
    
    def _identify_unclear_references(self, text: str) -> List[str]:
        """Identify unclear pronoun references."""
        unclear_patterns = [
            r'\bthis\s+(?![\w\-]+\s)',  # 'this' without clear noun
            r'\bthat\s+(?![\w\-]+\s)',  # 'that' without clear noun
            r'\bit\s+',  # Potentially unclear 'it'
        ]
        
        unclear_instances = []
        
        for pattern in unclear_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                unclear_instances.append(match.group().strip())
        
        return unclear_instances
    
    def _generate_clarity_improvements(
        self,
        text: str,
        analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate specific clarity improvement suggestions."""
        
        improvements = []
        
        # Address long sentences
        if analysis['long_sentences']:
            improvements.append({
                'type': 'sentence_length',
                'issue': f"{len(analysis['long_sentences'])} sentences are too long",
                'suggestion': 'Break long sentences into shorter, clearer statements',
                'priority': 'high'
            })
        
        # Address passive voice
        if analysis['passive_voice']:
            improvements.append({
                'type': 'passive_voice',
                'issue': f"{len(analysis['passive_voice'])} passive voice instances",
                'suggestion': 'Convert to active voice for stronger impact',
                'priority': 'medium'
            })
        
        # Address informal language
        if analysis['informal_language']:
            improvements.append({
                'type': 'informal_language',
                'issue': f"{len(analysis['informal_language'])} informal expressions",
                'suggestion': 'Replace with professional language',
                'priority': 'medium'
            })
        
        # Address redundancy
        if analysis['redundancy']:
            improvements.append({
                'type': 'redundancy',
                'issue': f"{len(analysis['redundancy'])} redundant phrases",
                'suggestion': 'Remove redundant words for conciseness',
                'priority': 'low'
            })
        
        return improvements
    
    def _create_improved_versions(
        self,
        text: str,
        improvements: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Create improved versions addressing clarity issues."""
        
        improved_versions = []
        
        # Version 1: Fix informal language
        informal_fixed = self._fix_informal_language(text)
        if informal_fixed != text:
            improved_versions.append({
                'text': informal_fixed,
                'improvement_type': 'professional_language',
                'description': 'Replaced informal language with professional terms'
            })
        
        # Version 2: Reduce redundancy
        redundancy_fixed = self._reduce_redundancy(text)
        if redundancy_fixed != text:
            improved_versions.append({
                'text': redundancy_fixed,
                'improvement_type': 'conciseness',
                'description': 'Removed redundant phrases for better flow'
            })
        
        # Version 3: Comprehensive clarity improvement
        comprehensive_improvement = self._apply_comprehensive_clarity(text)
        if comprehensive_improvement != text:
            improved_versions.append({
                'text': comprehensive_improvement,
                'improvement_type': 'comprehensive',
                'description': 'Applied multiple clarity improvements'
            })
        
        return improved_versions
    
    def _fix_informal_language(self, text: str) -> str:
        """Replace informal language with professional alternatives."""
        improved_text = text
        
        for informal, professional in self.professional_replacements.items():
            improved_text = re.sub(
                re.escape(informal),
                professional,
                improved_text,
                flags=re.IGNORECASE
            )
        
        return improved_text
    
    def _reduce_redundancy(self, text: str) -> str:
        """Remove redundant phrases."""
        redundancy_fixes = {
            'in order to': 'to',
            'due to the fact that': 'because',
            'despite the fact that': 'although',
            'in the event that': 'if',
            'at this point in time': 'now',
            'for the reason that': 'because'
        }
        
        improved_text = text
        
        for redundant, concise in redundancy_fixes.items():
            improved_text = re.sub(
                re.escape(redundant),
                concise,
                improved_text,
                flags=re.IGNORECASE
            )
        
        return improved_text
    
    def _apply_comprehensive_clarity(self, text: str) -> str:
        """Apply comprehensive clarity improvements."""
        improved = text
        
        # Fix informal language
        improved = self._fix_informal_language(improved)
        
        # Reduce redundancy
        improved = self._reduce_redundancy(improved)
        
        # Additional improvements can be added here
        
        return improved
    
    def _extract_context(self, text: str, phrase: str) -> str:
        """Extract context around a phrase for better understanding."""
        phrase_index = text.lower().find(phrase.lower())
        
        if phrase_index == -1:
            return ""
        
        # Extract 50 characters before and after
        start = max(0, phrase_index - 50)
        end = min(len(text), phrase_index + len(phrase) + 50)
        
        return text[start:end]
    
    def _calculate_readability_score(self, text: str) -> float:
        """Calculate a simple readability score (0-100)."""
        
        if not text.strip():
            return 0.0
        
        # Simple metrics for readability
        words = text.split()
        sentences = len(re.split(r'[.!?]+', text))
        
        if sentences == 0:
            return 0.0
        
        avg_words_per_sentence = len(words) / sentences
        
        # Score based on average sentence length (optimal: 15-20 words)
        if 15 <= avg_words_per_sentence <= 20:
            length_score = 100
        elif 10 <= avg_words_per_sentence <= 25:
            length_score = 80
        else:
            length_score = max(0, 100 - abs(avg_words_per_sentence - 17.5) * 5)
        
        # Additional factors can be added for more sophisticated scoring
        
        return min(100, max(0, length_score))