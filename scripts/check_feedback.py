"""Check feedback database status"""
import sqlite3

conn = sqlite3.connect('../database/feedback.db')
cursor = conn.cursor()

print("=" * 70)
print("📊 FEEDBACK DATABASE STATUS")
print("=" * 70)

# Check recent feedback
print("\n1. Recent Feedback Reports:")
print("-" * 70)
cursor.execute('SELECT url, feedback_type, timestamp FROM user_feedback ORDER BY timestamp DESC LIMIT 10')
rows = cursor.fetchall()
if rows:
    for row in rows:
        print(f"{row[2]} | {row[1]:15} | {row[0][:50]}")
else:
    print("No feedback reports yet")

# Check domain reputation
print("\n2. Domain Reputation (Top False Positives):")
print("-" * 70)
cursor.execute('''
    SELECT domain, false_positive_reports, total_checks, auto_whitelisted 
    FROM domain_reputation 
    ORDER BY false_positive_reports DESC 
    LIMIT 10
''')
rows = cursor.fetchall()
if rows:
    print(f"{'Domain':30} | FP Reports | Total | Auto-WL")
    print("-" * 70)
    for row in rows:
        auto = "YES" if row[3] else "NO"
        print(f"{row[0]:30} | {row[1]:10} | {row[2]:5} | {auto}")
else:
    print("No domain reputation data yet")

# Check auto-whitelist
print("\n3. Auto-Whitelisted Domains:")
print("-" * 70)
cursor.execute('SELECT domain, false_positive_reports FROM domain_reputation WHERE auto_whitelisted = 1')
rows = cursor.fetchall()
if rows:
    for row in rows:
        print(f"✓ {row[0]} (FP reports: {row[1]})")
else:
    print("No auto-whitelisted domains yet")

# Summary
print("\n4. Summary:")
print("-" * 70)
cursor.execute('SELECT COUNT(*) FROM predictions')
total_predictions = cursor.fetchone()[0]
cursor.execute('SELECT COUNT(*) FROM user_feedback')
total_feedback = cursor.fetchone()[0]
cursor.execute('SELECT COUNT(*) FROM domain_reputation WHERE auto_whitelisted = 1')
auto_whitelisted = cursor.fetchone()[0]

print(f"Total Predictions: {total_predictions}")
print(f"Total Feedback: {total_feedback}")
print(f"Auto-Whitelisted Domains: {auto_whitelisted}")

conn.close()
