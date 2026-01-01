# fetcher.py - Job fetching
import time
import random
import logging
from typing import Dict, List, Any
import requests
from config import REQUEST_TIMEOUT, RETRY_ATTEMPTS, USER_AGENTS

logger = logging.getLogger(__name__)

class AdvancedFetcher:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': random.choice(USER_AGENTS)})
    
    def fetch_source(self, source: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch jobs from a single source"""
        source_name = source.get('name', 'Unknown')
        url = source.get('url', '')
        source_type = source.get('type', 'rss')
        
        logger.info(f"Fetching from {source_name} ({source_type})")
        
        # For now, simulate fetching with random data
        # In a real implementation, you would actually fetch from the URLs
        
        time.sleep(0.5)  # Simulate network delay
        
        # Generate some sample jobs
        sample_jobs = self._generate_sample_jobs(source_name)
        
        return {
            'status': 'success',
            'source': source_name,
            'data': sample_jobs,
            'count': len(sample_jobs)
        }
    
    def _generate_sample_jobs(self, source_name: str) -> List[Dict[str, Any]]:
        """Generate sample job data for testing"""
        job_titles = [
            "Senior Software Engineer", "Frontend Developer", "Backend Developer",
            "Full Stack Developer", "DevOps Engineer", "Data Scientist",
            "Machine Learning Engineer", "Product Manager", "UX Designer",
            "QA Engineer", "System Administrator", "Cloud Architect"
        ]
        
        companies = [
            "TechCorp", "InnovateCo", "Digital Solutions", "Future Tech",
            "Smart Systems", "Code Masters", "Data Analytics Inc", "Cloud Ventures"
        ]
        
        locations = [
            "Remote", "New York, NY", "San Francisco, CA", "Austin, TX",
            "Chicago, IL", "Boston, MA", "Seattle, WA", "Denver, CO"
        ]
        
        jobs = []
        num_jobs = random.randint(5, 20)
        
        for i in range(num_jobs):
            job = {
                'title': random.choice(job_titles),
                'company': random.choice(companies),
                'location': random.choice(locations),
                'salary': f"${random.randint(80, 180)}k",
                'description': f"Join our team as a {random.choice(job_titles)} working on exciting projects.",
                'url': f"https://{source_name.lower()}.com/job/{i}",
                'source': source_name,
                'posted_date': '2024-12-28',
                'match_score': random.randint(60, 95),
                'job_type': random.choice(['Full-time', 'Contract', 'Part-time']),
                'experience_level': random.choice(['Junior', 'Mid-level', 'Senior']),
                'is_remote': random.choice([True, False])
            }
            jobs.append(job)
        
        return jobs