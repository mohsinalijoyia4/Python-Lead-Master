#!/usr/bin/env python3
"""
MAIN SCRIPT - Always run this file
Job Leads Aggregator v4.0
Scales to 109+ sources, single Excel output
"""

import sys
import time
import json
import concurrent.futures
from datetime import datetime
from typing import List, Dict, Any
import logging

# Import our modules
from config import (
    MAX_CONCURRENT_WORKERS, MAX_SOURCES_PER_RUN,
    PROJECT_NAME, VERSION
)
from utils import setup_logging, print_banner, format_number, format_duration
from database import DatabaseManager
from sources import SourceManager
from fetcher import AdvancedFetcher
from processor import JobProcessor
from exporter import ExcelExporter

# Setup logging
logger = setup_logging()

class JobLeadsMaster:
    """Main orchestrator class"""
    
    def __init__(self):
        print_banner()
        logger.info(f"Starting {PROJECT_NAME} v{VERSION}")
        
        # Initialize components
        self.db = DatabaseManager()
        self.source_manager = SourceManager()
        self.fetcher = AdvancedFetcher()
        self.processor = JobProcessor()
        self.exporter = ExcelExporter()
        
        # Statistics
        self.stats = {
            'start_time': None,
            'end_time': None,
            'sources_attempted': 0,
            'sources_successful': 0,
            'sources_failed': 0,
            'jobs_fetched': 0,
            'jobs_processed': 0,
            'jobs_saved': 0,
            'execution_time': 0
        }
    
    def run(self, max_sources: int = None, user_type: str = "all"):
        """Main execution method"""
        self.stats['start_time'] = datetime.now()
        
        try:
            # Step 1: Get sources
            if max_sources is None:
                max_sources = MAX_SOURCES_PER_RUN
            
            sources = self.source_manager.get_sources_for_fetching(max_sources)
            self.stats['sources_attempted'] = len(sources)
            
            logger.info(f"📡 Fetching from {len(sources)} sources...")
            print(f"\n🔍 Fetching from {len(sources)} sources...")
            
            # Step 2: Fetch sources in parallel
            all_jobs = []
            source_results = []
            
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=min(MAX_CONCURRENT_WORKERS, len(sources))
            ) as executor:
                # Submit all fetch tasks
                future_to_source = {
                    executor.submit(self.fetcher.fetch_source, source): source
                    for source in sources
                }
                
                # Process results as they complete
                completed = 0
                for future in concurrent.futures.as_completed(future_to_source):
                    source = future_to_source[future]
                    completed += 1
                    
                    try:
                        result = future.result(timeout=60)
                        source_results.append(result)
                        
                        if result['status'] == 'success':
                            self.stats['sources_successful'] += 1
                            jobs = result.get('data', [])
                            self.stats['jobs_fetched'] += len(jobs)
                            all_jobs.extend(jobs)
                            
                            # Print source result
                            print(f"  ✓ {source['name']:30} - {len(jobs):4} jobs")
                            
                            # Log detailed info for first few sources
                            if self.stats['sources_successful'] <= 5:
                                for job in jobs[:2]:
                                    logger.debug(f"    Job: {job.get('title', '')[:50]}...")
                        else:
                            self.stats['sources_failed'] += 1
                            print(f"  ✗ {source['name']:30} - {result.get('error', 'Failed')}")
                    
                    except Exception as e:
                        self.stats['sources_failed'] += 1
                        logger.error(f"Error with source {source['name']}: {e}")
                        print(f"  ✗ {source['name']:30} - Error")
            
            # Step 3: Process jobs
            logger.info(f"⚙️  Processing {len(all_jobs)} jobs...")
            print(f"\n⚙️  Processing {len(all_jobs)} jobs...")
            
            processed_jobs = self.processor.process_batch(all_jobs)
            self.stats['jobs_processed'] = len(processed_jobs)
            
            # Step 4: Save to database
            logger.info(f"💾 Saving {len(processed_jobs)} jobs to database...")
            print(f"\n💾 Saving {len(processed_jobs)} jobs to database...")
            
            saved_count = 0
            for job in processed_jobs:
                try:
                    job_id = self.db.save_job(job)
                    if job_id:
                        saved_count += 1
                        if saved_count % 50 == 0:
                            print(f"    Saved {saved_count} jobs...")
                except Exception as e:
                    logger.error(f"Error saving job: {e}")
            
            self.stats['jobs_saved'] = saved_count
            
            # Step 5: Export to Excel
            logger.info("📊 Exporting to Excel...")
            print(f"\n📊 Exporting to Excel...")
            
            excel_file = self.exporter.export_new_jobs()
            
            # Step 6: Update statistics
            self.stats['end_time'] = datetime.now()
            self.stats['execution_time'] = (
                self.stats['end_time'] - self.stats['start_time']
            ).total_seconds()
            
            # Save statistics to database
            self._save_statistics()
            
            # Step 7: Print summary
            self._print_summary(excel_file)
            
            return True
            
        except Exception as e:
            logger.error(f"Fatal error in main execution: {e}")
            print(f"\n❌ Error: {e}")
            return False
    
    def _save_statistics(self):
        """Save run statistics to database"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get top source
                top_source = ""
                top_count = 0
                with self.db.get_connection() as conn2:
                    cursor2 = conn2.cursor()
                    cursor2.execute('''
                        SELECT source, COUNT(*) as count 
                        FROM jobs 
                        WHERE created_at >= datetime('now', '-1 day')
                        GROUP BY source 
                        ORDER BY count DESC 
                        LIMIT 1
                    ''')
                    result = cursor2.fetchone()
                    if result:
                        top_source, top_count = result
                
                cursor.execute('''
                    INSERT INTO statistics 
                    (date, total_jobs, new_jobs, total_sources, active_sources,
                     avg_match_score, top_source, top_source_jobs, execution_time)
                    VALUES (DATE('now'), ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self.stats.get('jobs_saved', 0),
                    self.stats.get('jobs_saved', 0),  # All are new in this run
                    self.stats['sources_attempted'],
                    self.stats['sources_successful'],
                    0,  # avg_match_score would need calculation
                    top_source,
                    top_count,
                    self.stats['execution_time']
                ))
        
        except Exception as e:
            logger.error(f"Error saving statistics: {e}")
    
    def _print_summary(self, excel_file: str = ""):
        """Print execution summary"""
        print("\n" + "="*80)
        print("📊 EXECUTION SUMMARY")
        print("="*80)
        
        print(f"\n⏱️  Duration: {format_duration(self.stats['execution_time'])}")
        print(f"📡 Sources: {self.stats['sources_attempted']} attempted, "
              f"{self.stats['sources_successful']} successful, "
              f"{self.stats['sources_failed']} failed")
        print(f"📥 Jobs: {self.stats['jobs_fetched']} fetched, "
              f"{self.stats['jobs_processed']} processed, "
              f"{self.stats['jobs_saved']} saved")
        
        if excel_file:
            print(f"\n📁 Excel File: {excel_file}")
            
            # Get Excel stats
            excel_stats = self.exporter.get_excel_stats()
            if 'total_rows' in excel_stats:
                print(f"   Total rows: {format_number(excel_stats['total_rows'])}")
            if 'new_jobs' in excel_stats:
                print(f"   New jobs: {format_number(excel_stats['new_jobs'])}")
        
        # Get database stats
        db_stats = self.db.get_statistics()
        print(f"\n💾 Database: {format_number(db_stats.get('total_jobs', 0))} total jobs")
        print(f"   Active sources: {db_stats.get('active_sources', 0)}")
        
        # Show top sources
        if 'top_sources' in db_stats:
            print(f"\n🏆 Top Sources (last 7 days):")
            for source, count in list(db_stats['top_sources'].items())[:5]:
                print(f"   {source:25} - {count:4} jobs")
        
        print("\n" + "="*80)
        print("✅ Job aggregation complete!")
        print("="*80)
    
    def run_interactive(self):
        """Run in interactive mode"""
        print("\n" + "="*80)
        print("🎯 JOB LEADS MASTER - INTERACTIVE MODE")
        print("="*80)
        
        while True:
            print("\nOptions:")
            print("  1. Run full aggregation")
            print("  2. Run with custom source limit")
            print("  3. Export to Excel only")
            print("  4. Show statistics")
            print("  5. Test single source")
            print("  6. Exit")
            
            try:
                choice = input("\nEnter choice (1-6): ").strip()
                
                if choice == '1':
                    print("\n🚀 Starting full aggregation...")
                    self.run()
                
                elif choice == '2':
                    try:
                        limit = int(input("How many sources? (1-109): "))
                        limit = max(1, min(limit, 109))
                        print(f"\n🚀 Starting aggregation with {limit} sources...")
                        self.run(max_sources=limit)
                    except ValueError:
                        print("Invalid number")
                
                elif choice == '3':
                    print("\n📊 Exporting to Excel...")
                    excel_file = self.exporter.export_new_jobs()
                    if excel_file:
                        print(f"✅ Exported to: {excel_file}")
                
                elif choice == '4':
                    print("\n📈 System Statistics:")
                    print("-" * 40)
                    stats = self.db.get_statistics()
                    for key, value in stats.items():
                        if isinstance(value, dict):
                            print(f"{key}:")
                            for k, v in value.items():
                                print(f"  {k}: {v}")
                        else:
                            print(f"{key}: {value}")
                
                elif choice == '5':
                    source_name = input("Source name to test: ").strip()
                    sources = self.source_manager.get_sources_for_fetching(109)
                    source = next((s for s in sources if s['name'] == source_name), None)
                    if source:
                        print(f"\n🔍 Testing {source_name}...")
                        result = self.fetcher.fetch_source(source)
                        print(f"Status: {result['status']}")
                        print(f"Jobs: {len(result.get('data', []))}")
                        if result['status'] == 'success':
                            for job in result['data'][:3]:
                                print(f"  - {job.get('title', '')[:50]}...")
                    else:
                        print(f"Source '{source_name}' not found")
                
                elif choice == '6':
                    print("\n👋 Goodbye!")
                    break
                
                else:
                    print("Invalid choice")
            
            except KeyboardInterrupt:
                print("\n\n👋 Interrupted by user")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")

def main():
    """Main entry point"""
    try:
        # Parse command line arguments
        import argparse
        parser = argparse.ArgumentParser(description='Job Leads Master v4.0')
        parser.add_argument('--sources', type=int, default=None,
                          help='Number of sources to fetch (default: all)')
        parser.add_argument('--interactive', action='store_true',
                          help='Run in interactive mode')
        parser.add_argument('--export-only', action='store_true',
                          help='Export to Excel only')
        
        args = parser.parse_args()
        
        # Create and run the aggregator
        aggregator = JobLeadsMaster()
        
        if args.interactive:
            aggregator.run_interactive()
        elif args.export_only:
            print("\n📊 Exporting to Excel...")
            excel_file = aggregator.exporter.export_new_jobs()
            if excel_file:
                print(f"✅ Exported to: {excel_file}")
        else:
            print(f"\n🚀 Starting automated aggregation...")
            aggregator.run(max_sources=args.sources)
    
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()