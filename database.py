#!/usr/bin/env python3
"""
Database management for JobLeadsMaster
"""

import sqlite3
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from config import DATABASE_PATH

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.db_path = DATABASE_PATH
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """Initialize database tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Jobs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    location TEXT,
                    salary TEXT,
                    description TEXT,
                    url TEXT UNIQUE,
                    source TEXT NOT NULL,
                    posted_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    match_score INTEGER DEFAULT 0,
                    job_type TEXT,
                    experience_level TEXT,
                    is_remote INTEGER DEFAULT 0
                )
            ''')
            
            # Sources table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    url TEXT NOT NULL,
                    type TEXT DEFAULT 'rss',
                    params TEXT DEFAULT '{}',
                    last_fetched TIMESTAMP,
                    last_success TIMESTAMP,
                    status TEXT DEFAULT 'active',
                    success_rate FLOAT DEFAULT 1.0,
                    total_fetches INTEGER DEFAULT 0,
                    success_fetches INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Statistics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS statistics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE UNIQUE NOT NULL,
                    total_jobs INTEGER DEFAULT 0,
                    new_jobs INTEGER DEFAULT 0,
                    total_sources INTEGER DEFAULT 0,
                    active_sources INTEGER DEFAULT 0,
                    avg_match_score FLOAT DEFAULT 0.0,
                    top_source TEXT,
                    top_source_jobs INTEGER DEFAULT 0,
                    execution_time FLOAT DEFAULT 0.0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_jobs_url ON jobs(url)')
            
            conn.commit()
        logger.info(f"Database initialized at {self.db_path}")
    
    def save_job(self, job_data: Dict[str, Any]) -> Optional[int]:
        """Save job to database, return job ID"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if job already exists by URL
                cursor.execute('SELECT id FROM jobs WHERE url = ?', (job_data.get('url'),))
                existing = cursor.fetchone()
                
                if existing:
                    # Update existing job
                    cursor.execute('''
                        UPDATE jobs 
                        SET title = ?, company = ?, location = ?, salary = ?, 
                            description = ?, source = ?, posted_date = ?, 
                            match_score = ?, job_type = ?, experience_level = ?,
                            is_remote = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE url = ?
                    ''', (
                        job_data.get('title'),
                        job_data.get('company'),
                        job_data.get('location'),
                        job_data.get('salary'),
                        job_data.get('description'),
                        job_data.get('source'),
                        job_data.get('posted_date'),
                        job_data.get('match_score', 0),
                        job_data.get('job_type'),
                        job_data.get('experience_level'),
                        1 if job_data.get('is_remote', False) else 0,
                        job_data.get('url')
                    ))
                    job_id = existing[0]
                else:
                    # Insert new job
                    cursor.execute('''
                        INSERT INTO jobs 
                        (title, company, location, salary, description, url, 
                         source, posted_date, match_score, job_type, experience_level, is_remote)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        job_data.get('title'),
                        job_data.get('company'),
                        job_data.get('location'),
                        job_data.get('salary'),
                        job_data.get('description'),
                        job_data.get('url'),
                        job_data.get('source'),
                        job_data.get('posted_date'),
                        job_data.get('match_score', 0),
                        job_data.get('job_type'),
                        job_data.get('experience_level'),
                        1 if job_data.get('is_remote', False) else 0
                    ))
                    job_id = cursor.lastrowid
                
                conn.commit()
                return job_id
        except Exception as e:
            logger.error(f"Error saving job: {e}")
            return None
    
    def update_source_status(self, source_name: str, success: bool = True, jobs_fetched: int = 0):
        """Update source statistics after fetching"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get current source stats
                cursor.execute('SELECT total_fetches, success_fetches FROM sources WHERE name = ?', (source_name,))
                result = cursor.fetchone()
                
                if result:
                    total_fetches, success_fetches = result
                    total_fetches += 1
                    success_fetches += 1 if success else 0
                    success_rate = success_fetches / total_fetches if total_fetches > 0 else 0
                    
                    cursor.execute('''
                        UPDATE sources 
                        SET last_fetched = CURRENT_TIMESTAMP,
                            last_success = CASE WHEN ? = 1 THEN CURRENT_TIMESTAMP ELSE last_success END,
                            total_fetches = ?,
                            success_fetches = ?,
                            success_rate = ?,
                            status = CASE WHEN success_rate < 0.3 THEN 'inactive' ELSE 'active' END
                        WHERE name = ?
                    ''', (1 if success else 0, total_fetches, success_fetches, success_rate, source_name))
                else:
                    # Insert new source
                    cursor.execute('''
                        INSERT INTO sources (name, url, last_fetched, last_success, 
                                           total_fetches, success_fetches, success_rate)
                        VALUES (?, ?, CURRENT_TIMESTAMP, ?, 1, ?, ?)
                    ''', (source_name, f"https://{source_name}.com", 
                          1 if success else 0, 1 if success else 0, 1.0 if success else 0.0))
                
                conn.commit()
        except Exception as e:
            logger.error(f"Error updating source status: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        stats = {}
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Total jobs
                cursor.execute("SELECT COUNT(*) FROM jobs")
                stats['total_jobs'] = cursor.fetchone()[0]
                
                # Jobs today
                cursor.execute("SELECT COUNT(*) FROM jobs WHERE DATE(created_at) = DATE('now')")
                stats['jobs_today'] = cursor.fetchone()[0]
                
                # Active sources
                cursor.execute("SELECT COUNT(*) FROM sources WHERE status = 'active'")
                stats['active_sources'] = cursor.fetchone()[0]
                
                # Total sources
                cursor.execute("SELECT COUNT(*) FROM sources")
                stats['total_sources'] = cursor.fetchone()[0]
                
                # Top sources (last 7 days)
                cursor.execute('''
                    SELECT source, COUNT(*) as count 
                    FROM jobs 
                    WHERE created_at >= datetime('now', '-7 days')
                    GROUP BY source 
                    ORDER BY count DESC 
                    LIMIT 10
                ''')
                stats['top_sources'] = {row[0]: row[1] for row in cursor.fetchall()}
                
                # Average match score
                cursor.execute("SELECT AVG(match_score) FROM jobs WHERE match_score > 0")
                avg_score = cursor.fetchone()[0]
                stats['avg_match_score'] = round(avg_score, 2) if avg_score else 0
                
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            stats = {
                'total_jobs': 0,
                'jobs_today': 0,
                'active_sources': 0,
                'total_sources': 0,
                'top_sources': {},
                'avg_match_score': 0
            }
        
        return stats
    
    def cleanup_old_jobs(self, days: int = 30):
        """Remove jobs older than specified days"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM jobs WHERE created_at < datetime('now', '-? days')", (days,))
                deleted = cursor.rowcount
                conn.commit()
                logger.info(f"Cleaned up {deleted} old jobs (older than {days} days)")
                return deleted
        except Exception as e:
            logger.error(f"Error cleaning up old jobs: {e}")
            return 0