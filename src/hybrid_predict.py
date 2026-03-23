"""
PhishGuard Hybrid Predictor
Combines DistilBERT (99.33%) + Gradient Boosting (98.35%) for better accuracy
Reduces false positives on popular legitimate sites
"""

import torch
from transformers import DistilBertTokenizer
import pickle
import sys
import os
sys.path.append('src')
from train_distilbert import PhishGuardDistilBERT
from baseline_models import URLFeatureExtractor
from whitelist import is_whitelisted

class HybridPredictor:
    """Combines deep learning + traditional ML for robust predictions."""
    
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Load DistilBERT
        print("🔧 Loading DistilBERT...")
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        self.dl_model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        checkpoint = torch.load('models/phishguard_distilbert_best.pt', map_location=self.device)
        self.dl_model.load_state_dict(checkpoint['model_state_dict'])
        self.dl_model.to(self.device)
        self.dl_model.eval()
        
        # Load Gradient Boosting
        print("🔧 Loading Gradient Boosting...")
        with open('models/gradient_boosting.pkl', 'rb') as f:
            self.gb_model = pickle.load(f)
        self.feature_extractor = URLFeatureExtractor()
        
        print("✅ Hybrid model ready!\n")
    
    def predict_distilbert(self, url):
        """Get DistilBERT prediction."""
        encoding = self.tokenizer.encode_plus(
            url,
            add_special_tokens=True,
            max_length=256,
            padding='max_length',
            truncation=True,
            return_attention_mask=True,
            return_tensors='pt'
        )
        
        input_ids = encoding['input_ids'].to(self.device)
        attention_mask = encoding['attention_mask'].to(self.device)
        
        with torch.no_grad():
            logits = self.dl_model(input_ids, attention_mask)
            probabilities = torch.softmax(logits, dim=1)
        
        return float(probabilities[0][1].item())  # Phishing probability
    
    def predict_gradient_boosting(self, url):
        """Get Gradient Boosting prediction."""
        features_dict = self.feature_extractor.extract_features(url)
        # Convert dict to list of values in correct order
        features = list(features_dict.values())
        proba = self.gb_model.predict_proba([features])[0]
        return float(proba[1])  # Phishing probability
    
    def predict(self, url, strategy='voting'):
        """
        Predict using hybrid approach with whitelist check.
        
        Strategies:
        - 'voting': Both models must agree (reduces false positives)
        - 'average': Average of both predictions
        - 'max': Maximum prediction (more conservative)
        """
        # 1. Check whitelist first (bypass models for known legitimate domains)
        if is_whitelisted(url):
            return {
                'url': url,
                'is_phishing': False,
                'confidence': 1.0,
                'combined_prob': 0.0,
                'phishing_probability': 0.0,
                'legitimate_probability': 1.0,
                'dl_prob': 0.0,
                'gb_prob': 0.0,
                'distilbert_prediction': 0.0,
                'gradient_boosting_prediction': 0.0,
                'strategy': 'whitelist'
            }
        
        # 2. If not whitelisted, use hybrid models
        dl_prob = self.predict_distilbert(url)
        gb_prob = self.predict_gradient_boosting(url)
        
        if strategy == 'voting':
            # Both models must predict phishing (>0.7) for positive classification
            # This reduces false positives significantly
            is_phishing = (dl_prob > 0.7) and (gb_prob > 0.7)
            confidence = min(dl_prob, gb_prob) if is_phishing else max(1-dl_prob, 1-gb_prob)
            combined_prob = (dl_prob + gb_prob) / 2
        
        elif strategy == 'average':
            combined_prob = (dl_prob + gb_prob) / 2
            is_phishing = combined_prob > 0.7
            confidence = combined_prob if is_phishing else (1 - combined_prob)
        
        elif strategy == 'max':
            combined_prob = max(dl_prob, gb_prob)
            is_phishing = combined_prob > 0.7
            confidence = combined_prob if is_phishing else (1 - combined_prob)
        
        return {
            'url': url,
            'is_phishing': bool(is_phishing),
            'confidence': float(confidence),
            'phishing_probability': float(combined_prob),
            'legitimate_probability': float(1 - combined_prob),
            'distilbert_prediction': float(dl_prob),
            'gradient_boosting_prediction': float(gb_prob),
            'strategy': strategy
        }
    
    def print_result(self, result):
        """Pretty print result."""
        print("\n" + "="*70)
        print("🛡️  PhishGuard HYBRID Prediction")
        print("="*70)
        print(f"\n📎 URL: {result['url']}")
        print(f"\n🎯 Result: ", end="")
        
        if result['is_phishing']:
            print("⚠️  PHISHING DETECTED")
            print(f"🔴 Phishing Score: {result['phishing_probability']*100:.1f}%")
        else:
            print("✅ LEGITIMATE")
            print(f"🟢 Safety Score: {result['legitimate_probability']*100:.1f}%")
        
        print(f"📊 Confidence: {result['confidence']*100:.1f}%")
        
        print(f"\n📈 Individual Model Predictions:")
        print(f"   DistilBERT:        {result['distilbert_prediction']*100:.1f}% phishing")
        print(f"   Gradient Boosting: {result['gradient_boosting_prediction']*100:.1f}% phishing")
        print(f"   Strategy: {result['strategy']}")
        print("="*70 + "\n")


def main():
    """Test hybrid predictor."""
    import sys
    
    print("🛡️  PhishGuard Hybrid Predictor")
    print("="*70)
    
    predictor = HybridPredictor()
    
    # Test URLs
    test_urls = [
        "https://www.google.com",
        "https://www.github.com",
        "http://paypal-verify.tk/login",
        "http://www.micros0ft-security-update.com/verify",
        "https://www.amazon.com"
    ]
    
    if len(sys.argv) > 1:
        # Single URL from command line
        url = sys.argv[1]
        result = predictor.predict(url, strategy='voting')
        predictor.print_result(result)
    else:
        # Test all URLs
        print("\n🧪 Testing Hybrid Model:\n")
        for url in test_urls:
            result = predictor.predict(url, strategy='voting')
            status = "⚠️" if result['is_phishing'] else "✅"
            print(f"{status} {url}")
            print(f"   Combined: {result['phishing_probability']*100:.1f}% | "
                  f"DL: {result['distilbert_prediction']*100:.1f}% | "
                  f"GB: {result['gradient_boosting_prediction']*100:.1f}%\n")


if __name__ == "__main__":
    main()
