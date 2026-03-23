-- Database schema for user feedback and dynamic learning
-- Run this to create the SQLite database: sqlite3 feedback.db < feedback.db.sql

CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    predicted_label INTEGER NOT NULL,  -- 0=legitimate, 1=phishing
    dl_score REAL NOT NULL,
    gb_score REAL NOT NULL,
    combined_score REAL NOT NULL,
    method TEXT NOT NULL,  -- 'whitelist', 'hybrid_voting', 'model'
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    user_ip TEXT,
    user_agent TEXT
);

CREATE TABLE IF NOT EXISTS user_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    prediction_id INTEGER,
    feedback_type TEXT NOT NULL,  -- 'false_positive', 'false_negative', 'correct'
    user_comment TEXT,
    user_ip TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prediction_id) REFERENCES predictions(id)
);

CREATE TABLE IF NOT EXISTS domain_reputation (
    domain TEXT PRIMARY KEY,
    total_checks INTEGER DEFAULT 0,
    phishing_predictions INTEGER DEFAULT 0,
    legitimate_predictions INTEGER DEFAULT 0,
    false_positive_reports INTEGER DEFAULT 0,
    false_negative_reports INTEGER DEFAULT 0,
    reputation_score REAL DEFAULT 50.0,  -- 0-100 scale
    auto_whitelisted BOOLEAN DEFAULT 0,
    first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS training_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    true_label INTEGER NOT NULL,  -- 0=legitimate, 1=phishing
    source TEXT NOT NULL,  -- 'user_feedback', 'phishtank_api', 'manual'
    confidence REAL DEFAULT 1.0,
    added_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    used_in_training BOOLEAN DEFAULT 0
);

CREATE TABLE IF NOT EXISTS model_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL UNIQUE,
    model_path TEXT NOT NULL,
    training_samples INTEGER NOT NULL,
    validation_accuracy REAL,
    false_positive_rate REAL,
    false_negative_rate REAL,
    deployed BOOLEAN DEFAULT 0,
    trained_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_predictions_url ON predictions(url);
CREATE INDEX IF NOT EXISTS idx_predictions_timestamp ON predictions(timestamp);
CREATE INDEX IF NOT EXISTS idx_feedback_url ON user_feedback(url);
CREATE INDEX IF NOT EXISTS idx_feedback_timestamp ON user_feedback(timestamp);
CREATE INDEX IF NOT EXISTS idx_domain_reputation_score ON domain_reputation(reputation_score);
CREATE INDEX IF NOT EXISTS idx_training_queue_used ON training_queue(used_in_training);

-- Views for analytics
CREATE VIEW IF NOT EXISTS feedback_summary AS
SELECT 
    DATE(timestamp) as date,
    feedback_type,
    COUNT(*) as count
FROM user_feedback
GROUP BY DATE(timestamp), feedback_type;

CREATE VIEW IF NOT EXISTS domain_stats AS
SELECT 
    domain,
    total_checks,
    ROUND(100.0 * phishing_predictions / total_checks, 2) as phishing_rate,
    false_positive_reports,
    reputation_score,
    auto_whitelisted
FROM domain_reputation
WHERE total_checks > 0
ORDER BY total_checks DESC;
