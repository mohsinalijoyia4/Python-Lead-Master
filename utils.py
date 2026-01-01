# utils.py - Utility functions

import time
import random
import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta
import hashlib

def setup_logging(log_file: str = "job_leads.log"):
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

def print_banner():
    """Print startup banner"""
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║                    JOB LEADS MASTER v4.0                         ║
║                    Scale: 109+ Sources                           ║
║                    Output: Single Excel File                     ║
║                    Always Run: main_script.py                    ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(banner)

def format_number(num: int) -> str:
    """Format number with commas"""
    return f"{num:,}"

def generate_job_hash(job_data: Dict[str, Any]) -> str:
    """Generate hash for job deduplication"""
    content = f"{job_data.get('title', '')}{job_data.get('company', '')}{job_data.get('job_url', '')}"
    return hashlib.sha256(content.encode()).hexdigest()[:32]

def safe_get(data: Dict[str, Any], key: str, default: Any = "") -> Any:
    """Safely get value from dictionary"""
    keys = key.split('.')
    for k in keys:
        if isinstance(data, dict) and k in data:
            data = data[k]
        else:
            return default
    return data

def format_duration(seconds: float) -> str:
    """Format duration in seconds to readable string"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"

def validate_job(job: Dict[str, Any]) -> bool:
    """Validate job data"""
    if not job.get('title') or len(job.get('title', '')) < 3:
        return False
    if not job.get('job_url'):
        return False
    if not job.get('source'):
        return False
    return True