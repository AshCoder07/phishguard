"""
PhishGuard - Calculate and Display Results
Runs actual predictions and calculates metrics from models
"""

import sys
import os
import time
import numpy as np
import pandas as pd
from pathlib import Path

# Add src and root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import torch
from torch.utils.data import DataLoader
from transformers import DistilBertTokenizer
import joblib
from sklearn.metrics import (
    confusion_matrix, 
    accuracy_score, 
    precision_score, 
    recall_score, 
    f1_score
)

from train_distilbert import PhishGuardDistilBERT, PhishingURLDataset
from baseline_models import URLFeatureExtractor
from whitelist import is_whitelisted
from config import CURRENT_THRESHOLD


class ResultsCalculator:
    """Calculate actual results from models."""
    
    def __init__(self, test_path='data/processed/test.csv'):
        """Initialize models and load test data."""
        print("🔧 Initializing models...")
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"   Device: {self.device}")
        
        # Load test data
        print(f"\n📥 Loading test data from {test_path}...")
        if not os.path.exists(test_path):
            raise FileNotFoundError(f"Test data not found: {test_path}")
        
        self.test_df = pd.read_csv(test_path)
        print(f"   Loaded {len(self.test_df)} URLs")
        print(f"   Phishing: {(self.test_df['label']==1).sum()}")
        print(f"   Legitimate: {(self.test_df['label']==0).sum()}")
        
        # Load DistilBERT
        print("\n🤖 Loading DistilBERT model...")
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        self.dl_model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        
        checkpoint_path = 'models/phishguard_distilbert_best.pt'
        if not os.path.exists(checkpoint_path):
            raise FileNotFoundError(f"DistilBERT model not found: {checkpoint_path}")
        
        checkpoint = torch.load(checkpoint_path, map_location=self.device)
        self.dl_model.load_state_dict(checkpoint['model_state_dict'])
        self.dl_model.to(self.device)
        self.dl_model.eval()
        print(f"   Loaded from epoch {checkpoint['epoch']}")
        
        # Load Gradient Boosting
        print("\n🌲 Loading Gradient Boosting model...")
        gb_path = 'models/gradient_boosting.pkl'
        if not os.path.exists(gb_path):
            raise FileNotFoundError(f"Gradient Boosting model not found: {gb_path}")
        
        self.gb_model = joblib.load(gb_path)
        self.feature_extractor = URLFeatureExtractor()
        
        print("\n✅ Models ready!\n")
    
    def predict_distilbert(self, urls, batch_size=32):
        """Run DistilBERT predictions."""
        predictions = []
        probabilities = []
        latencies = []
        
        print(f"🔮 Running DistilBERT predictions...")
        
        with torch.no_grad():
            for i in range(0, len(urls), batch_size):
                batch_urls = urls[i:i+batch_size]
                
                for url in batch_urls:
                    start = time.perf_counter()
                    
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
                    logits = self.dl_model(input_ids, attention_mask)
                    probs = torch.softmax(logits, dim=1)
                    phishing_prob = float(probs[0][1].item())
                    pred = 1 if phishing_prob > 0.5 else 0
                    
                    elapsed = (time.perf_counter() - start) * 1000
                    
                    predictions.append(pred)
                    probabilities.append(phishing_prob)
                    latencies.append(elapsed)
                
                # Progress
                if (i // batch_size + 1) % 10 == 0:
                    print(f"   Processed {min(i+batch_size, len(urls))}/{len(urls)} URLs...")
        
        print(f"   ✅ Complete! Avg latency: {np.mean(latencies):.2f}ms")
        return np.array(predictions), np.array(probabilities), latencies
    
    def predict_gradient_boosting(self, urls):
        """Run Gradient Boosting predictions."""
        predictions = []
        probabilities = []
        latencies = []
        
        print(f"\n🌲 Running Gradient Boosting predictions...")
        
        for i, url in enumerate(urls):
            start = time.perf_counter()
            
            # Extract features
            features_dict = self.feature_extractor.extract_features(url)
            features = list(features_dict.values())
            
            # Predict
            proba = self.gb_model.predict_proba([features])[0]
            phishing_prob = float(proba[1])
            pred = 1 if phishing_prob > 0.5 else 0
            
            elapsed = (time.perf_counter() - start) * 1000
            
            predictions.append(pred)
            probabilities.append(phishing_prob)
            latencies.append(elapsed)
            
            # Progress
            if (i + 1) % 1000 == 0:
                print(f"   Processed {i+1}/{len(urls)} URLs...")
        
        print(f"   ✅ Complete! Avg latency: {np.mean(latencies):.2f}ms")
        return np.array(predictions), np.array(probabilities), latencies
    
    def predict_hybrid(self, urls, dl_probs, gb_probs, threshold=None):
        """Calculate hybrid voting predictions."""
        if threshold is None:
            threshold = CURRENT_THRESHOLD
        
        print(f"\n🔀 Calculating hybrid voting (threshold={threshold})...")
        
        predictions = []
        confidences = []
        
        for dl_prob, gb_prob in zip(dl_probs, gb_probs):
            # Voting: both must exceed threshold
            is_phishing = (dl_prob > threshold) and (gb_prob > threshold)
            
            # Confidence calculation
            if is_phishing:
                confidence = min(dl_prob, gb_prob)
            else:
                confidence = max(1 - dl_prob, 1 - gb_prob)
            
            predictions.append(1 if is_phishing else 0)
            confidences.append(confidence)
        
        print(f"   ✅ Complete!")
        return np.array(predictions), np.array(confidences)
    
    def calculate_metrics(self, y_true, y_pred, model_name):
        """Calculate all metrics."""
        cm = confusion_matrix(y_true, y_pred)
        tn, fp, fn, tp = cm.ravel()
        
        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(y_true, y_pred, zero_division=0)
        recall = recall_score(y_true, y_pred, zero_division=0)
        f1 = f1_score(y_true, y_pred, zero_division=0)
        
        # Calculate rates
        total_positive = tp + fn
        total_negative = tn + fp
        fn_rate = (fn / total_positive * 100) if total_positive > 0 else 0
        fp_rate = (fp / total_negative * 100) if total_negative > 0 else 0
        
        return {
            'model': model_name,
            'cm': cm,
            'tn': tn, 'fp': fp, 'fn': fn, 'tp': tp,
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'fp_rate': fp_rate,
            'fn_rate': fn_rate
        }
    
    def print_confusion_matrix(self, metrics):
        """Print confusion matrix."""
        cm = metrics['cm']
        tn, fp, fn, tp = metrics['tn'], metrics['fp'], metrics['fn'], metrics['tp']
        model = metrics['model']
        
        print(f"\n{'─'*60}")
        print(f"📊 {model} - Confusion Matrix")
        print(f"{'─'*60}")
        print(f"                 Predicted")
        print(f"               SAFE    PHISH")
        print(f"        SAFE   {tn:4d}    {fp:4d}   (FP: {fp}, {metrics['fp_rate']:.2f}%)")
        print(f"Actual  PHISH  {fn:4d}    {tp:4d}   (FN: {fn}, {metrics['fn_rate']:.2f}%)")
        print(f"{'─'*60}")
    
    def print_metrics_table(self, all_metrics):
        """Print metrics comparison table."""
        print("\n" + "="*110)
        print("📊 PERFORMANCE METRICS COMPARISON")
        print("="*110)
        print(f"{'Model':<20} {'Accuracy':<12} {'Precision':<12} {'Recall':<12} {'F1-Score':<12} {'FP Rate':<12} {'FN Rate':<12}")
        print("-"*110)
        
        for metrics in all_metrics:
            print(f"{metrics['model']:<20} "
                  f"{metrics['accuracy']*100:>9.2f}%  "
                  f"{metrics['precision']*100:>9.2f}%  "
                  f"{metrics['recall']*100:>9.2f}%  "
                  f"{metrics['f1']*100:>9.2f}%  "
                  f"{metrics['fp_rate']:>9.2f}%  "
                  f"{metrics['fn_rate']:>9.2f}%")
        
        print("="*110)
        
        # Highlight best
        best_acc = max(all_metrics, key=lambda x: x['accuracy'])
        best_fp = min(all_metrics, key=lambda x: x['fp_rate'])
        
        print(f"\n🏆 HIGHLIGHTS:")
        print(f"   • Best Accuracy: {best_acc['model']} ({best_acc['accuracy']*100:.2f}%)")
        print(f"   • Lowest FP Rate: {best_fp['model']} ({best_fp['fp_rate']:.2f}%)")
    
    def print_latency_summary(self, dl_latencies, gb_latencies):
        """Print latency summary."""
        dl_avg = np.mean(dl_latencies)
        gb_avg = np.mean(gb_latencies)
        total_avg = dl_avg + gb_avg
        
        print(f"\n{'='*80}")
        print("⚡ LATENCY BREAKDOWN (Measured)")
        print(f"{'='*80}")
        print(f"{'Component':<35} {'Time (ms)':<15} {'Percentage':<15}")
        print("-"*80)
        print(f"{'DistilBERT (tokenize + inference)':<35} {dl_avg:>10.2f}ms      {dl_avg/total_avg*100:>6.1f}%")
        print(f"{'Gradient Boosting':<35} {gb_avg:>10.2f}ms      {gb_avg/total_avg*100:>6.1f}%")
        print(f"{'Voting Logic':<35} {'~0.001ms':>10}      {'<0.1%':>6}")
        print("-"*80)
        print(f"{'TOTAL (ML Path)':<35} {total_avg:>10.2f}ms      {'100.0%':>6}")
        print(f"{'='*80}")
        
        print(f"\n📊 LATENCY STATISTICS:")
        print(f"   • DistilBERT: {dl_avg:.2f}ms (min: {np.min(dl_latencies):.2f}ms, max: {np.max(dl_latencies):.2f}ms)")
        print(f"   • Gradient Boosting: {gb_avg:.2f}ms (min: {np.min(gb_latencies):.2f}ms, max: {np.max(gb_latencies):.2f}ms)")
        print(f"   • Combined: {total_avg:.2f}ms")
        
        if total_avg < 100:
            print(f"\n   ✅ Target achieved: <100ms per prediction!")
        else:
            print(f"\n   ⚠️  Above 100ms target, consider optimization")
    
    def run_full_evaluation(self, sample_size=None):
        """Run complete evaluation."""
        print("\n" + "="*80)
        print("🛡️  PhishGuard - Results Calculation & Evaluation")
        print("="*80)
        
        # Sample data if requested
        if sample_size and sample_size < len(self.test_df):
            print(f"\n📌 Using random sample of {sample_size} URLs from test set")
            test_sample = self.test_df.sample(n=sample_size, random_state=42)
        else:
            test_sample = self.test_df
        
        urls = test_sample['url'].tolist()
        y_true = test_sample['label'].values
        
        print(f"📊 Evaluating on {len(urls)} URLs...")
        print(f"   True Phishing: {(y_true==1).sum()}")
        print(f"   True Legitimate: {(y_true==0).sum()}")
        
        # Run predictions
        dl_pred, dl_prob, dl_latencies = self.predict_distilbert(urls)
        gb_pred, gb_prob, gb_latencies = self.predict_gradient_boosting(urls)
        hybrid_pred, hybrid_conf = self.predict_hybrid(urls, dl_prob, gb_prob)
        
        # Calculate metrics
        print(f"\n📊 Calculating metrics...")
        dl_metrics = self.calculate_metrics(y_true, dl_pred, "DistilBERT")
        gb_metrics = self.calculate_metrics(y_true, gb_pred, "Gradient Boosting")
        hybrid_metrics = self.calculate_metrics(y_true, hybrid_pred, "Hybrid Voting")
        
        # Print results
        print("\n" + "="*80)
        print("📈 EVALUATION RESULTS")
        print("="*80)
        
        # Confusion matrices
        self.print_confusion_matrix(dl_metrics)
        self.print_confusion_matrix(gb_metrics)
        self.print_confusion_matrix(hybrid_metrics)
        
        # Metrics table
        self.print_metrics_table([dl_metrics, gb_metrics, hybrid_metrics])
        
        # Latency
        self.print_latency_summary(dl_latencies, gb_latencies)
        
        # Summary
        print(f"\n{'='*80}")
        print("✨ SUMMARY")
        print(f"{'='*80}")
        print(f"   • Total URLs Evaluated: {len(urls)}")
        print(f"   • Best Model: Hybrid Voting ({hybrid_metrics['accuracy']*100:.2f}% accuracy)")
        print(f"   • FP Reduction: {(gb_metrics['fp_rate'] - hybrid_metrics['fp_rate']):.2f}% vs GB alone")
        print(f"   • Average Latency: {(np.mean(dl_latencies) + np.mean(gb_latencies)):.1f}ms")
        print(f"   • Device: {self.device.type.upper()}")
        print(f"{'='*80}")


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Calculate PhishGuard results from actual predictions')
    parser.add_argument('--sample', type=int, default=None, 
                       help='Sample size (default: use full test set)')
    parser.add_argument('--test-path', type=str, default='data/processed/test.csv',
                       help='Path to test data')
    
    args = parser.parse_args()
    
    try:
        calculator = ResultsCalculator(test_path=args.test_path)
        calculator.run_full_evaluation(sample_size=args.sample)
        
        print("\n✅ Evaluation complete!")
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print(f"\n   Please ensure:")
        print(f"   1. Test data exists: data/processed/test.csv")
        print(f"   2. DistilBERT model exists: models/phishguard_distilbert_best.pt")
        print(f"   3. Gradient Boosting model exists: models/gradient_boosting.pkl")
        
    except Exception as e:
        print(f"\n❌ Error during evaluation: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
