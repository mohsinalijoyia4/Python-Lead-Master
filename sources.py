# sources.py - Source management
import logging
from typing import List, Dict, Any
from config import MAX_SOURCES_PER_RUN

logger = logging.getLogger(__name__)

class SourceManager:
    def __init__(self):
        self.sources = self._load_sources()
    
    def _load_sources(self) -> List[Dict[str, Any]]:
        """Load job sources"""
        # Sample sources - you can expand this list
        sample_sources = [
            {"name": "Indeed", "url": "https://www.indeed.com/rss", "type": "rss"},
            {"name": "LinkedIn", "url": "https://www.linkedin.com/jobs/feed/", "type": "rss"},
            {"name": "Glassdoor", "url": "https://www.glassdoor.com/Job/rss", "type": "rss"},
            {"name": "Monster", "url": "https://www.monster.com/rss/", "type": "rss"},
            {"name": "CareerBuilder", "url": "https://www.careerbuilder.com/rss", "type": "rss"},
            {"name": "SimplyHired", "url": "https://www.simplyhired.com/rss", "type": "rss"},
            {"name": "ZipRecruiter", "url": "https://www.ziprecruiter.com/rss", "type": "rss"},
            {"name": "Dice", "url": "https://www.dice.com/rss", "type": "rss"},
            {"name": "AngelList", "url": "https://angel.co/rss", "type": "rss"},
            {"name": "StackOverflow", "url": "https://stackoverflow.com/jobs/feed", "type": "rss"},
            {"name": "GitHub", "url": "https://jobs.github.com/positions.json", "type": "json"},
            {"name": "RemoteOK", "url": "https://remoteok.io/remote-jobs.rss", "type": "rss"},
            {"name": "WeWorkRemotely", "url": "https://weworkremotely.com/categories/remote-programming-jobs.rss", "type": "rss"},
            {"name": "Remote.co", "url": "https://remote.co/remote-jobs/feed/", "type": "rss"},
            {"name": "FlexJobs", "url": "https://www.flexjobs.com/rss", "type": "rss"},
            {"name": "Upwork", "url": "https://www.upwork.com/ab/feed/jobs/rss", "type": "rss"},
            {"name": "Freelancer", "url": "https://www.freelancer.com/rss", "type": "rss"},
            {"name": "PeoplePerHour", "url": "https://www.peopleperhour.com/rss", "type": "rss"},
            {"name": "Toptal", "url": "https://www.toptal.com/rss", "type": "rss"},
            {"name": "Remotive", "url": "https://remotive.io/remote-jobs/feed", "type": "rss"},
            {"name": "Jobspresso", "url": "https://jobspresso.co/feed/", "type": "rss"},
            {"name": "WorkingNomads", "url": "https://www.workingnomads.com/jobsapi", "type": "json"},
            {"name": "SkipTheDrive", "url": "https://www.skipthedrive.com/feed/", "type": "rss"},
            {"name": "VirtualVocations", "url": "https://www.virtualvocations.com/rss", "type": "rss"},
            {"name": "PowerToFly", "url": "https://powertofly.com/jobs/feed/", "type": "rss"},
        ]
        logger.info(f"Loaded {len(sample_sources)} sources")
        return sample_sources
    
    def get_sources_for_fetching(self, max_sources: int = None) -> List[Dict[str, Any]]:
        """Get sources to fetch"""
        if max_sources is None:
            max_sources = MAX_SOURCES_PER_RUN
        
        # For now, just return the first N sources
        sources_to_fetch = self.sources[:min(max_sources, len(self.sources))]
        
        # Log which sources we're fetching
        source_names = [s['name'] for s in sources_to_fetch]
        logger.info(f"Selected {len(sources_to_fetch)} sources: {', '.join(source_names[:5])}..." 
                   if len(source_names) > 5 else f"Selected sources: {', '.join(source_names)}")
        
        return sources_to_fetch