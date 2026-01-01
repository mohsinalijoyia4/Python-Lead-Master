# exporter.py - Export to Excel (append to Master.xlsx)

import os
import json
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

from config import EXCEL_PATH, EXPORT_BATCH_SIZE
from database import DatabaseManager

logger = logging.getLogger(__name__)

class ExcelExporter:
    """Export jobs to Excel, appending to existing file"""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.excel_file = EXCEL_PATH
    
    def _ensure_excel_file(self):
        """Create Excel file if it doesn't exist"""
        if not os.path.exists(self.excel_file):
            # Create empty DataFrame with all columns
            columns = [
                'ID', 'Title', 'Company', 'Location', 'Description',
                'Job Type', 'Category', 'Source', 'Job URL',
                'Salary Min', 'Salary Max', 'Currency',
                'Posted Date', 'Remote Level', 'Experience Level',
                'Skills', 'Match Score', 'Tags', 'Is New',
                'Created At', 'Updated At'
            ]
            
            df = pd.DataFrame(columns=columns)
            with pd.ExcelWriter(self.excel_file, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='All Jobs', index=False)
            logger.info(f"Created new Excel file: {self.excel_file}")
    
    def export_new_jobs(self, limit: int = 1000) -> str:
        """Export new jobs to Excel"""
        self._ensure_excel_file()
        
        try:
            # Get new jobs from database
            with self.db.get_connection() as conn:
                query = '''
                    SELECT * FROM jobs 
                    WHERE is_new = 1 
                    ORDER BY posted_date DESC, match_score DESC
                    LIMIT ?
                '''
                df = pd.read_sql_query(query, conn, params=(limit,))
            
            if df.empty:
                logger.info("No new jobs to export")
                return ""
            
            logger.info(f"Exporting {len(df)} new jobs to Excel")
            
            # Process columns
            df['Posted Date'] = pd.to_datetime(df['posted_date'])
            df['Created At'] = pd.to_datetime(df['created_at'])
            df['Updated At'] = pd.to_datetime(df['updated_at'])
            
            # Convert JSON strings
            if 'skills' in df.columns:
                df['Skills'] = df['skills'].apply(lambda x: ', '.join(json.loads(x)) if x else '')
            if 'tags' in df.columns:
                df['Tags'] = df['tags'].apply(lambda x: ', '.join(json.loads(x)) if x else '')
            
            # Prepare export DataFrame
            export_df = df[[
                'id', 'title', 'company', 'location', 'description',
                'job_type', 'category', 'source', 'job_url',
                'salary_min', 'salary_max', 'currency',
                'posted_date', 'remote_level', 'experience_level',
                'skills', 'match_score', 'tags', 'is_new',
                'created_at', 'updated_at'
            ]].copy()
            
            export_df.columns = [
                'ID', 'Title', 'Company', 'Location', 'Description',
                'Job Type', 'Category', 'Source', 'Job URL',
                'Salary Min', 'Salary Max', 'Currency',
                'Posted Date', 'Remote Level', 'Experience Level',
                'Skills', 'Match Score', 'Tags', 'Is New',
                'Created At', 'Updated At'
            ]
            
            # Try to read existing file
            try:
                existing_df = pd.read_excel(self.excel_file, sheet_name='All Jobs')
                
                # Remove duplicates based on job URL
                combined_df = pd.concat([existing_df, export_df], ignore_index=True)
                combined_df = combined_df.drop_duplicates(
                    subset=['Job URL', 'Title', 'Company'], 
                    keep='last'
                )
            except Exception as e:
                logger.warning(f"Could not read existing Excel file: {e}")
                combined_df = export_df
            
            # Save to Excel with multiple sheets
            with pd.ExcelWriter(self.excel_file, engine='openpyxl') as writer:
                # All jobs sheet
                combined_df.to_excel(writer, sheet_name='All Jobs', index=False)
                
                # New jobs sheet (only new ones)
                new_jobs_df = combined_df[combined_df['Is New'] == 1]
                if not new_jobs_df.empty:
                    new_jobs_df.to_excel(writer, sheet_name='New Jobs', index=False)
                
                # High match jobs
                high_match_df = combined_df[combined_df['Match Score'] >= 80]
                if not high_match_df.empty:
                    high_match_df.to_excel(writer, sheet_name='High Match', index=False)
                
                # Remote jobs
                remote_df = combined_df[combined_df['Remote Level'].str.contains('remote', case=False, na=False)]
                if not remote_df.empty:
                    remote_df.to_excel(writer, sheet_name='Remote Jobs', index=False)
                
                # By source sheets
                for source in combined_df['Source'].unique():
                    if pd.notna(source):
                        source_df = combined_df[combined_df['Source'] == source]
                        if len(source_df) > 10:  # Only create sheet if enough jobs
                            sheet_name = str(source)[:25]  # Limit sheet name
                            source_df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Mark jobs as exported
            job_ids = df['id'].tolist()
            if job_ids:
                placeholders = ','.join(['?'] * len(job_ids))
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(f'''
                        UPDATE jobs SET is_new = 0 
                        WHERE id IN ({placeholders})
                    ''', job_ids)
            
            logger.info(f"✅ Exported {len(export_df)} jobs to {self.excel_file}")
            return self.excel_file
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return ""
    
    def get_excel_stats(self) -> Dict[str, Any]:
        """Get statistics about Excel file"""
        try:
            if not os.path.exists(self.excel_file):
                return {'error': 'File does not exist'}
            
            # Read Excel file
            excel_stats = {}
            
            # Get sheet names
            xl = pd.ExcelFile(self.excel_file)
            excel_stats['sheets'] = xl.sheet_names
            
            # Get stats for main sheet
            df = pd.read_excel(self.excel_file, sheet_name='All Jobs')
            excel_stats['total_rows'] = len(df)
            excel_stats['new_jobs'] = len(df[df['Is New'] == 1]) if 'Is New' in df.columns else 0
            excel_stats['last_updated'] = datetime.fromtimestamp(os.path.getmtime(self.excel_file)).isoformat()
            
            return excel_stats
            
        except Exception as e:
            return {'error': str(e)}