"""JSON Resume schema definitions."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from pydantic import BaseModel, Field, HttpUrl, validator


class SkillLevel(str, Enum):
    """Skill proficiency levels."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate" 
    ADVANCED = "advanced"
    EXPERT = "expert"


class ContactInfo(BaseModel):
    """Contact information."""
    
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    url: Optional[HttpUrl] = Field(None, description="Personal website")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Location(BaseModel):
    """Geographic location."""
    
    address: Optional[str] = Field(None, description="Street address")
    postal_code: Optional[str] = Field(None, description="Postal/ZIP code")
    city: Optional[str] = Field(None, description="City")
    country_code: Optional[str] = Field(None, description="Two-letter country code")
    region: Optional[str] = Field(None, description="State/Province/Region")


class Profile(BaseModel):
    """Social/professional profile."""
    
    network: str = Field(..., description="Network name (e.g., LinkedIn, GitHub)")
    username: str = Field(..., description="Username on the network")
    url: Optional[HttpUrl] = Field(None, description="Profile URL")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Basics(BaseModel):
    """Basic personal information."""
    
    name: str = Field(..., description="Full name")
    label: Optional[str] = Field(None, description="Professional title/label")
    image: Optional[HttpUrl] = Field(None, description="Profile image URL")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    url: Optional[HttpUrl] = Field(None, description="Personal website")
    summary: Optional[str] = Field(None, description="Professional summary")
    location: Optional[Location] = Field(None, description="Location information")
    profiles: List[Profile] = Field(default_factory=list, description="Social profiles")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class WorkExperience(BaseModel):
    """Work experience entry."""
    
    id: str = Field(..., description="Unique identifier")
    name: Optional[str] = Field(None, description="Company name")
    company: Optional[str] = Field(None, description="Company name (alias)")
    position: str = Field(..., description="Job title/position")
    url: Optional[HttpUrl] = Field(None, description="Company website")
    start_date: Optional[str] = Field(None, description="Start date (YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="End date (YYYY-MM-DD or 'Present')")
    summary: Optional[str] = Field(None, description="Role summary")
    highlights: List[str] = Field(default_factory=list, description="Key achievements")
    
    # Extended fields for better parsing
    location: Optional[str] = Field(None, description="Job location")
    employment_type: Optional[str] = Field(None, description="Employment type")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }
    
    @validator('company', always=True)
    def set_company(cls, v, values):
        """Set company from name if not provided."""
        return v or values.get('name')


class Education(BaseModel):
    """Education entry."""
    
    id: str = Field(..., description="Unique identifier")
    institution: str = Field(..., description="Institution name")
    url: Optional[HttpUrl] = Field(None, description="Institution website")
    area: Optional[str] = Field(None, description="Field of study")
    study_type: Optional[str] = Field(None, description="Degree type")
    start_date: Optional[str] = Field(None, description="Start date")
    end_date: Optional[str] = Field(None, description="End date")
    score: Optional[str] = Field(None, description="GPA or grade")
    courses: List[str] = Field(default_factory=list, description="Relevant courses")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Award(BaseModel):
    """Award or honor."""
    
    title: str = Field(..., description="Award title")
    date: Optional[str] = Field(None, description="Date received")
    awarder: Optional[str] = Field(None, description="Awarding organization")
    summary: Optional[str] = Field(None, description="Award description")


class Certificate(BaseModel):
    """Professional certificate."""
    
    name: str = Field(..., description="Certificate name")
    date: Optional[str] = Field(None, description="Date obtained")
    url: Optional[HttpUrl] = Field(None, description="Certificate URL")
    issuer: Optional[str] = Field(None, description="Issuing organization")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Publication(BaseModel):
    """Publication entry."""
    
    name: str = Field(..., description="Publication title")
    publisher: Optional[str] = Field(None, description="Publisher")
    release_date: Optional[str] = Field(None, description="Publication date")
    url: Optional[HttpUrl] = Field(None, description="Publication URL")
    summary: Optional[str] = Field(None, description="Publication summary")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Skill(BaseModel):
    """Skill entry."""
    
    name: str = Field(..., description="Skill name")
    level: Optional[SkillLevel] = Field(None, description="Proficiency level")
    keywords: List[str] = Field(default_factory=list, description="Related keywords")


class SkillGroup(BaseModel):
    """Group of related skills."""
    
    name: str = Field(..., description="Skill category name")
    level: Optional[SkillLevel] = Field(None, description="Overall proficiency level")
    keywords: List[str] = Field(default_factory=list, description="Skills in this category")


class Language(BaseModel):
    """Language proficiency."""
    
    language: str = Field(..., description="Language name")
    fluency: Optional[str] = Field(None, description="Fluency level")


class Interest(BaseModel):
    """Personal interest."""
    
    name: str = Field(..., description="Interest name")
    keywords: List[str] = Field(default_factory=list, description="Related keywords")


class Reference(BaseModel):
    """Professional reference."""
    
    name: str = Field(..., description="Reference name")
    reference: str = Field(..., description="Reference statement")


class Project(BaseModel):
    """Project entry."""
    
    name: str = Field(..., description="Project name")
    description: Optional[str] = Field(None, description="Project description")
    highlights: List[str] = Field(default_factory=list, description="Key achievements")
    keywords: List[str] = Field(default_factory=list, description="Technologies used")
    start_date: Optional[str] = Field(None, description="Start date")
    end_date: Optional[str] = Field(None, description="End date")
    url: Optional[HttpUrl] = Field(None, description="Project URL")
    roles: List[str] = Field(default_factory=list, description="Roles in project")
    entity: Optional[str] = Field(None, description="Associated organization")
    type: Optional[str] = Field(None, description="Project type")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Volunteer(BaseModel):
    """Volunteer experience."""
    
    organization: str = Field(..., description="Organization name")
    position: str = Field(..., description="Volunteer role")
    url: Optional[HttpUrl] = Field(None, description="Organization URL")
    start_date: Optional[str] = Field(None, description="Start date")
    end_date: Optional[str] = Field(None, description="End date")
    summary: Optional[str] = Field(None, description="Role summary")
    highlights: List[str] = Field(default_factory=list, description="Key contributions")
    
    class Config:
        json_encoders = {
            HttpUrl: str
        }


