"""
Simple Database Viewer for PhishGuard (Windows-compatible)
"""

import sqlite3
from pathlib import Path
from datetime import datetime

def view_database_simple():
    """Simple database viewer without fancy Unicode characters"""
    
    db_path = Path('database/feedback.db')
    if not db_path.exists():
        print(f"Error: Database not found at {db_path}")
        return
    
    print("\n" + "="*70)
    print("  PhishGu ard Database Viewer")
    print("  Database: feedback.db")
    print("="*70)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Database Overview
    print("\n=== DATABASE OVERVIEW ===")
    print(f"Location: {db_path.absolute()}")
    print(f"Size: {db_path.stat().st_size / 1024:.2f} KB")
    print(f"Last Modified: {datetime.fromtimestamp(db_path.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' and name != 'sqlite_sequence' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"\nTotal Tables: {len(tables)}")
    
    # Table Statistics
    print("\n=== TABLE STATISTICS ===")
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"  {table:30s}: {count:5d} rows")
    
    # Predictions Summary
    print("\n=== PREDICTIONS SUMMARY ===")
    cursor.execute("SELECT COUNT(*) FROM predictions WHERE predicted_label = 1")
    phishing_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM predictions WHERE predicted_label = 0")
    safe_count = cursor.fetchone()[0]
    print(f"  Phishing Detected: {phishing_count}")
    print(f"  Safe URLs:         {safe_count}")
    print(f"  Total Predictions: {phishing_count + safe_count}")
    
    # Method breakdown
    print("\n=== PREDICTION METHODS ===")
    cursor.execute("SELECT method, COUNT(*) FROM predictions GROUP BY method")
    for method, count in cursor.fetchall():
        print(f"  {method:20s}: {count} predictions")
    
    # Recent Predictions
    print("\n=== RECENT 5 PREDICTIONS ===")
    cursor.execute("SELECT url, predicted_label, method, timestamp FROM predictions ORDER BY id DESC LIMIT 5")
    for i, (url, label, method, timestamp) in enumerate(cursor.fetchall(), 1):
        label_text = "PHISHING" if label == 1 else "SAFE    "
        url_short = url[:50] + "..." if len(url) > 50 else url
        print(f"\n  {i}. [{label_text}] {url_short}")
        print(f"     Method: {method}, Time: {timestamp}")
    
    # Domain Reputation - Top 5
    print("\n=== TOP DOMAINS (by total checks) ===")
    cursor.execute("""
        SELECT domain, total_checks, phishing_predictions, legitimate_predictions, 
               false_positive_reports, reputation_score
        FROM domain_reputation
        ORDER BY total_checks DESC
        LIMIT 5
    """)
    for domain, total, phish, legit, fp, score in cursor.fetchall():
        print(f"\n  Domain: {domain}")
        print(f"    Total Checks: {total}, Phishing: {phish}, Legitimate: {legit}")
        print(f"    FP Reports: {fp}, Reputation Score: {score:.1f}")
    
    # User Feedback
    print("\n=== USER FEEDBACK ===")
    cursor.execute("SELECT COUNT(*) FROM user_feedback WHERE feedback_type = 'false_positive'")
    fp_feedback = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM user_feedback WHERE feedback_type = 'false_negative'")
    fn_feedback = cursor.fetchone()[0]
    print(f"  False Positive Reports: {fp_feedback}")
    print(f"  False Negative Reports: {fn_feedback}")
    print(f"  Total Feedback:         {fp_feedback + fn_feedback}")
    
    if fp_feedback + fn_feedback > 0:
        print("\n  Recent Feedback:")
        cursor.execute("SELECT url, feedback_type, timestamp FROM user_feedback ORDER BY id DESC LIMIT 3")
        for url, ftype, timestamp in cursor.fetchall():
            url_short = url[:45] + "..." if len(url) > 45 else url
            print(f"    - {ftype:15s}: {url_short}")
            print(f"      Reported: {timestamp}")
    
    # Training Queue
    cursor.execute("SELECT COUNT(*) FROM training_queue WHERE used_in_training = 0")
    pending = cursor.fetchone()[0]
    print(f"\n=== TRAINING QUEUE ===")
    print(f"  Pending Training Samples: {pending}")
    
    conn.close()
    
    print("\n" + "="*70)
    print("  Database view complete")
    print("="*70 + "\n")

if __name__ == "__main__":
    view_database_simple()
