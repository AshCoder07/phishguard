"""
PhishGuard - Model Explainability
SHAP-based explanations for phishing predictions
"""

import torch
import numpy as np
from transformers import DistilBertTokenizer
from train_distilbert import PhishGuardDistilBERT
import shap
import matplotlib.pyplot as plt
from pathlib import Path


class PhishGuardExplainer:
    """Explainer for PhishGuard model using SHAP."""
    
    def __init__(self, model_path='models/phishguard_distilbert_best.pt', device=None):
        """
        Initialize explainer.
        
        Args:
            model_path: Path to trained model checkpoint
            device: Device to use (cuda/cpu)
        """
        self.device = device or torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Load tokenizer
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        
        # Load model
        self.model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        checkpoint = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.to(self.device)
        self.model.eval()
        
    def predict_url(self, url):
        """
        Predict if URL is phishing.
        
        Args:
            url: URL string to check
            
        Returns:
            Dictionary with prediction, probability, and label
        """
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
            'prediction': 'Phishing' if prediction == 1 else 'Legitimate',
            'confidence': probabilities[0][prediction].item(),
            'phishing_probability': probabilities[0][1].item(),
            'legitimate_probability': probabilities[0][0].item()
        }
    
    def explain_url(self, url, num_samples=100):
        """
        Explain prediction with character-level importance.
        
        Args:
            url: URL to explain
            num_samples: Number of samples for SHAP
            
        Returns:
            Dictionary with explanation data
        """
        # Get prediction
        result = self.predict_url(url)
        
        # Token-level explanation
        tokens = self.tokenizer.tokenize(url)
        token_ids = self.tokenizer.encode(url, add_special_tokens=True, truncation=True, max_length=256)
        
        # Get model predictions for perturbations
        def model_predict(urls):
            predictions = []
            for u in urls:
                pred = self.predict_url(u)
                predictions.append([pred['legitimate_probability'], pred['phishing_probability']])
            return np.array(predictions)
        
        # Character-level importance (simple version)
        char_importances = self._calculate_char_importance(url)
        
        return {
            **result,
            'tokens': tokens,
            'char_importance': char_importances,
            'suspicious_parts': self._identify_suspicious_parts(url, char_importances)
        }
    
    def _calculate_char_importance(self, url):
        """Calculate importance of each character by removing it."""
        base_pred = self.predict_url(url)
        base_prob = base_pred['phishing_probability']
        
        importances = []
        for i in range(len(url)):
            # Create URL with character removed
            modified_url = url[:i] + url[i+1:]
            if modified_url:  # Avoid empty URLs
                modified_pred = self.predict_url(modified_url)
                # Importance = change in phishing probability
                importance = base_prob - modified_pred['phishing_probability']
                importances.append(importance)
            else:
                importances.append(0)
        
        return importances
    
    def _identify_suspicious_parts(self, url, char_importances, threshold=0.01):
        """Identify suspicious URL parts based on character importance."""
        suspicious = []
        
        # Find consecutive high-importance regions
        in_suspicious = False
        start_idx = 0
        
        for i, importance in enumerate(char_importances):
            if importance > threshold and not in_suspicious:
                in_suspicious = True
                start_idx = i
            elif importance <= threshold and in_suspicious:
                suspicious.append({
                    'text': url[start_idx:i],
                    'start': start_idx,
                    'end': i,
                    'importance': sum(char_importances[start_idx:i])
                })
                in_suspicious = False
        
        # Handle case where suspicious region extends to end
        if in_suspicious:
            suspicious.append({
                'text': url[start_idx:],
                'start': start_idx,
                'end': len(url),
                'importance': sum(char_importances[start_idx:])
            })
        
        # Sort by importance
        suspicious.sort(key=lambda x: x['importance'], reverse=True)
        
        return suspicious[:5]  # Top 5 suspicious parts
    
    def visualize_explanation(self, url, save_path=None):
        """
        Visualize character-level importance.
        
        Args:
            url: URL to visualize
            save_path: Optional path to save figure
        """
        explanation = self.explain_url(url)
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8))
        
        # Top plot: Character importance heatmap
        char_imp = explanation['char_importance']
        chars = list(url)
        
        # Normalize importances for color mapping
        max_imp = max(abs(min(char_imp)), abs(max(char_imp)))
        if max_imp > 0:
            normalized = [imp / max_imp for imp in char_imp]
        else:
            normalized = char_imp
        
        # Create color-coded text
        ax1.set_xlim(0, len(chars))
        ax1.set_ylim(0, 1)
        
        for i, (char, imp) in enumerate(zip(chars, normalized)):
            color = 'red' if imp > 0 else 'green'
            alpha = abs(imp)
            ax1.text(i + 0.5, 0.5, char, ha='center', va='center',
                    fontsize=10, color=color, alpha=max(0.3, alpha),
                    weight='bold' if abs(imp) > 0.5 else 'normal')
        
        ax1.set_title(f'Character Importance: {explanation["prediction"]} '
                     f'({explanation["confidence"]*100:.1f}% confident)')
        ax1.axis('off')
        
        # Bottom plot: Prediction breakdown
        probs = [explanation['legitimate_probability'], explanation['phishing_probability']]
        labels = ['Legitimate', 'Phishing']
        colors = ['green', 'red']
        
        bars = ax2.barh(labels, probs, color=colors, alpha=0.7)
        ax2.set_xlim(0, 1)
        ax2.set_xlabel('Probability')
        ax2.set_title('Prediction Probabilities')
        
        # Add percentage labels
        for bar, prob in zip(bars, probs):
            ax2.text(prob + 0.02, bar.get_y() + bar.get_height()/2,
                    f'{prob*100:.1f}%', va='center')
        
        plt.tight_layout()
        
        if save_path:
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ Visualization saved to {save_path}")
        else:
            plt.show()
        
        plt.close()
    
    def generate_explanation_text(self, url):
        """
        Generate human-readable explanation.
        
        Args:
            url: URL to explain
            
        Returns:
            String explanation
        """
        explanation = self.explain_url(url)
        
        text = f"\n{'='*70}\n"
        text += f"🔍 PHISHGUARD ANALYSIS\n"
        text += f"{'='*70}\n\n"
        text += f"URL: {url}\n\n"
        text += f"🎯 Prediction: {explanation['prediction']}\n"
        text += f"📊 Confidence: {explanation['confidence']*100:.1f}%\n\n"
        
        text += f"Probability Breakdown:\n"
        text += f"  • Legitimate: {explanation['legitimate_probability']*100:.1f}%\n"
        text += f"  • Phishing:   {explanation['phishing_probability']*100:.1f}%\n\n"
        
        if explanation['suspicious_parts']:
            text += f"⚠️  Suspicious Parts Detected:\n"
            for i, part in enumerate(explanation['suspicious_parts'][:3], 1):
                text += f"  {i}. '{part['text']}' (importance: {part['importance']:.3f})\n"
        
        text += f"\n{'='*70}\n"
        
        return text


def demo():
    """Demo the explainer with sample URLs."""
    print("🛡️  PhishGuard - Explainability Demo")
    print("=" * 70)
    
    # Check if model exists
    model_path = Path('models/phishguard_distilbert_best.pt')
    if not model_path.exists():
        print("❌ Error: Trained model not found!")
        print("   Please train the model first: python src/train_distilbert.py")
        return
    
    # Initialize explainer
    print("🔧 Loading model...")
    explainer = PhishGuardExplainer()
    print("✅ Model loaded!\n")
    
    # Test URLs
    test_urls = [
        "https://www.google.com",
        "http://paypal-secure-login.tk/verify",
        "https://www.amazon.com/products",
        "http://www.micros0ft-update.com/security",
        "https://github.com/phishing-detection"
    ]
    
    print("📝 Testing URLs:\n")
    for url in test_urls:
        print(explainer.generate_explanation_text(url))
        
        # Save visualization
        filename = url.replace('://', '_').replace('/', '_')[:50]
        explainer.visualize_explanation(
            url, 
            save_path=f'results/explanations/{filename}.png'
        )
    
    print("\n✅ Demo complete! Check results/explanations/ for visualizations.")


if __name__ == "__main__":
    demo()
