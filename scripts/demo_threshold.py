"""
Demonstration: How Detection Threshold Affects False Positives

This script shows how the same URL (takeuforward.org) is classified differently
based on the detection threshold setting.
"""

import torch
from transformers import DistilBertTokenizer
import pickle
import sys
sys.path.append('src')
from train_distilbert import PhishGuardDistilBERT
from baseline_models import URLFeatureExtractor

class ThresholdDemo:
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Load models
        print("Loading models...")
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        self.dl_model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        checkpoint = torch.load('models/phishguard_distilbert_best.pt', map_location=self.device)
        self.dl_model.load_state_dict(checkpoint['model_state_dict'])
        self.dl_model.to(self.device)
        self.dl_model.eval()
        
        with open('models/gradient_boosting.pkl', 'rb') as f:
            self.gb_model = pickle.load(f)
        self.feature_extractor = URLFeatureExtractor()
        print("✅ Models loaded!\n")
    
    def predict(self, url):
        # DistilBERT
        encoding = self.tokenizer.encode_plus(
            url, add_special_tokens=True, max_length=256,
            padding='max_length', truncation=True,
            return_attention_mask=True, return_tensors='pt'
        )
        input_ids = encoding['input_ids'].to(self.device)
        attention_mask = encoding['attention_mask'].to(self.device)
        
        with torch.no_grad():
            logits = self.dl_model(input_ids, attention_mask)
            probabilities = torch.softmax(logits, dim=1)
            dl_prob = float(probabilities[0][1].item())
        
        # Gradient Boosting
        features_dict = self.feature_extractor.extract_features(url)
        features = list(features_dict.values())
        gb_proba = self.gb_model.predict_proba([features])[0]
        gb_prob = float(gb_proba[1])
        
        return dl_prob, gb_prob
    
    def demo(self, url):
        print("="*80)
        print(f"🔍 Testing URL: {url}")
        print("="*80)
        
        dl_prob, gb_prob = self.predict(url)
        
        print(f"\n📊 Individual Model Predictions:")
        print(f"   DistilBERT:        {dl_prob*100:.1f}% phishing")
        print(f"   Gradient Boosting: {gb_prob*100:.1f}% phishing")
        
        print(f"\n🎯 Classification with Different Thresholds:\n")
        
        thresholds = {
            'STRICT (0.5)': 0.5,
            'BALANCED (0.7)': 0.7,
            'CONSERVATIVE (0.85)': 0.85
        }
        
        for mode, threshold in thresholds.items():
            is_phishing = (dl_prob > threshold) and (gb_prob > threshold)
            result = "⚠️  PHISHING" if is_phishing else "✅ LEGITIMATE"
            status = "❌ FALSE POSITIVE" if not is_phishing and url.startswith('http') else ""
            
            print(f"   {mode:20s} → {result:16s} {status}")
            print(f"      (Both models must exceed {threshold*100:.0f}%)")
        
        print("\n" + "="*80)
        print("💡 RECOMMENDATION:")
        if dl_prob > 0.95 and gb_prob > 0.95:
            print("   Both models are VERY confident → Likely actual phishing")
            print("   Solution: Keep strict threshold OR add to whitelist if legitimate")
        elif dl_prob > 0.7 or gb_prob > 0.7:
            print("   At least one model suspects phishing → Borderline case")
            print("   Solution: Use BALANCED mode (0.7) or add to whitelist")
        else:
            print("   Both models have low confidence → Likely legitimate")
            print("   Solution: Current system should handle correctly")
        print("="*80 + "\n")


if __name__ == '__main__':
    demo = ThresholdDemo()
    
    # Test URLs
    test_urls = [
        "https://takeuforward.org/",
        "https://www.google.com",
        "http://paypal-verify.tk/login",
        "https://www.github.com",
    ]
    
    print("\n" + "🛡️  PHISHGUARD THRESHOLD SENSITIVITY DEMO".center(80))
    print("="*80)
    print("This demo shows how different threshold settings affect classification.")
    print("Adjust ACTIVE_MODE in config.py to change system behavior.")
    print("="*80 + "\n")
    
    for url in test_urls:
        demo.demo(url)
        input("Press Enter to continue...")
