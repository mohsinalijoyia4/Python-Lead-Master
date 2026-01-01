# config.py - Centralized configuration

import os
from datetime import timedelta

# ==================== PROJECT SETTINGS ====================
PROJECT_NAME = "JobLeadsMaster"
VERSION = "4.0.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ==================== DATABASE SETTINGS ====================
DATABASE_NAME = "job_leads_master.db"
DATABASE_PATH = os.path.join(BASE_DIR, DATABASE_NAME)

# ==================== EXCEL SETTINGS ====================
EXCEL_FILE = "Job_Leads_Master.xlsx"
EXCEL_PATH = os.path.join(BASE_DIR, EXCEL_FILE)
EXPORT_BATCH_SIZE = 1000

# ==================== FETCHING SETTINGS ====================
MAX_CONCURRENT_WORKERS = 25
REQUEST_TIMEOUT = 30
RETRY_ATTEMPTS = 3
RATE_LIMIT_DELAY = 0.5  # seconds between requests

# ==================== SOURCE SETTINGS ====================
MAX_SOURCES_PER_RUN = 50  # Can be increased to 109
SOURCE_RETENTION_DAYS = 30
MIN_JOBS_PER_SOURCE = 1

# ==================== PROXY SETTINGS ====================
USE_PROXIES = True
PROXY_FILE = "proxies.txt"
PROXY_REFRESH_HOURS = 12
PROXY_MIN_SUCCESS_RATE = 0.6

# ==================== CACHE SETTINGS ====================
CACHE_ENABLED = True
CACHE_DURATION = 1800  # 30 minutes

# ==================== USER AGENTS ====================
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
]

# ==================== JOB PROCESSING ====================
MIN_MATCH_SCORE = 60
SALARY_RANGES = {
    'junior': (30000, 70000),
    'mid': (70000, 120000),
    'senior': (120000, 250000),
    'executive': (200000, 500000),
}

# ==================== LOGGING ====================
LOG_LEVEL = "INFO"
LOG_FILE = "job_leads.log"

# ==================== EXPORT FORMATS ====================
EXPORT_FORMATS = {
    'excel': True,
    'csv': False,
    'json': False,
}

# ==================== SCHEDULING ====================
SCHEDULE_INTERVAL_HOURS = 6
MAX_RUN_TIME_MINUTES = 120

# ==================== VALIDATION ====================
MIN_JOB_TITLE_LENGTH = 3
MAX_JOB_TITLE_LENGTH = 200
MIN_COMPANY_NAME_LENGTH = 2
MAX_DESCRIPTION_LENGTH = 5000

# ==================== NOTIFICATIONS ====================
ENABLE_NOTIFICATIONS = False
NOTIFICATION_EMAIL = ""
SLACK_WEBHOOK = ""

# Load environment-specific settings
try:
    from local_config import *
except ImportError:
    pass