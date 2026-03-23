"""
PhishGuard Configuration
Adjust these settings based on your use case
"""

# Detection thresholds
DETECTION_THRESHOLDS = {
    'strict': {
        'description': 'High sensitivity - catches more phishing but more false positives',
        'threshold': 0.5,  # Both models > 50% = phishing
        'use_case': 'Maximum protection for vulnerable users (elderly, non-tech-savvy)'
    },
    'balanced': {
        'description': 'Balanced - good accuracy with moderate false positives',
        'threshold': 0.7,  # Both models > 70% = phishing
        'use_case': 'General purpose, recommended for most users'
    },
    'conservative': {
        'description': 'Low sensitivity - fewer false positives but may miss some phishing',
        'threshold': 0.85,  # Both models > 85% = phishing
        'use_case': 'Technical users who can recognize phishing themselves'
    }
}

# Current active mode
ACTIVE_MODE = 'balanced'  # Change this to 'strict' or 'conservative'

# Get current threshold
CURRENT_THRESHOLD = DETECTION_THRESHOLDS[ACTIVE_MODE]['threshold']

# Whitelist settings
ENABLE_WHITELIST = True  # Set to False to disable whitelist
WHITELIST_AUTO_UPDATE = False  # Set to True to enable automatic whitelist updates

# Model settings
USE_GPU = True  # Set to False to force CPU inference
MAX_SEQUENCE_LENGTH = 256  # Increase to 512 for better accuracy (slower)

# API settings
ENABLE_CORS = True
DEBUG_MODE = True

# Logging
LOG_PREDICTIONS = True  # Log all predictions to file for analysis
LOG_FILE = 'predictions.log'
