"""
PhishGuard Web Application - Flask Backend
Hybrid model combining DistilBERT + Gradient Boosting
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import torch
from transformers import DistilBertTokenizer
import joblib
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from train_distilbert import PhishGuardDistilBERT
from baseline_models import URLFeatureExtractor
from whitelist import is_whitelisted
from feedback_manager import FeedbackManager

# Import config from root
sys.path.insert(0, os.path.dirname(__file__))
from config import CURRENT_THRESHOLD, ACTIVE_MODE, ENABLE_WHITELIST

app = Flask(__name__)
CORS(app)

# Initialize feedback manager for dynamic learning
feedback_manager = FeedbackManager()

# Global models
dl_model = None
gb_model = None
tokenizer = None
feature_extractor = None
device = None

def load_models():
    """Load both models once at startup."""
    global dl_model, gb_model, tokenizer, feature_extractor, device
    
    print("🔧 Loading PhishGuard HYBRID model...")
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    
    # Load DistilBERT
    tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
    dl_model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
    checkpoint = torch.load('models/phishguard_distilbert_best.pt', map_location=device)
    dl_model.load_state_dict(checkpoint['model_state_dict'])
    dl_model.to(device)
    dl_model.eval()
    
    # Load Gradient Boosting
    gb_model = joblib.load('models/gradient_boosting.pkl')
    feature_extractor = URLFeatureExtractor()
    
    print(f"✅ Hybrid model loaded on {device}!")

def predict_url(url, user_ip=None):
    """Predict using hybrid approach with whitelist check and dynamic learning."""
    # 1. Check static whitelist first (bypass models for known legitimate domains)
    if ENABLE_WHITELIST and is_whitelisted(url):
        result = {
            'url': url,
            'is_phishing': False,
            'confidence': 1.0,
            'phishing_probability': 0.0,
            'legitimate_probability': 1.0,
            'dl_score': 0.0,
            'gb_score': 0.0,
            'method': 'static_whitelist'
        }
        # Log prediction
        feedback_manager.log_prediction(url, result, user_ip)
        return result
    
    # 2. Check auto-whitelist from dynamic learning
    auto_whitelist = feedback_manager.get_auto_whitelist()
    domain = url.split('//')[-1].split('/')[0].replace('www.', '')
    if domain in auto_whitelist:
        result = {
            'url': url,
            'is_phishing': False,
            'confidence': 1.0,
            'phishing_probability': 0.0,
            'legitimate_probability': 1.0,
            'dl_score': 0.0,
            'gb_score': 0.0,
            'method': 'auto_whitelist'
        }
        # Log prediction
        feedback_manager.log_prediction(url, result, user_ip)
        return result
    
    # 3. Use hybrid model prediction
    # DistilBERT prediction
    encoding = tokenizer.encode_plus(
        url,
        add_special_tokens=True,
        max_length=256,
        padding='max_length',
        truncation=True,
        return_attention_mask=True,
        return_tensors='pt'
    )
    
    input_ids = encoding['input_ids'].to(device)
    attention_mask = encoding['attention_mask'].to(device)
    
    with torch.no_grad():
        logits = dl_model(input_ids, attention_mask)
        probabilities = torch.softmax(logits, dim=1)
        dl_phishing_prob = float(probabilities[0][1].item())
    
    # Gradient Boosting prediction
    features_dict = feature_extractor.extract_features(url)
    features = list(features_dict.values())
    gb_proba = gb_model.predict_proba([features])[0]
    gb_phishing_prob = float(gb_proba[1])
    
    # Voting strategy: Both must exceed threshold for phishing detection
    # Threshold is configurable in config.py (0.5=strict, 0.7=balanced, 0.85=conservative)
    is_phishing = (dl_phishing_prob > CURRENT_THRESHOLD) and (gb_phishing_prob > CURRENT_THRESHOLD)
    combined_prob = (dl_phishing_prob + gb_phishing_prob) / 2
    
    if is_phishing:
        confidence = min(dl_phishing_prob, gb_phishing_prob)
    else:
        confidence = max(1 - dl_phishing_prob, 1 - gb_phishing_prob)
    
    result = {
        'url': url,
        'is_phishing': bool(is_phishing),
        'confidence': float(confidence),
        'phishing_probability': float(combined_prob),
        'legitimate_probability': float(1 - combined_prob),
        'dl_score': float(dl_phishing_prob),
        'gb_score': float(gb_phishing_prob),
        'method': 'hybrid_voting'
    }
    
    # Log prediction for dynamic learning
    feedback_manager.log_prediction(url, result, user_ip)
    
    return result

@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')

@app.route('/api/predict', methods=['POST'])
def api_predict():
    """API endpoint for URL prediction."""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        # Get user IP for logging
        user_ip = request.remote_addr
        
        # Get prediction (now logs to database)
        result = predict_url(url, user_ip=user_ip)
        
        # Add domain reputation info
        reputation = feedback_manager.get_domain_reputation(url)
        result['reputation'] = reputation
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'model_type': 'hybrid',
        'detection_mode': ACTIVE_MODE,
        'threshold': CURRENT_THRESHOLD,
        'whitelist_enabled': ENABLE_WHITELIST,
        'dl_model_loaded': dl_model is not None,
        'gb_model_loaded': gb_model is not None,
        'device': str(device)
    })

@app.route('/api/stats', methods=['GET'])
def stats():
    """Get model statistics."""
    # Get dynamic learning stats
    feedback_stats = feedback_manager.get_feedback_stats(days=7)
    
    return jsonify({
        'model_name': 'PhishGuard Hybrid (DistilBERT + GB)',
        'accuracy': '99.5%+ (Estimated)',
        'parameters': '66M (DistilBERT)',
        'inference_time': '<100ms',
        'detection_mode': ACTIVE_MODE.capitalize(),
        'threshold': f'{CURRENT_THRESHOLD*100}%',
        'strategy': f'Voting (both models > {CURRENT_THRESHOLD*100}%)',
        'baselines': {
            'Random Forest': '98.31%',
            'Gradient Boosting': '98.35%',
            'DistilBERT': '99.33%'
        },
        'dynamic_learning': {
            'total_predictions_7d': feedback_stats['total_predictions'],
            'training_queue_size': feedback_stats['training_queue_size'],
            'auto_whitelisted_domains': feedback_stats['auto_whitelisted_domains'],
            'feedback_rate': f"{feedback_stats['feedback_rate']*100:.1f}%"
        }
    })

@app.route('/api/feedback', methods=['POST'])
def api_feedback():
    """Report false positive or false negative."""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        feedback_type = data.get('type', '').strip()  # 'false_positive' or 'false_negative'
        comment = data.get('comment', '').strip()
        
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        if feedback_type not in ['false_positive', 'false_negative', 'correct']:
            return jsonify({'error': 'Invalid feedback type'}), 400
        
        user_ip = request.remote_addr
        
        # Record feedback
        result = feedback_manager.report_feedback(url, feedback_type, comment, user_ip)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reputation/<path:url>', methods=['GET'])
def api_reputation(url):
    """Get domain reputation for a URL."""
    try:
        reputation = feedback_manager.get_domain_reputation(url)
        return jsonify(reputation)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/feedback-stats', methods=['GET'])
def api_feedback_stats():
    """Get feedback statistics."""
    try:
        days = request.args.get('days', 7, type=int)
        stats = feedback_manager.get_feedback_stats(days=days)
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/training-queue', methods=['GET'])
def api_training_queue():
    """Get URLs queued for retraining (admin endpoint)."""
    try:
        limit = request.args.get('limit', 100, type=int)
        queue = feedback_manager.get_training_queue(limit=limit)
        return jsonify({
            'count': len(queue),
            'queue': queue
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auto-whitelist', methods=['GET'])
def api_auto_whitelist():
    """Get auto-whitelisted domains."""
    try:
        domains = feedback_manager.get_auto_whitelist()
        return jsonify({
            'count': len(domains),
            'domains': domains
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Load models before starting server
    load_models()
    
    print("\n" + "="*70)
    print("🛡️  PhishGuard HYBRID Web Application")
    print("="*70)
    print("🧠 Model: DistilBERT + Gradient Boosting (Voting)")
    print("🚀 Starting server...")
    print("📍 Open your browser to: http://localhost:5000")
    print("="*70 + "\n")
    
    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
