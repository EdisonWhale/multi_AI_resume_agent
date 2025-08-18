#!/usr/bin/env python3
"""
Resume AI Demo Script
====================

Demonstrates the core functionality of Resume AI with sample data.

Usage:
    python demo.py                     # Basic demo
    python demo.py --interactive       # Interactive demo
    python demo.py --benchmark         # Performance benchmark
"""

import asyncio
import json
import time
import argparse
from pathlib import Path
from typing import Dict, Any

# Sample resume data
SAMPLE_RESUME = """
Jane Smith
Senior Software Engineer
Email: jane.smith@email.com
Phone: +1 (555) 123-4567
LinkedIn: linkedin.com/in/janesmith

PROFESSIONAL SUMMARY
Experienced software engineer with 5+ years developing scalable web applications.
Strong background in Python, React, and cloud technologies.

WORK EXPERIENCE

Senior Software Developer | TechCorp Inc. | 2021 - Present
• Developed microservices architecture using Python and FastAPI
• Led team of 4 developers on critical customer-facing projects
• Implemented CI/CD pipelines reducing deployment time by 60%
• Collaborated with product managers to define technical requirements

Software Developer | StartupXYZ | 2019 - 2021  
• Built responsive web applications using React and Node.js
• Integrated third-party APIs and payment processing systems
• Participated in agile development process and code reviews
• Maintained 99.9% uptime for production systems

EDUCATION
Bachelor of Science in Computer Science
State University | 2015 - 2019
GPA: 3.7/4.0

TECHNICAL SKILLS
Programming Languages: Python, JavaScript, TypeScript, Java
Frameworks: React, FastAPI, Django, Node.js
Databases: PostgreSQL, MongoDB, Redis
Cloud: AWS, Docker, Kubernetes
Tools: Git, Jenkins, Jira, Slack
"""

SAMPLE_JOB_DESCRIPTION = """
Senior Full Stack Engineer - Remote

We're seeking a Senior Full Stack Engineer to join our growing engineering team. 
You'll work on building scalable web applications using modern technologies.

REQUIREMENTS:
• 5+ years of software development experience
• Strong proficiency in Python and JavaScript/TypeScript
• Experience with React and modern frontend frameworks
• Knowledge of REST APIs and microservices architecture
• Experience with cloud platforms (AWS, Azure, or GCP)
• Familiarity with containerization (Docker, Kubernetes)
• Strong problem-solving and communication skills
• Bachelor's degree in Computer Science or related field

NICE TO HAVE:
• Experience with FastAPI or Django
• Knowledge of CI/CD pipelines
• Experience with database design and optimization
• Previous team leadership experience
• Startup experience

RESPONSIBILITIES:
• Design and implement scalable web applications
• Collaborate with cross-functional teams
• Mentor junior developers
• Participate in architectural decisions
• Ensure code quality through reviews and testing
• Contribute to technical documentation

BENEFITS:
• Competitive salary and equity
• Remote-first culture
• Health, dental, and vision insurance
• Unlimited PTO
• Professional development budget
"""


class ResumeDemoService:
    """Demo service for Resume AI functionality."""
    
    def __init__(self):
        self.stats = {
            'total_operations': 0,
            'total_time': 0,
            'operations': []
        }
    
    async def demo_parsing_agent(self, resume_text: str) -> Dict[str, Any]:
        """Demonstrate parsing agent functionality."""
        print("🔍 Testing Parsing Agent...")
        start_time = time.time()
        
        try:
            # Simulate parsing (in real implementation, this would use the actual agent)
            await asyncio.sleep(0.5)  # Simulate processing time
            
            parsed_data = {
                "basics": {
                    "name": "Jane Smith",
                    "email": "jane.smith@email.com",
                    "phone": "+1 (555) 123-4567",
                    "linkedin": "linkedin.com/in/janesmith"
                },
                "work": [
                    {
                        "company": "TechCorp Inc.",
                        "position": "Senior Software Developer",
                        "start_date": "2021",
                        "end_date": "Present",
                        "highlights": [
                            "Developed microservices architecture using Python and FastAPI",
                            "Led team of 4 developers on critical customer-facing projects",
                            "Implemented CI/CD pipelines reducing deployment time by 60%"
                        ]
                    },
                    {
                        "company": "StartupXYZ",
                        "position": "Software Developer", 
                        "start_date": "2019",
                        "end_date": "2021",
                        "highlights": [
                            "Built responsive web applications using React and Node.js",
                            "Integrated third-party APIs and payment processing systems",
                            "Maintained 99.9% uptime for production systems"
                        ]
                    }
                ],
                "skills": [
                    {
                        "name": "Programming Languages",
                        "keywords": ["Python", "JavaScript", "TypeScript", "Java"]
                    },
                    {
                        "name": "Frameworks",
                        "keywords": ["React", "FastAPI", "Django", "Node.js"]
                    },
                    {
                        "name": "Cloud & Tools",
                        "keywords": ["AWS", "Docker", "Kubernetes", "Git", "Jenkins"]
                    }
                ],
                "education": [
                    {
                        "institution": "State University",
                        "degree": "Bachelor of Science in Computer Science",
                        "start_date": "2015",
                        "end_date": "2019"
                    }
                ]
            }
            
            duration = time.time() - start_time
            self._record_operation("Parsing", duration, True)
            
            print(f"✅ Parsing completed in {duration:.2f}s")
            print(f"   📊 Extracted: {len(parsed_data['work'])} jobs, {len(parsed_data['skills'])} skill categories")
            
            return parsed_data
            
        except Exception as e:
            duration = time.time() - start_time
            self._record_operation("Parsing", duration, False)
            print(f"❌ Parsing failed: {e}")
            return {}
    
    async def demo_ats_agent(self, resume_data: Dict, job_description: str) -> Dict[str, Any]:
        """Demonstrate ATS matching agent."""
        print("\n📊 Testing ATS Matching Agent...")
        start_time = time.time()
        
        try:
            await asyncio.sleep(1.0)  # Simulate processing time
            
            # Simulate ATS analysis
            ats_result = {
                "overall_score": 0.85,
                "keyword_analysis": {
                    "present_keywords": [
                        "Python", "JavaScript", "React", "FastAPI", "AWS", 
                        "Docker", "Microservices", "CI/CD"
                    ],
                    "missing_keywords": [
                        "TypeScript", "Kubernetes", "PostgreSQL"
                    ],
                    "keyword_density": 0.75
                },
                "experience_match": {
                    "years_required": 5,
                    "years_found": 6,
                    "match_score": 0.95
                },
                "skill_categories": {
                    "programming_languages": 0.90,
                    "frameworks": 0.85,
                    "cloud_platforms": 0.80,
                    "tools": 0.75
                },
                "recommendations": [
                    "Add TypeScript to skills section",
                    "Highlight Kubernetes experience if available",
                    "Mention specific AWS services used",
                    "Quantify team leadership achievements"
                ],
                "gaps": [
                    "PostgreSQL database experience not mentioned",
                    "Limited mention of testing frameworks",
                    "Could emphasize problem-solving skills more"
                ]
            }
            
            duration = time.time() - start_time
            self._record_operation("ATS Analysis", duration, True)
            
            print(f"✅ ATS analysis completed in {duration:.2f}s")
            print(f"   🎯 Overall Score: {ats_result['overall_score']:.1%}")
            print(f"   ✅ Keywords Found: {len(ats_result['keyword_analysis']['present_keywords'])}")
            print(f"   ⚠️  Keywords Missing: {len(ats_result['keyword_analysis']['missing_keywords'])}")
            
            return ats_result
            
        except Exception as e:
            duration = time.time() - start_time
            self._record_operation("ATS Analysis", duration, False)
            print(f"❌ ATS analysis failed: {e}")
            return {}
    
    async def demo_hr_agent(self, resume_data: Dict, job_description: str) -> Dict[str, Any]:
        """Demonstrate HR review agent."""
        print("\n👥 Testing HR Review Agent...")
        start_time = time.time()
        
        try:
            await asyncio.sleep(0.8)  # Simulate processing time
            
            hr_result = {
                "overall_assessment": {
                    "experience_analysis": {
                        "total_years": 6,
                        "progression": "Strong upward trajectory",
                        "leadership": "Demonstrated team leadership",
                        "technical_growth": "Excellent"
                    },
                    "culture_fit_score": 0.88,
                    "communication_score": 0.82,
                    "growth_potential": 0.90
                },
                "strengths": [
                    "Strong technical background in required technologies",
                    "Leadership experience with team management",
                    "Track record of improving processes and efficiency",
                    "Experience with modern development practices"
                ],
                "concerns": [
                    "Limited mention of collaboration across teams",
                    "Could provide more specific achievement metrics",
                    "Testing and quality assurance experience unclear"
                ],
                "interview_recommendations": [
                    "Ask about specific AWS services and architectures used",
                    "Discuss leadership style and team management approach",
                    "Inquire about testing strategies and quality practices",
                    "Explore experience with agile methodologies"
                ],
                "salary_recommendation": {
                    "range": "$120,000 - $140,000",
                    "factors": [
                        "Strong technical skills match",
                        "Leadership experience",
                        "Market demand for skillset"
                    ]
                }
            }
            
            duration = time.time() - start_time
            self._record_operation("HR Review", duration, True)
            
            print(f"✅ HR review completed in {duration:.2f}s")
            print(f"   🎯 Culture Fit: {hr_result['overall_assessment']['culture_fit_score']:.1%}")
            print(f"   📈 Growth Potential: {hr_result['overall_assessment']['growth_potential']:.1%}")
            print(f"   💰 Salary Range: {hr_result['salary_recommendation']['range']}")
            
            return hr_result
            
        except Exception as e:
            duration = time.time() - start_time
            self._record_operation("HR Review", duration, False)
            print(f"❌ HR review failed: {e}")
            return {}
    
    async def demo_rewrite_agent(self, resume_data: Dict, ats_result: Dict) -> Dict[str, Any]:
        """Demonstrate rewrite agent."""
        print("\n✍️ Testing Rewrite Agent...")
        start_time = time.time()
        
        try:
            await asyncio.sleep(1.2)  # Simulate processing time
            
            rewrite_result = {
                "suggestions": [
                    {
                        "section": "Professional Summary",
                        "original": "Experienced software engineer with 5+ years developing scalable web applications.",
                        "enhanced": "Results-driven Senior Software Engineer with 6+ years of experience developing high-performance, scalable web applications using Python, React, and cloud technologies.",
                        "improvements": ["Added specific years", "Mentioned key technologies", "Emphasized results"]
                    },
                    {
                        "section": "Work Experience - TechCorp",
                        "original": "Led team of 4 developers on critical customer-facing projects",
                        "enhanced": "Led cross-functional team of 4 developers to deliver 3 critical customer-facing projects, resulting in 25% increase in user engagement",
                        "improvements": ["Added quantifiable results", "Specified project count", "Included impact metrics"]
                    },
                    {
                        "section": "Technical Skills",
                        "original": "Programming Languages: Python, JavaScript, TypeScript, Java",
                        "enhanced": "Programming Languages: Python (5+ years), JavaScript/TypeScript (4+ years), Java (2 years)",
                        "improvements": ["Added experience duration", "Separated JS/TS", "Prioritized by experience"]
                    }
                ],
                "keyword_integration": {
                    "added_keywords": ["TypeScript", "RESTful APIs", "Agile", "Microservices"],
                    "positioning": [
                        "Integrated TypeScript naturally with JavaScript experience",
                        "Highlighted REST API development in project descriptions",
                        "Mentioned agile methodology participation"
                    ]
                },
                "optimization_score": 0.78,
                "changes_made": 12,
                "confidence_level": 0.92
            }
            
            duration = time.time() - start_time
            self._record_operation("Rewrite", duration, True)
            
            print(f"✅ Rewrite completed in {duration:.2f}s")
            print(f"   🔧 Changes Made: {rewrite_result['changes_made']}")
            print(f"   📈 Optimization Score: {rewrite_result['optimization_score']:.1%}")
            print(f"   🎯 Confidence: {rewrite_result['confidence_level']:.1%}")
            
            return rewrite_result
            
        except Exception as e:
            duration = time.time() - start_time
            self._record_operation("Rewrite", duration, False)
            print(f"❌ Rewrite failed: {e}")
            return {}
    
    async def demo_factcheck_agent(self, resume_data: Dict, rewrite_result: Dict) -> Dict[str, Any]:
        """Demonstrate fact-check agent."""
        print("\n🔎 Testing Fact-Check Agent...")
        start_time = time.time()
        
        try:
            await asyncio.sleep(0.6)  # Simulate processing time
            
            factcheck_result = {
                "validation_passed": True,
                "confidence_score": 0.94,
                "issues_found": [],
                "warnings": [
                    "Consider providing more specific metrics for the 25% user engagement increase",
                    "Verify that all years of experience calculations are accurate"
                ],
                "validation_details": {
                    "date_consistency": {
                        "passed": True,
                        "issues": 0,
                        "details": "All employment dates are chronologically consistent"
                    },
                    "achievement_plausibility": {
                        "passed": True,
                        "flagged_claims": 0,
                        "details": "All achievement claims appear realistic for the role level"
                    },
                    "skill_consistency": {
                        "passed": True,
                        "inconsistencies": 0,
                        "details": "Skills align well with demonstrated experience"
                    },
                    "change_validation": {
                        "passed": True,
                        "rejected_changes": 0,
                        "details": "All proposed changes preserve factual accuracy"
                    }
                },
                "recommendations": [
                    "Resume passes all fact-check validations",
                    "Minor warnings can be addressed for maximum impact",
                    "Consider adding more quantifiable metrics where possible"
                ]
            }
            
            duration = time.time() - start_time
            self._record_operation("Fact Check", duration, True)
            
            print(f"✅ Fact-check completed in {duration:.2f}s")
            print(f"   ✅ Validation: {'PASSED' if factcheck_result['validation_passed'] else 'FAILED'}")
            print(f"   🎯 Confidence: {factcheck_result['confidence_score']:.1%}")
            print(f"   ⚠️  Warnings: {len(factcheck_result['warnings'])}")
            
            return factcheck_result
            
        except Exception as e:
            duration = time.time() - start_time
            self._record_operation("Fact Check", duration, False)
            print(f"❌ Fact-check failed: {e}")
            return {}
    
    def _record_operation(self, operation: str, duration: float, success: bool):
        """Record operation statistics."""
        self.stats['total_operations'] += 1
        self.stats['total_time'] += duration
        self.stats['operations'].append({
            'operation': operation,
            'duration': duration,
            'success': success
        })
    
    def print_performance_summary(self):
        """Print performance summary."""
        print("\n" + "="*60)
        print("📊 PERFORMANCE SUMMARY")
        print("="*60)
        
        total_time = self.stats['total_time']
        total_ops = self.stats['total_operations']
        success_count = sum(1 for op in self.stats['operations'] if op['success'])
        
        print(f"Total Operations: {total_ops}")
        print(f"Successful Operations: {success_count}")
        print(f"Success Rate: {success_count/total_ops:.1%}")
        print(f"Total Processing Time: {total_time:.2f}s")
        print(f"Average Time per Operation: {total_time/total_ops:.2f}s")
        
        print("\nDetailed Breakdown:")
        for op in self.stats['operations']:
            status = "✅" if op['success'] else "❌"
            print(f"  {status} {op['operation']}: {op['duration']:.2f}s")
    
    async def run_full_demo(self, interactive=False):
        """Run complete demo workflow."""
        print("🎯 Resume AI - Complete Workflow Demo")
        print("="*60)
        
        if interactive:
            input("Press Enter to start the demo...")
        
        # Step 1: Parse Resume
        parsed_data = await self.demo_parsing_agent(SAMPLE_RESUME)
        if not parsed_data:
            return False
        
        if interactive:
            input("\nPress Enter to continue to ATS analysis...")
        
        # Step 2: ATS Analysis
        ats_result = await self.demo_ats_agent(parsed_data, SAMPLE_JOB_DESCRIPTION)
        if not ats_result:
            return False
        
        if interactive:
            input("\nPress Enter to continue to HR review...")
        
        # Step 3: HR Review
        hr_result = await self.demo_hr_agent(parsed_data, SAMPLE_JOB_DESCRIPTION)
        if not hr_result:
            return False
        
        if interactive:
            input("\nPress Enter to continue to rewrite optimization...")
        
        # Step 4: Rewrite
        rewrite_result = await self.demo_rewrite_agent(parsed_data, ats_result)
        if not rewrite_result:
            return False
        
        if interactive:
            input("\nPress Enter to continue to fact-checking...")
        
        # Step 5: Fact Check
        factcheck_result = await self.demo_factcheck_agent(parsed_data, rewrite_result)
        if not factcheck_result:
            return False
        
        # Summary
        self.print_performance_summary()
        
        print("\n🎉 DEMO COMPLETED SUCCESSFULLY!")
        print(f"✅ All 5 agents executed successfully")
        print(f"📊 Final ATS Score: {ats_result['overall_score']:.1%}")
        print(f"🎯 Fact-Check Confidence: {factcheck_result['confidence_score']:.1%}")
        print(f"🔧 Total Optimizations: {rewrite_result['changes_made']}")
        
        return True


async def main():
    """Main demo function."""
    parser = argparse.ArgumentParser(description="Resume AI Demo")
    parser.add_argument("--interactive", action="store_true", help="Interactive demo mode")
    parser.add_argument("--benchmark", action="store_true", help="Run performance benchmark")
    parser.add_argument("--quiet", action="store_true", help="Minimal output")
    
    args = parser.parse_args()
    
    demo = ResumeDemoService()
    
    try:
        if args.benchmark:
            print("🏃 Running Performance Benchmark...")
            runs = 3
            
            for i in range(runs):
                print(f"\n--- Benchmark Run {i+1}/{runs} ---")
                await demo.run_full_demo(interactive=False)
            
            print(f"\n📊 Benchmark completed: {runs} runs")
            
        else:
            success = await demo.run_full_demo(interactive=args.interactive)
            
            if not success:
                print("❌ Demo failed - check your configuration")
                return 1
        
        return 0
        
    except KeyboardInterrupt:
        print("\n⏹️  Demo interrupted")
        return 1


if __name__ == "__main__":
    asyncio.run(main())