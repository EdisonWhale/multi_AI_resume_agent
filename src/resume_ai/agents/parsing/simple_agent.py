"""
Simple Parsing Agent for v1.2 architecture.

Handles document parsing for resumes and job descriptions.
"""

import time
from typing import Any, Dict, List, Optional

from ..base_agent import BaseAgent
from ...core.logging import get_logger
from ...core.exceptions import AgentExecutionError

logger = get_logger(__name__)


class ParsingAgent(BaseAgent):
    """Simple document parsing agent."""
    
    def __init__(self, document_type: str = "general"):
        self.document_type = document_type
        super().__init__(
            agent_name=f"Parser_{document_type}",
            agent_type="parsing",
            description=f"Parses and extracts structured data from {document_type} documents"
        )
    
    async def execute(
        self,
        document_content: Optional[str] = None,
        file_content: Optional[bytes] = None,
        filename: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute document parsing.
        
        Args:
            document_content: Text content to parse
            file_content: Binary file content
            filename: Original filename for format detection
        
        Returns:
            Dict containing parsed and structured data
        """
        start_time = time.time()
        
        try:
            if not document_content and not file_content:
                raise AgentExecutionError("Either document_content or file_content must be provided")
            
            # Parse based on document type
            if self.document_type == "job_description":
                result = await self._parse_job_description(document_content or "")
            elif self.document_type == "resume":
                result = await self._parse_resume(document_content, file_content, filename)
            else:
                result = await self._parse_general_document(document_content or "")
            
            self._track_execution(start_time, success=True)
            logger.info(f"Document parsing completed for {self.document_type}")
            
            return result
            
        except Exception as e:
            self._track_execution(start_time, success=False)
            self.last_error = str(e)
            logger.error(f"Document parsing failed: {str(e)}")
            raise AgentExecutionError(f"Document parsing failed: {str(e)}")
    
    async def _parse_job_description(self, content: str) -> Dict[str, Any]:
        """Parse job description into structured format."""
        
        # Extract key sections using simple text patterns
        job_info = {
            "title": self._extract_job_title(content),
            "company": self._extract_company_name(content),
            "requirements": self._extract_requirements(content),
            "responsibilities": self._extract_responsibilities(content),
            "skills": self._extract_required_skills(content),
            "experience_level": self._extract_experience_level(content),
            "employment_type": self._extract_employment_type(content),
            "location": self._extract_location(content),
            "raw_content": content
        }
        
        return {
            "structured_jd": job_info,
            "extracted_keywords": self._extract_jd_keywords(content),
            "parsing_confidence": self._calculate_parsing_confidence(job_info),
            "document_type": "job_description"
        }
    
    async def _parse_resume(
        self, 
        content: Optional[str], 
        file_content: Optional[bytes], 
        filename: Optional[str]
    ) -> Dict[str, Any]:
        """Parse resume into structured JSON Resume format."""
        
        # If we have file content, extract text first
        if file_content and filename:
            content = await self._extract_text_from_file(file_content, filename)
        
        if not content:
            raise AgentExecutionError("No content available for resume parsing")
        
        # Parse into JSON Resume format (simplified)
        resume_data = {
            "basics": self._extract_basic_info(content),
            "work": self._extract_work_experience(content),
            "education": self._extract_education(content),
            "skills": self._extract_skills(content),
            "projects": self._extract_projects(content),
            "volunteer": self._extract_volunteer(content)
        }
        
        return {
            "resume_data": resume_data,
            "parsing_confidence": self._calculate_resume_parsing_confidence(resume_data),
            "document_type": "resume",
            "original_content": content
        }
    
    async def _parse_general_document(self, content: str) -> Dict[str, Any]:
        """Parse general document."""
        return {
            "content": content,
            "word_count": len(content.split()),
            "document_type": "general",
            "key_phrases": self._extract_key_phrases(content)
        }
    
    async def _extract_text_from_file(self, file_content: bytes, filename: str) -> str:
        """Extract text from various file formats."""
        try:
            file_ext = filename.lower().split('.')[-1] if '.' in filename else ''
            
            if file_ext == 'txt':
                return file_content.decode('utf-8', errors='ignore')
            elif file_ext == 'pdf':
                return await self._extract_pdf_text(file_content)
            elif file_ext in ['doc', 'docx']:
                return await self._extract_docx_text(file_content)
            else:
                # Try to decode as text
                return file_content.decode('utf-8', errors='ignore')
                
        except Exception as e:
            logger.warning(f"Text extraction failed for {filename}: {str(e)}")
            return f"Error extracting text from {filename}: {str(e)}"
    
    async def _extract_pdf_text(self, file_content: bytes) -> str:
        """Extract text from PDF (simplified - would use proper PDF library in production)."""
        # Placeholder - in real implementation would use PyMuPDF or similar
        return "PDF text extraction not implemented - placeholder content"
    
    async def _extract_docx_text(self, file_content: bytes) -> str:
        """Extract text from DOCX (simplified - would use python-docx in production)."""
        # Placeholder - in real implementation would use python-docx
        return "DOCX text extraction not implemented - placeholder content"
    
    def _extract_job_title(self, content: str) -> str:
        """Extract job title from content."""
        import re
        
        # Look for common patterns
        title_patterns = [
            r'(?:job title|position|role):\s*([^\n]+)',
            r'(?:hiring for|looking for):\s*([^\n]+)',
            r'^([A-Z][^,\n]*(?:engineer|developer|manager|analyst|specialist)[^,\n]*)',
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, content, re.IGNORECASE | re.MULTILINE)
            if match:
                return match.group(1).strip()
        
        return "未指定"
    
    def _extract_company_name(self, content: str) -> str:
        """Extract company name from content."""
        import re
        
        company_patterns = [
            r'(?:company|employer|organization):\s*([^\n]+)',
            r'(?:at|with|for)\s+([A-Z][a-zA-Z0-9\s&.,-]+)(?:\s+is|\s+seeks|\s+looking)',
        ]
        
        for pattern in company_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return "未指定"
    
    def _extract_requirements(self, content: str) -> List[str]:
        """Extract job requirements."""
        import re
        
        # Find requirements section
        req_section = re.search(
            r'(?:requirements?|qualifications?)[:\s]*([^§]*?)(?=\n\n|\n[A-Z]|$)',
            content,
            re.IGNORECASE | re.DOTALL
        )
        
        if not req_section:
            return []
        
        req_text = req_section.group(1)
        
        # Split into bullet points
        requirements = []
        lines = req_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 10:
                # Remove bullet points
                clean_line = re.sub(r'^[\d\w]*[\.\)\-\•\*]\s*', '', line)
                if clean_line:
                    requirements.append(clean_line)
        
        return requirements[:10]  # Limit to 10 requirements
    
    def _extract_responsibilities(self, content: str) -> List[str]:
        """Extract job responsibilities."""
        import re
        
        resp_patterns = [
            r'(?:responsibilities?|duties?|you will)[:\s]*([^§]*?)(?=\n\n|\n[A-Z]|$)',
            r'(?:role includes?|position involves?)[:\s]*([^§]*?)(?=\n\n|\n[A-Z]|$)'
        ]
        
        responsibilities = []
        
        for pattern in resp_patterns:
            match = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
            if match:
                resp_text = match.group(1)
                lines = resp_text.split('\n')
                
                for line in lines:
                    line = line.strip()
                    if line and len(line) > 15:
                        clean_line = re.sub(r'^[\d\w]*[\.\)\-\•\*]\s*', '', line)
                        if clean_line:
                            responsibilities.append(clean_line)
        
        return responsibilities[:8]  # Limit to 8 responsibilities
    
    def _extract_required_skills(self, content: str) -> List[str]:
        """Extract required skills."""
        # Common technical skills
        common_skills = [
            "python", "javascript", "java", "react", "nodejs", "sql", "aws", "docker",
            "kubernetes", "git", "agile", "scrum", "rest", "api", "html", "css",
            "mongodb", "postgresql", "redis", "microservices", "ci/cd", "devops"
        ]
        
        content_lower = content.lower()
        found_skills = []
        
        for skill in common_skills:
            if skill in content_lower:
                found_skills.append(skill)
        
        return found_skills
    
    def _extract_experience_level(self, content: str) -> str:
        """Extract required experience level."""
        content_lower = content.lower()
        
        if any(term in content_lower for term in ["entry level", "junior", "0-1 years", "new grad"]):
            return "junior"
        elif any(term in content_lower for term in ["mid level", "mid-level", "3-5 years"]):
            return "mid"
        elif any(term in content_lower for term in ["senior", "lead", "5+ years", "7+ years"]):
            return "senior"
        else:
            return "不明确"
    
    def _extract_employment_type(self, content: str) -> str:
        """Extract employment type."""
        content_lower = content.lower()
        
        if "full time" in content_lower or "full-time" in content_lower:
            return "full-time"
        elif "part time" in content_lower or "part-time" in content_lower:
            return "part-time"
        elif "contract" in content_lower:
            return "contract"
        elif "freelance" in content_lower:
            return "freelance"
        else:
            return "不明确"
    
    def _extract_location(self, content: str) -> str:
        """Extract job location."""
        import re
        
        location_patterns = [
            r'(?:location|based in|office in):\s*([^\n,]+)',
            r'(?:remote|hybrid|on-site)',
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return match.group(1).strip() if match.groups() else match.group(0)
        
        return "未指定"
    
    def _extract_jd_keywords(self, content: str) -> List[str]:
        """Extract important keywords from job description."""
        # This is a simplified version - in production would use NLP
        import re
        
        # Remove common stop words and extract meaningful terms
        words = re.findall(r'\b[a-zA-Z]{4,}\b', content.lower())
        
        # Filter common words
        stop_words = {
            "experience", "required", "preferred", "knowledge", "skills", "ability",
            "strong", "excellent", "good", "work", "years", "team", "company"
        }
        
        filtered_words = [word for word in words if word not in stop_words]
        
        # Get most frequent words
        from collections import Counter
        word_freq = Counter(filtered_words)
        
        return [word for word, _ in word_freq.most_common(20)]
    
    def _extract_basic_info(self, content: str) -> Dict[str, Any]:
        """Extract basic contact information."""
        import re
        
        # Extract email
        email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', content)
        email = email_match.group(0) if email_match else ""
        
        # Extract phone
        phone_match = re.search(r'[\+]?[1-9]?[0-9]{7,15}', content)
        phone = phone_match.group(0) if phone_match else ""
        
        # Extract name (first line or before contact info)
        lines = content.split('\n')
        name = ""
        for line in lines[:3]:  # Check first 3 lines
            line = line.strip()
            if line and len(line) < 50 and ' ' in line:
                # Likely a name
                name = line
                break
        
        return {
            "name": name,
            "email": email,
            "phone": phone,
            "summary": self._extract_summary(content)
        }
    
    def _extract_summary(self, content: str) -> str:
        """Extract professional summary."""
        import re
        
        summary_patterns = [
            r'(?:summary|profile|objective)[:\s]*([^§]*?)(?=\n\n|\nexperience|\neducation|$)',
            r'(?:about me|professional summary)[:\s]*([^§]*?)(?=\n\n|\nexperience|\neducation|$)'
        ]
        
        for pattern in summary_patterns:
            match = re.search(pattern, content, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
        
        return ""
    
    def _extract_work_experience(self, content: str) -> List[Dict[str, Any]]:
        """Extract work experience."""
        # This is a very simplified extraction
        # In production would use more sophisticated parsing
        
        work_experience = []
        
        # Look for experience section
        import re
        exp_match = re.search(
            r'(?:experience|employment|work history)[:\s]*([^§]*?)(?=\n\n|\neducation|\nskills|$)',
            content,
            re.IGNORECASE | re.DOTALL
        )
        
        if exp_match:
            exp_text = exp_match.group(1)
            # Simple parsing - each paragraph is a job
            jobs = re.split(r'\n\s*\n', exp_text)
            
            for job in jobs[:5]:  # Limit to 5 jobs
                if len(job.strip()) > 50:
                    lines = job.strip().split('\n')
                    work_experience.append({
                        "position": lines[0].strip() if lines else "未指定职位",
                        "company": lines[1].strip() if len(lines) > 1 else "未指定公司",
                        "summary": job.strip(),
                        "highlights": []
                    })
        
        return work_experience
    
    def _extract_education(self, content: str) -> List[Dict[str, Any]]:
        """Extract education information."""
        import re
        
        education = []
        
        edu_match = re.search(
            r'(?:education|academic)[:\s]*([^§]*?)(?=\n\n|\nexperience|\nskills|$)',
            content,
            re.IGNORECASE | re.DOTALL
        )
        
        if edu_match:
            edu_text = edu_match.group(1)
            lines = [line.strip() for line in edu_text.split('\n') if line.strip()]
            
            if lines:
                education.append({
                    "institution": lines[0] if lines else "",
                    "area": lines[1] if len(lines) > 1 else "",
                    "studyType": "学位",
                    "startDate": "",
                    "endDate": ""
                })
        
        return education
    
    def _extract_skills(self, content: str) -> List[Dict[str, Any]]:
        """Extract skills."""
        import re
        
        skills = []
        
        skills_match = re.search(
            r'(?:skills|technologies|technical skills)[:\s]*([^§]*?)(?=\n\n|\nexperience|\neducation|$)',
            content,
            re.IGNORECASE | re.DOTALL
        )
        
        if skills_match:
            skills_text = skills_match.group(1)
            # Split by common delimiters
            skill_items = re.split(r'[,;]\s*|\n', skills_text)
            skill_keywords = [item.strip() for item in skill_items if item.strip()]
            
            if skill_keywords:
                skills.append({
                    "name": "技术技能",
                    "keywords": skill_keywords[:15]  # Limit to 15 skills
                })
        
        return skills
    
    def _extract_projects(self, content: str) -> List[Dict[str, Any]]:
        """Extract projects (simplified)."""
        return []  # Placeholder - would implement project extraction
    
    def _extract_volunteer(self, content: str) -> List[Dict[str, Any]]:
        """Extract volunteer experience (simplified)."""
        return []  # Placeholder - would implement volunteer extraction
    
    def _extract_key_phrases(self, content: str) -> List[str]:
        """Extract key phrases from general content."""
        import re
        
        # Simple extraction of noun phrases
        words = re.findall(r'\b[A-Z][a-z]*(?:\s+[A-Z][a-z]*)*\b', content)
        return list(set(words))[:10]
    
    def _calculate_parsing_confidence(self, job_info: Dict[str, Any]) -> float:
        """Calculate confidence score for job description parsing."""
        confidence = 0.0
        
        if job_info["title"] != "未指定":
            confidence += 20
        if job_info["company"] != "未指定":
            confidence += 15
        if job_info["requirements"]:
            confidence += 25
        if job_info["responsibilities"]:
            confidence += 20
        if job_info["skills"]:
            confidence += 20
        
        return confidence
    
    def _calculate_resume_parsing_confidence(self, resume_data: Dict[str, Any]) -> float:
        """Calculate confidence score for resume parsing."""
        confidence = 0.0
        
        if resume_data["basics"].get("name"):
            confidence += 20
        if resume_data["basics"].get("email"):
            confidence += 15
        if resume_data["work"]:
            confidence += 30
        if resume_data["education"]:
            confidence += 20
        if resume_data["skills"]:
            confidence += 15
        
        return confidence