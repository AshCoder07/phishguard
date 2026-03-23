"""
View PhishGuard Database - Interactive Database Viewer
Displays all tables, statistics, and recent records
"""

import sqlite3
import sys
from pathlib import Path
from datetime import datetime

def print_header(text):
    """Print formatted section header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)

def print_table(cursor, headers, data, max_rows=None):
    """Print data in table format"""
    if not data:
        print("  (No data)")
        return
    
    # Calculate column widths
    col_widths = [len(str(h)) for h in headers]
    for row in data[:max_rows] if max_rows else data:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(val)))
    
    # Print header
    header_line = "│ " + " │ ".join(str(h).ljust(w) for h, w in zip(headers, col_widths)) + " │"
    separator = "├" + "┼".join("─" * (w + 2) for w in col_widths) + "┤"
    top_line = "┌" + "┬".join("─" * (w + 2) for w in col_widths) + "┐"
    bottom_line = "└" + "┴".join("─" * (w + 2) for w in col_widths) + "┘"
    
    print(top_line)
    print(header_line)
    print(separator)
    
    # Print data rows
    display_data = data[:max_rows] if max_rows else data
    for row in display_data:
        row_line = "│ " + " │ ".join(str(val).ljust(w)[:w] for val, w in zip(row, col_widths)) + " │"
        print(row_line)
    
    print(bottom_line)
    
    if max_rows and len(data) > max_rows:
        print(f"  ... and {len(data) - max_rows} more rows")

def view_database(db_path='database/feedback.db', show_all=False):
    """View database contents with nice formatting"""
    
    # Check if database exists
    db_path = Path(db_path)
    if not db_path.exists():
        print(f"❌ Error: Database not found at {db_path}")
        print(f"   Looking in: {db_path.absolute()}")
        return
    
    print("\n" + "█"*70)
    print("█" + " "*68 + "█")
    print("█" + "  PhishGuard Database Viewer".center(68) + "█")
    print("█" + f"  Database: {db_path.name}".center(68) + "█")
    print("█" + " "*68 + "█")
    print("█"*70)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]
    
    print_header("DATABASE OVERVIEW")
    print(f"📊 Total Tables: {len(tables)}")
    print(f"📁 Location: {db_path.absolute()}")
    print(f"💾 Size: {db_path.stat().st_size / 1024:.2f} KB")
    print(f"🕐 Last Modified: {datetime.fromtimestamp(db_path.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Table statistics
    print_header("TABLE STATISTICS")
    stats_data = []
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        stats_data.append((table, count))
    
    print_table(cursor, ["Table Name", "Row Count"], stats_data)
    
    # Detailed view of each table
    for table in tables:
        print_header(f"TABLE: {table.upper()}")
        
        # Get column info
        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()
        col_names = [col[1] for col in columns]
        
        print(f"📋 Columns: {', '.join(col_names)}")
        
        # Get row count
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        row_count = cursor.fetchone()[0]
        print(f"📊 Total Rows: {row_count}")
        
        if row_count > 0:
            # Show recent records
            max_rows = None if show_all else 10
            cursor.execute(f"SELECT * FROM {table} ORDER BY ROWID DESC LIMIT {max_rows if max_rows else row_count}")
            rows = cursor.fetchall()
            
            print(f"\n🔍 {'All Records' if show_all else f'Recent {min(row_count, 10)} Records'}:")
            print_table(cursor, col_names, rows, max_rows=max_rows)
    
    # Views
    cursor.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")
    views = [row[0] for row in cursor.fetchall()]
    
    if views:
        print_header("DATABASE VIEWS")
        for view in views:
            print(f"\n📊 View: {view}")
            cursor.execute(f"SELECT * FROM {view} LIMIT 5")
            rows = cursor.fetchall()
            cursor.execute(f"PRAGMA table_info({view})")
            col_names = [col[1] for col in cursor.fetchall()]
            print_table(cursor, col_names, rows, max_rows=5)
    
    # Indexes
    cursor.execute("SELECT name, tbl_name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%' ORDER BY name")
    indexes = cursor.fetchall()
    
    if indexes:
        print_header("DATABASE INDEXES")
        print_table(cursor, ["Index Name", "Table"], indexes)
    
    # Summary statistics
    print_header("SUMMARY STATISTICS")
    
    # Predictions by result
    cursor.execute("""
        SELECT 
            CASE WHEN predicted_label = 1 THEN 'Phishing' ELSE 'Safe' END as result,
            COUNT(*) as count
        FROM predictions
        GROUP BY predicted_label
    """)
    pred_stats = cursor.fetchall()
    if pred_stats:
        print("\n🎯 Predictions by Result:")
        print_table(cursor, ["Result", "Count"], pred_stats)
    
    # Predictions by method
    cursor.execute("""
        SELECT method, COUNT(*) as count
        FROM predictions
        GROUP BY method
    """)
    method_stats = cursor.fetchall()
    if method_stats:
        print("\n🔧 Predictions by Method:")
        print_table(cursor, ["Method", "Count"], method_stats)
    
    # Feedback reports
    cursor.execute("""
        SELECT 
            feedback_type as type,
            COUNT(*) as count
        FROM user_feedback
        GROUP BY feedback_type
    """)
    feedback_stats = cursor.fetchall()
    if feedback_stats:
        print("\n💬 Feedback Reports:")
        print_table(cursor, ["Type", "Count"], feedback_stats)
    
    # Top domains
    cursor.execute("""
        SELECT domain, total_checks, false_positive_reports, reputation_score
        FROM domain_reputation
        ORDER BY total_checks DESC
        LIMIT 5
    """)
    top_domains = cursor.fetchall()
    if top_domains:
        print("\n🌐 Top Domains:")
        print_table(cursor, ["Domain", "Total Checks", "FP Reports", "Reputation"], top_domains)
    
    # Auto-whitelist
    try:
        cursor.execute("SELECT COUNT(*) FROM auto_whitelist")
        auto_whitelist_count = cursor.fetchone()[0]
        if auto_whitelist_count > 0:
            print(f"\n✅ Auto-Whitelisted Domains: {auto_whitelist_count}")
            cursor.execute("SELECT domain, reason FROM auto_whitelist")
            auto_whitelist = cursor.fetchall()
            print_table(cursor, ["Domain", "Reason"], auto_whitelist)
    except sqlite3.OperationalError:
        # Table doesn't exist yet
        pass
    
    # Training queue
    cursor.execute("SELECT COUNT(*) FROM training_queue WHERE used_in_training = 0")
    pending_training = cursor.fetchone()[0]
    if pending_training > 0:
        print(f"\n📚 Pending Training Samples: {pending_training}")
    
    conn.close()
    
    print("\n" + "█"*70)
    print("█" + " "*68 + "█")
    print("█" + "  ✅ Database View Complete".center(68) + "█")
    print("█" + " "*68 + "█")
    print("█"*70 + "\n")

def interactive_query(db_path='database/feedback.db'):
    """Interactive SQL query mode"""
    db_path = Path(db_path)
    if not db_path.exists():
        print(f"❌ Error: Database not found at {db_path}")
        return
    
    print("\n🔍 Interactive SQL Query Mode")
    print("=" * 70)
    print("Enter SQL queries (type 'exit' to quit, 'tables' to list tables)")
    print("=" * 70)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    while True:
        try:
            query = input("\nSQL> ").strip()
            
            if query.lower() == 'exit':
                break
            
            if query.lower() == 'tables':
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
                tables = cursor.fetchall()
                print("\n📋 Tables:")
                for table in tables:
                    print(f"  • {table[0]}")
                continue
            
            if not query:
                continue
            
            cursor.execute(query)
            
            if query.lower().startswith('select'):
                rows = cursor.fetchall()
                col_names = [description[0] for description in cursor.description]
                print_table(cursor, col_names, rows)
            else:
                conn.commit()
                print(f"✅ Query executed. Rows affected: {cursor.rowcount}")
        
        except Exception as e:
            print(f"❌ Error: {e}")
    
    conn.close()
    print("\n👋 Exiting interactive mode")

def main():
    """Main function with command-line arguments"""
    import argparse
    
    parser = argparse.ArgumentParser(description='View PhishGuard Database')
    parser.add_argument('-a', '--all', action='store_true', help='Show all records (not just recent 10)')
    parser.add_argument('-i', '--interactive', action='store_true', help='Interactive SQL query mode')
    parser.add_argument('-d', '--database', default='database/feedback.db', help='Database path')
    parser.add_argument('-t', '--table', help='Show only specific table')
    
    args = parser.parse_args()
    
    if args.interactive:
        interactive_query(args.database)
    elif args.table:
        # Show specific table
        db_path = Path(args.database)
        if not db_path.exists():
            print(f"❌ Error: Database not found at {db_path}")
            return
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print_header(f"TABLE: {args.table.upper()}")
        
        cursor.execute(f"SELECT * FROM {args.table}")
        rows = cursor.fetchall()
        col_names = [description[0] for description in cursor.description]
        
        print_table(cursor, col_names, rows, max_rows=None if args.all else 20)
        print(f"\nTotal rows: {len(rows)}")
        
        conn.close()
    else:
        view_database(args.database, show_all=args.all)

if __name__ == "__main__":
    main()
