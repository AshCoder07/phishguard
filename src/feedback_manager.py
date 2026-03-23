"""
Dynamic Learning Manager
Handles user feedback, domain reputation tracking, and model updates
"""

import sqlite3
from datetime import datetime, timedelta
from urllib.parse import urlparse
from typing import Dict, List, Optional
import json

class FeedbackManager:
    """Manages user feedback and dynamic learning."""
    
    def __init__(self, db_path='database/feedback.db'):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """Initialize database from schema file."""
        conn = sqlite3.connect(self.db_path)
        try:
            with open('database/feedback.db.sql', 'r') as f:
                conn.executescript(f.read())
            conn.commit()
        except FileNotFoundError:
            print("Warning: database/feedback.db.sql not found. Creating basic schema...")
            self._create_basic_schema(conn)
        finally:
            conn.close()
    
    def _create_basic_schema(self, conn):
        """Create basic schema if SQL file not found."""
        conn.execute('''CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            predicted_label INTEGER NOT NULL,
            dl_score REAL,
            gb_score REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
        
        conn.execute('''CREATE TABLE IF NOT EXISTS user_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            feedback_type TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
        
        conn.execute('''CREATE TABLE IF NOT EXISTS domain_reputation (
            domain TEXT PRIMARY KEY,
            total_checks INTEGER DEFAULT 0,
            false_positive_reports INTEGER DEFAULT 0,
            reputation_score REAL DEFAULT 50.0,
            auto_whitelisted BOOLEAN DEFAULT 0
        )''')
        conn.commit()
    
    def log_prediction(self, url: str, prediction: Dict, user_ip: str = None) -> int:
        """Log a prediction to database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO predictions (url, predicted_label, dl_score, gb_score, 
                                     combined_score, method, user_ip)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            url,
            1 if prediction.get('is_phishing', False) else 0,
            prediction.get('dl_score', 0),
            prediction.get('gb_score', 0),
            prediction.get('phishing_probability', 0),
            prediction.get('method', 'unknown'),
            user_ip
        ))
        
        prediction_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # Update domain reputation
        self._update_domain_reputation(url, prediction)
        
        return prediction_id
    
    def report_feedback(self, url: str, feedback_type: str, 
                        user_comment: str = None, user_ip: str = None) -> Dict:
        """
        Record user feedback.
        
        Args:
            url: The URL that was checked
            feedback_type: 'false_positive', 'false_negative', or 'correct'
            user_comment: Optional comment from user
            user_ip: User's IP address
        
        Returns:
            dict with feedback status and any actions taken
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Insert feedback
        cursor.execute('''
            INSERT INTO user_feedback (url, feedback_type, user_comment, user_ip)
            VALUES (?, ?, ?, ?)
        ''', (url, feedback_type, user_comment, user_ip))
        
        conn.commit()
        
        # Check if we should take automatic action
        domain = self._extract_domain(url)
        actions = []
        
        if feedback_type == 'false_positive':
            # Update domain reputation
            cursor.execute('''
                UPDATE domain_reputation 
                SET false_positive_reports = false_positive_reports + 1,
                    last_updated = CURRENT_TIMESTAMP
                WHERE domain = ?
            ''', (domain,))
            
            # Check if domain should be auto-whitelisted
            cursor.execute('''
                SELECT false_positive_reports, total_checks 
                FROM domain_reputation 
                WHERE domain = ?
            ''', (domain,))
            
            row = cursor.fetchone()
            if row:
                fp_reports, total_checks = row
                
                # Auto-whitelist if: 5+ reports AND >80% false positive rate
                if fp_reports >= 5 and total_checks > 0:
                    fp_rate = fp_reports / total_checks
                    if fp_rate > 0.8:
                        cursor.execute('''
                            UPDATE domain_reputation 
                            SET auto_whitelisted = 1,
                                reputation_score = 95.0
                            WHERE domain = ?
                        ''', (domain,))
                        actions.append(f'auto_whitelisted:{domain}')
                        
                        # Add to training queue as legitimate
                        cursor.execute('''
                            INSERT INTO training_queue (url, true_label, source, confidence)
                            VALUES (?, 0, 'user_feedback', ?)
                        ''', (url, fp_rate))
                        actions.append(f'added_to_training_queue')
        
        elif feedback_type == 'false_negative':
            # Add to training queue as phishing
            cursor.execute('''
                INSERT INTO training_queue (url, true_label, source, confidence)
                VALUES (?, 1, 'user_feedback', 1.0)
            ''', (url,))
            actions.append('added_to_training_queue')
        
        conn.commit()
        conn.close()
        
        return {
            'status': 'recorded',
            'feedback_type': feedback_type,
            'actions': actions,
            'message': f'Thank you! Your feedback helps improve PhishGuard.'
        }
    
    def get_domain_reputation(self, url: str) -> Dict:
        """Get reputation score for a domain."""
        domain = self._extract_domain(url)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT reputation_score, auto_whitelisted, total_checks,
                   false_positive_reports, first_seen
            FROM domain_reputation
            WHERE domain = ?
        ''', (domain,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                'domain': domain,
                'reputation_score': row[0],
                'auto_whitelisted': bool(row[1]),
                'total_checks': row[2],
                'false_positive_reports': row[3],
                'first_seen': row[4]
            }
        else:
            return {
                'domain': domain,
                'reputation_score': 50.0,  # Neutral for new domains
                'auto_whitelisted': False,
                'total_checks': 0
            }
    
    def get_auto_whitelist(self) -> List[str]:
        """Get all auto-whitelisted domains."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT domain FROM domain_reputation
            WHERE auto_whitelisted = 1
            ORDER BY reputation_score DESC
        ''')
        
        domains = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        return domains
    
    def get_training_queue(self, limit: int = 1000) -> List[Dict]:
        """Get URLs queued for retraining."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, url, true_label, source, confidence, added_timestamp
            FROM training_queue
            WHERE used_in_training = 0
            ORDER BY confidence DESC, added_timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        queue = []
        for row in cursor.fetchall():
            queue.append({
                'id': row[0],
                'url': row[1],
                'label': row[2],
                'source': row[3],
                'confidence': row[4],
                'timestamp': row[5]
            })
        
        conn.close()
        return queue
    
    def mark_training_data_used(self, ids: List[int]):
        """Mark training queue items as used."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        placeholders = ','.join('?' * len(ids))
        cursor.execute(f'''
            UPDATE training_queue
            SET used_in_training = 1
            WHERE id IN ({placeholders})
        ''', ids)
        
        conn.commit()
        conn.close()
    
    def get_feedback_stats(self, days: int = 7) -> Dict:
        """Get feedback statistics for the last N days."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        since_date = datetime.now() - timedelta(days=days)
        
        cursor.execute('''
            SELECT feedback_type, COUNT(*)
            FROM user_feedback
            WHERE timestamp >= ?
            GROUP BY feedback_type
        ''', (since_date.isoformat(),))
        
        stats = {}
        for row in cursor.fetchall():
            stats[row[0]] = row[1]
        
        # Get total predictions
        cursor.execute('''
            SELECT COUNT(*) FROM predictions
            WHERE timestamp >= ?
        ''', (since_date.isoformat(),))
        
        total_predictions = cursor.fetchone()[0]
        
        # Get training queue size
        cursor.execute('SELECT COUNT(*) FROM training_queue WHERE used_in_training = 0')
        queue_size = cursor.fetchone()[0]
        
        # Get auto-whitelisted domains count
        cursor.execute('SELECT COUNT(*) FROM domain_reputation WHERE auto_whitelisted = 1')
        auto_whitelist_size = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'period_days': days,
            'total_predictions': total_predictions,
            'feedback_counts': stats,
            'training_queue_size': queue_size,
            'auto_whitelisted_domains': auto_whitelist_size,
            'feedback_rate': sum(stats.values()) / max(total_predictions, 1)
        }
    
    def _update_domain_reputation(self, url: str, prediction: Dict):
        """Update or create domain reputation entry."""
        domain = self._extract_domain(url)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Insert or update domain reputation
        cursor.execute('''
            INSERT INTO domain_reputation (domain, total_checks, 
                phishing_predictions, legitimate_predictions)
            VALUES (?, 1, ?, ?)
            ON CONFLICT(domain) DO UPDATE SET
                total_checks = total_checks + 1,
                phishing_predictions = phishing_predictions + ?,
                legitimate_predictions = legitimate_predictions + ?,
                last_updated = CURRENT_TIMESTAMP
        ''', (
            domain,
            1 if prediction.get('is_phishing', False) else 0,
            0 if prediction.get('is_phishing', False) else 1,
            1 if prediction.get('is_phishing', False) else 0,
            0 if prediction.get('is_phishing', False) else 1
        ))
        
        # Recalculate reputation score
        cursor.execute('''
            SELECT total_checks, phishing_predictions, false_positive_reports
            FROM domain_reputation WHERE domain = ?
        ''', (domain,))
        
        row = cursor.fetchone()
        if row:
            total, phishing, fp_reports = row
            
            # Reputation score: 0-100 scale
            # High phishing rate = low score
            # High false positive reports = high score (legitimate)
            phishing_rate = phishing / max(total, 1)
            fp_rate = fp_reports / max(total, 1)
            
            # Score calculation
            reputation_score = 50.0  # Neutral baseline
            reputation_score -= (phishing_rate * 50)  # Penalize phishing predictions
            reputation_score += (fp_rate * 30)  # Reward false positive reports
            reputation_score = max(0, min(100, reputation_score))  # Clamp to 0-100
            
            cursor.execute('''
                UPDATE domain_reputation
                SET reputation_score = ?
                WHERE domain = ?
            ''', (reputation_score, domain))
        
        conn.commit()
        conn.close()
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        try:
            parsed = urlparse(url.lower())
            domain = parsed.netloc or parsed.path.split('/')[0]
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except:
            return url.lower()


if __name__ == '__main__':
    # Demo usage
    print("🛡️  PhishGuard Dynamic Learning Demo\n")
    
    manager = FeedbackManager()
    
    # Simulate some predictions and feedback
    print("1. Simulating predictions...")
    test_urls = [
        ('https://www.example-phishing.tk', {'is_phishing': True, 'dl_score': 0.95, 'gb_score': 0.98}),
        ('https://www.legitimate-site.com', {'is_phishing': True, 'dl_score': 0.92, 'gb_score': 0.88}),
        ('https://www.legitimate-site.com', {'is_phishing': True, 'dl_score': 0.91, 'gb_score': 0.89}),
    ]
    
    for url, prediction in test_urls:
        manager.log_prediction(url, prediction, user_ip='127.0.0.1')
        print(f"   Logged: {url}")
    
    print("\n2. Simulating user feedback (false positive)...")
    for i in range(5):
        result = manager.report_feedback(
            'https://www.legitimate-site.com',
            'false_positive',
            user_comment='This is a legitimate site!',
            user_ip=f'192.168.1.{i}'
        )
        print(f"   Report {i+1}: {result['actions']}")
    
    print("\n3. Checking domain reputation...")
    reputation = manager.get_domain_reputation('https://www.legitimate-site.com')
    print(f"   Domain: {reputation['domain']}")
    print(f"   Reputation Score: {reputation['reputation_score']:.1f}/100")
    print(f"   Auto-whitelisted: {reputation['auto_whitelisted']}")
    print(f"   Total Checks: {reputation['total_checks']}")
    print(f"   False Positive Reports: {reputation['false_positive_reports']}")
    
    print("\n4. Getting training queue...")
    queue = manager.get_training_queue(limit=10)
    print(f"   {len(queue)} URLs ready for retraining")
    for item in queue:
        label = 'PHISHING' if item['label'] == 1 else 'LEGITIMATE'
        print(f"   - {item['url'][:50]}... [{label}] (confidence: {item['confidence']:.2f})")
    
    print("\n5. Getting auto-whitelisted domains...")
    auto_whitelist = manager.get_auto_whitelist()
    print(f"   {len(auto_whitelist)} domains auto-whitelisted:")
    for domain in auto_whitelist:
        print(f"   - {domain}")
    
    print("\n6. Feedback statistics (last 7 days)...")
    stats = manager.get_feedback_stats(days=7)
    print(f"   Total Predictions: {stats['total_predictions']}")
    print(f"   Feedback Counts: {stats['feedback_counts']}")
    print(f"   Training Queue: {stats['training_queue_size']} URLs")
    print(f"   Auto-Whitelisted: {stats['auto_whitelisted_domains']} domains")
    print(f"   Feedback Rate: {stats['feedback_rate']*100:.1f}%")
    
    print("\n✅ Dynamic learning system ready!")