class Meta(BaseModel):
    """Resume metadata."""
    
    canonical: Optional[HttpUrl] = Field(None, description="Canonical URL")
    version: Optional[str] = Field(None, description="Resume version")
    last_modified: Optional[datetime] = Field(None, description="Last modification date")
    
    class Config:
        json_encoders = {
            HttpUrl: str,
            datetime: lambda v: v.isoformat()
        }


class JSONResume(BaseModel):
    """Complete JSON Resume structure following JSON Resume schema."""
    
    # Core sections
    basics: Optional[Basics] = Field(None, description="Basic information")
    work: List[WorkExperience] = Field(default_factory=list, description="Work experience")
    volunteer: List[Volunteer] = Field(default_factory=list, description="Volunteer experience")
    education: List[Education] = Field(default_factory=list, description="Education")
    awards: List[Award] = Field(default_factory=list, description="Awards and honors")
    certificates: List[Certificate] = Field(default_factory=list, description="Certificates")
    publications: List[Publication] = Field(default_factory=list, description="Publications")
    skills: List[Union[Skill, SkillGroup]] = Field(default_factory=list, description="Skills")
    languages: List[Language] = Field(default_factory=list, description="Languages")
    interests: List[Interest] = Field(default_factory=list, description="Interests")
    references: List[Reference] = Field(default_factory=list, description="References")
    projects: List[Project] = Field(default_factory=list, description="Projects")
    
    # Metadata
    meta: Optional[Meta] = Field(None, description="Resume metadata")
    
    # Extended fields for Resume AI
    _resume_ai_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Internal Resume AI metadata",
        alias="resumeAIMetadata"
    )
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            HttpUrl: str
        }
    
    def get_all_text(self) -> str:
        """Extract all text content from the resume."""
        text_parts = []
        
        # Basic info
        if self.basics:
            if self.basics.name:
                text_parts.append(self.basics.name)
            if self.basics.label:
                text_parts.append(self.basics.label)
            if self.basics.summary:
                text_parts.append(self.basics.summary)
        
        # Work experience
        for job in self.work:
            text_parts.append(job.position)
            if job.company:
                text_parts.append(job.company)
            if job.summary:
                text_parts.append(job.summary)
            text_parts.extend(job.highlights)
        
        # Education
        for edu in self.education:
            text_parts.append(edu.institution)
            if edu.area:
                text_parts.append(edu.area)
            if edu.study_type:
                text_parts.append(edu.study_type)
            text_parts.extend(edu.courses)
        
        # Skills
        for skill in self.skills:
            if isinstance(skill, Skill):
                text_parts.append(skill.name)
                text_parts.extend(skill.keywords)
            elif isinstance(skill, SkillGroup):
                text_parts.append(skill.name)
                text_parts.extend(skill.keywords)
        
        # Projects
        for project in self.projects:
            text_parts.append(project.name)
            if project.description:
                text_parts.append(project.description)
            text_parts.extend(project.highlights)
            text_parts.extend(project.keywords)
        
        return " ".join(filter(None, text_parts))
    
    def get_skills_list(self) -> List[str]:
        """Get flat list of all skills."""
        skills_list = []
        
        for skill in self.skills:
            if isinstance(skill, Skill):
                skills_list.append(skill.name)
                skills_list.extend(skill.keywords)
            elif isinstance(skill, SkillGroup):
                skills_list.append(skill.name)
                skills_list.extend(skill.keywords)
        
        return list(set(skills_list))  # Remove duplicates
    
    def get_work_experience_years(self) -> Optional[int]:
        """Calculate total years of work experience."""
        if not self.work:
            return None
        
        total_months = 0
        
        for job in self.work:
            if not job.start_date:
                continue
            
            try:
                # Parse start date
                start_parts = job.start_date.split('-')
                start_year = int(start_parts[0])
                start_month = int(start_parts[1]) if len(start_parts) > 1 else 1
                
                # Parse end date
                if job.end_date and job.end_date.lower() != 'present':
                    end_parts = job.end_date.split('-')
                    end_year = int(end_parts[0])
                    end_month = int(end_parts[1]) if len(end_parts) > 1 else 12
                else:
                    # Use current date
                    now = datetime.now()
                    end_year = now.year
                    end_month = now.month
                
                # Calculate months for this job
                job_months = (end_year - start_year) * 12 + (end_month - start_month)
                total_months += max(0, job_months)
                
            except (ValueError, IndexError):
                # Skip jobs with unparseable dates
                continue
        
        return max(0, total_months // 12) if total_months > 0 else None


class ResumeSection(BaseModel):
    """Generic resume section for flexible parsing."""
    
    id: str = Field(..., description="Section identifier")
    title: str = Field(..., description="Section title")
    content: Union[str, List[str], Dict[str, Any]] = Field(..., description="Section content")
    section_type: str = Field(..., description="Type of section")
    order: int = Field(..., description="Display order")
    
    # Coordinate mapping for UI highlighting
    coordinates: Optional[Dict[str, Any]] = Field(None, description="Document coordinates")
    confidence: float = Field(1.0, description="Parsing confidence")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }