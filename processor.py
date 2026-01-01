# processor.py - Job processing and enrichment

import re
import json
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional
import logging
from dateutil import parser as date_parser

from config import MIN_MATCH_SCORE, SALARY_RANGES
from database import DatabaseManager

logger = logging.getLogger(__name__)

class JobProcessor:
    """Process and enrich job data"""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.skills_list = self._load_skills()
        self.categories = self._load_categories()
        self.keywords = self._load_keywords()
    
    def _load_skills(self) -> List[str]:
        """Load skills list"""
        return [
            'python', 'javascript', 'java', 'typescript', 'react', 'angular', 'vue',
            'node.js', 'django', 'flask', 'php', 'ruby', 'go', 'rust', 'aws',
            'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'mysql',
            'postgresql', 'mongodb', 'redis', 'elasticsearch', 'machine learning',
            'ai', 'data science', 'devops', 'ci/cd', 'git', 'agile', 'scrum'
        ]
    
    def _load_categories(self) -> Dict[str, List[str]]:
        """Load job categories"""
        return {
            'development': ['developer', 'engineer', 'programmer', 'software', 'backend', 'frontend'],
            'design': ['designer', 'ui', 'ux', 'figma', 'photoshop', 'illustrator'],
            'marketing': ['marketing', 'seo', 'social media', 'content', 'digital marketing'],
            'writing': ['writer', 'content', 'copy', 'blog', 'article'],
            'consulting': ['consultant', 'advisor', 'strategy'],
            'support': ['support', 'customer service', 'help desk'],
            'management': ['manager', 'director', 'lead', 'head of'],
            'sales': ['sales', 'account executive', 'business development'],
            'data': ['data', 'analyst', 'scientist', 'analytics'],
            'devops': ['devops', 'cloud', 'aws', 'azure'],
            'product': ['product manager', 'product owner'],
            'qa': ['qa', 'quality assurance', 'tester'],
            'security': ['security', 'cybersecurity', 'infosec'],
        }
    
    def _load_keywords(self) -> Dict[str, Dict[str, List[str]]]:
        """Load keywords for classification"""
        return {
            'job_type': {
                'freelance': ['freelance', 'contractor', 'gig', 'hourly', 'project basis'],
                'contract': ['contract', 'temporary', 'temp', '6 month', '12 month'],
                'full_time': ['full-time', 'full time', 'permanent', 'employee'],
                'part_time': ['part-time', 'part time', 'hours per week'],
                'internship': ['intern', 'internship', 'trainee']
            },
            'experience': {
                'entry': ['entry-level', 'entry level', 'junior', '0-2 years', 'graduate'],
                'mid': ['mid-level', 'mid level', '3-5 years', 'experienced'],
                'senior': ['senior', 'lead', 'principal', '5+ years', 'expert'],
                'executive': ['director', 'vp', 'chief', 'head of', 'c-level']
            },
            'remote': {
                'fully_remote': ['fully remote', '100% remote', 'remote only', 'work from anywhere'],
                'remote_first': ['remote first', 'remote-friendly', 'remote ok'],
                'hybrid': ['hybrid', 'partially remote', 'flexible remote'],
                'onsite': ['onsite', 'in-office', 'relocation required']
            }
        }
    
    def process_job(self, raw_job: Dict[str, Any]) -> Dict[str, Any]:
        """Process and enrich a single job"""
        try:
            # Basic info
            job_data = {
                'title': raw_job.get('title', '')[:200],
                'company': raw_job.get('company', '')[:100],
                'location': raw_job.get('location', '')[:100],
                'description': raw_job.get('description', '')[:5000],
                'job_url': raw_job.get('job_url', ''),
                'source': raw_job.get('source', ''),
                'source_url': raw_job.get('source_url', ''),
                'raw_data': raw_job.get('raw_data', {})
            }
            
            # Parse date
            try:
                published = raw_job.get('published', '')
                if published:
                    job_data['posted_date'] = date_parser.parse(published).isoformat()
                else:
                    job_data['posted_date'] = datetime.now().isoformat()
            except:
                job_data['posted_date'] = datetime.now().isoformat()
            
            # Analyze text
            text = f"{job_data['title']} {job_data['description']}".lower()
            
            # Detect job type
            job_data['job_type'] = self._detect_job_type(text)
            
            # Detect category
            job_data['category'] = self._detect_category(text)
            
            # Extract skills
            job_data['skills'] = self._extract_skills(text)
            
            # Detect experience level
            job_data['experience_level'] = self._detect_experience(text)
            
            # Detect remote level
            job_data['remote_level'] = self._detect_remote(text)
            
            # Estimate salary
            salary_range = self._estimate_salary(text, job_data['experience_level'])
            job_data['salary_min'], job_data['salary_max'] = salary_range
            
            # Generate tags
            job_data['tags'] = self._generate_tags(job_data, text)
            
            # Calculate match score
            job_data['match_score'] = self._calculate_match_score(job_data)
            
            # Currency
            job_data['currency'] = 'USD'
            
            return job_data
            
        except Exception as e:
            logger.error(f"Error processing job: {e}")
            # Return minimal job data
            return {
                'title': raw_job.get('title', ''),
                'company': raw_job.get('company', ''),
                'location': raw_job.get('location', ''),
                'description': raw_job.get('description', ''),
                'job_url': raw_job.get('job_url', ''),
                'source': raw_job.get('source', ''),
                'source_url': raw_job.get('source_url', ''),
                'posted_date': datetime.now().isoformat(),
                'match_score': 0
            }
    
    def _detect_job_type(self, text: str) -> str:
        """Detect job type from text"""
        for job_type, keywords in self.keywords['job_type'].items():
            if any(keyword in text for keyword in keywords):
                return job_type
        return 'unknown'
    
    def _detect_category(self, text: str) -> str:
        """Detect job category"""
        for category, keywords in self.categories.items():
            if any(keyword in text for keyword in keywords):
                return category
        return 'other'
    
    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills from text"""
        found = set()
        for skill in self.skills_list:
            if re.search(r'\b' + re.escape(skill) + r'\b', text, re.IGNORECASE):
                found.add(skill.title())
        return list(found)[:10]  # Limit to 10 skills
    
    def _detect_experience(self, text: str) -> str:
        """Detect experience level"""
        for level, keywords in self.keywords['experience'].items():
            if any(keyword in text for keyword in keywords):
                return level
        return 'unknown'
    
    def _detect_remote(self, text: str) -> str:
        """Detect remote level"""
        for level, keywords in self.keywords['remote'].items():
            if any(keyword in text for keyword in keywords):
                return level
        return 'unknown'
    
    def _estimate_salary(self, text: str, experience_level: str) -> Tuple[Optional[float], Optional[float]]:
        """Estimate salary range"""
        # Look for salary patterns
        patterns = [
            (r'\$(\d{1,3}(?:,\d{3})*)(?:\s*-\s*\$?(\d{1,3}(?:,\d{3})*))?\s*(?:per year|annually|yearly)', 
             lambda m: (float(m.group(1).replace(',', '')), 
                       float(m.group(2).replace(',', '')) if m.group(2) else float(m.group(1).replace(',', '')) * 1.2)),
            (r'\$(\d{2,3})k?(?:\s*-\s*\$?(\d{2,3})k?)?', 
             lambda m: (float(m.group(1)) * 1000, 
                       float(m.group(2)) * 1000 if m.group(2) else float(m.group(1)) * 1200)),
            (r'\$(\d{2,5})\s*(?:per hour|hourly|/h)', 
             lambda m: (float(m.group(1)) * 2080, float(m.group(1)) * 2080 * 1.2)),
        ]
        
        for pattern, converter in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return converter(match)
                except:
                    continue
        
        # Default based on experience
        defaults = SALARY_RANGES.get(experience_level, (50000, 100000))
        return defaults
    
    def _generate_tags(self, job_data: Dict[str, Any], text: str) -> List[str]:
        """Generate tags for job"""
        tags = set()
        
        # Add basic tags
        if job_data['job_type'] != 'unknown':
            tags.add(job_data['job_type'])
        if job_data['category'] != 'other':
            tags.add(job_data['category'])
        if job_data['experience_level'] != 'unknown':
            tags.add(job_data['experience_level'])
        if job_data['remote_level'] != 'unknown':
            tags.add(job_data['remote_level'])
        
        # Add skill tags
        for skill in job_data.get('skills', [])[:3]:
            tags.add(skill.lower())
        
        # Add urgency tags
        if any(word in text for word in ['urgent', 'immediate', 'asap', 'start immediately']):
            tags.add('urgent')
        
        # Add tech tags
        if any(tech in text for tech in ['react', 'angular', 'vue']):
            tags.add('frontend')
        if any(tech in text for tech in ['node', 'django', 'flask', 'spring']):
            tags.add('backend')
        
        return list(tags)
    
    def _calculate_match_score(self, job_data: Dict[str, Any]) -> float:
        """Calculate match score (0-100)"""
        score = 0
        
        # Remote work
        if job_data['remote_level'] == 'fully_remote':
            score += 30
        elif job_data['remote_level'] == 'remote_first':
            score += 20
        elif job_data['remote_level'] == 'hybrid':
            score += 10
        
        # Skills
        if job_data.get('skills'):
            score += min(len(job_data['skills']) * 5, 30)
        
        # Salary present
        if job_data.get('salary_min'):
            score += 10
        
        # Company name
        if job_data['company'] and len(job_data['company']) > 2:
            score += 10
        
        # Description length
        desc_len = len(job_data.get('description', ''))
        if desc_len > 500:
            score += 10
        elif desc_len > 200:
            score += 5
        
        return min(score, 100)
    
    def process_batch(self, raw_jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process a batch of jobs"""
        processed = []
        for raw_job in raw_jobs:
            job = self.process_job(raw_job)
            if job.get('match_score', 0) >= MIN_MATCH_SCORE:
                processed.append(job)
        
        logger.info(f"Processed {len(processed)}/{len(raw_jobs)} jobs (≥{MIN_MATCH_SCORE}% match)")
        return processed