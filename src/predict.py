"""
PhishGuard - Quick URL Prediction
Test individual URLs with the trained model
"""

import torch
from transformers import DistilBertTokenizer
from train_distilbert import PhishGuardDistilBERT
from pathlib import Path
import sys


class URLPredictor:
    """Simple predictor for quick URL testing."""
    
    def __init__(self, model_path='models/phishguard_distilbert_best.pt'):
        """Initialize predictor."""
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Load tokenizer
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        
        # Load model
        self.model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        checkpoint = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.to(self.device)
        self.model.eval()
        
    def predict(self, url):
        """Predict if URL is phishing."""
        # Tokenize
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
        
        # Predict
        with torch.no_grad():
            logits = self.model(input_ids, attention_mask)
            probabilities = torch.softmax(logits, dim=1)
            prediction = torch.argmax(probabilities, dim=1).item()
        
        return {
            'url': url,
            'is_phishing': prediction == 1,
            'confidence': probabilities[0][prediction].item(),
            'phishing_score': probabilities[0][1].item()
        }
    
    def print_result(self, result):
        """Pretty print prediction result."""
        print("\n" + "="*70)
        print("🛡️  PhishGuard Prediction")
        print("="*70)
        print(f"\n📎 URL: {result['url']}")
        print(f"\n🎯 Result: ", end="")
        
        if result['is_phishing']:
            print("⚠️  PHISHING DETECTED")
            print(f"🔴 Phishing Score: {result['phishing_score']*100:.1f}%")
        else:
            print("✅ LEGITIMATE")
            print(f"🟢 Safety Score: {(1-result['phishing_score'])*100:.1f}%")
        
        print(f"📊 Confidence: {result['confidence']*100:.1f}%")
        print("="*70 + "\n")


def main():
    """Main prediction function."""
    print("🛡️  PhishGuard - URL Checker")
    print("="*70)
    
    # Check if model exists
    model_path = Path('models/phishguard_distilbert_best.pt')
    if not model_path.exists():
        print("❌ Error: Trained model not found!")
        print("   Please train the model first: python src/train_distilbert.py")
        print("   Or wait for training to complete...")
        return
    
    # Initialize predictor
    print("🔧 Loading model...")
    predictor = URLPredictor()
    print("✅ Model ready!\n")
    
    # Check if URL provided as argument
    if len(sys.argv) > 1:
        url = sys.argv[1]
        result = predictor.predict(url)
        predictor.print_result(result)
    else:
        # Interactive mode
        print("💡 Enter URLs to check (or 'quit' to exit)")
        print("-"*70)
        
        while True:
            try:
                url = input("\n🔗 Enter URL: ").strip()
                
                if url.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye!")
                    break
                
                if not url:
                    continue
                
                result = predictor.predict(url)
                predictor.print_result(result)
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    main()
