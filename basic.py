# save as test_setup.py
import sqlite3
import os

def setup_database():
    """Clean setup of database"""
    db_path = "job_leads_master.db"
    
    # Remove existing database
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Removed old database: {db_path}")
    
    # Import and initialize database
    from database import DatabaseManager
    db = DatabaseManager()
    
    # Test the database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print(f"Tables created: {[t[0] for t in tables]}")
    
    # Check columns in sources table
    cursor.execute("PRAGMA table_info(sources)")
    columns = cursor.fetchall()
    print("\nSources table columns:")
    for col in columns:
        print(f"  {col[1]} ({col[2]})")
    
    conn.close()
    print("\n✅ Database setup complete!")

if __name__ == "__main__":
    setup_database()