"""
PhishGuard - Generate Results Visualizations
Calculates metrics from models and saves all visualizations to results/
"""

import sys
import os
import time
import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime

# Add src and root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import torch
from transformers import DistilBertTokenizer
import joblib
from sklearn.metrics import (
    confusion_matrix, 
    accuracy_score, 
    precision_score, 
    recall_score, 
    f1_score,
    roc_curve,
    auc,
    precision_recall_curve
)

from train_distilbert import PhishGuardDistilBERT
from baseline_models import URLFeatureExtractor
from config import CURRENT_THRESHOLD

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 10


class ResultsGenerator:
    """Generate and save all result visualizations."""
    
    def __init__(self, test_path='data/processed/test.csv', output_dir='results'):
        """Initialize models and load test data."""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        print("🔧 Initializing models...")
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"   Device: {self.device}")
        
        # Load test data
        print(f"\n📥 Loading test data from {test_path}...")
        if not os.path.exists(test_path):
            raise FileNotFoundError(f"Test data not found: {test_path}")
        
        self.test_df = pd.read_csv(test_path)
        print(f"   Loaded {len(self.test_df)} URLs")
        
        # Load DistilBERT
        print("\n🤖 Loading DistilBERT model...")
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        self.dl_model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        
        checkpoint_path = 'models/phishguard_distilbert_best.pt'
        checkpoint = torch.load(checkpoint_path, map_location=self.device)
        self.dl_model.load_state_dict(checkpoint['model_state_dict'])
        self.dl_model.to(self.device)
        self.dl_model.eval()
        
        # Load Gradient Boosting
        print("🌲 Loading Gradient Boosting model...")
        self.gb_model = joblib.load('models/gradient_boosting.pkl')
        self.feature_extractor = URLFeatureExtractor()
        
        print("\n✅ Models ready!\n")
        
        self.results = {}
    
    def run_predictions(self, sample_size=None):
        """Run predictions on test data."""
        print("="*80)
        print("🔮 Running Predictions")
        print("="*80)
        
        # Sample data if requested
        if sample_size and sample_size < len(self.test_df):
            print(f"\n📌 Using random sample of {sample_size} URLs")
            test_sample = self.test_df.sample(n=sample_size, random_state=42)
        else:
            test_sample = self.test_df
        
        urls = test_sample['url'].tolist()
        y_true = test_sample['label'].values
        
        print(f"📊 Processing {len(urls)} URLs...")
        
        # DistilBERT predictions
        print("\n⚡ DistilBERT predictions...")
        dl_pred, dl_prob = [], []
        dl_latencies = []
        
        with torch.no_grad():
            for i, url in enumerate(urls):
                start = time.perf_counter()
                
                encoding = self.tokenizer.encode_plus(
                    url, add_special_tokens=True, max_length=256,
                    padding='max_length', truncation=True,
                    return_attention_mask=True, return_tensors='pt'
                )
                
                input_ids = encoding['input_ids'].to(self.device)
                attention_mask = encoding['attention_mask'].to(self.device)
                
                logits = self.dl_model(input_ids, attention_mask)
                probs = torch.softmax(logits, dim=1)
                phishing_prob = float(probs[0][1].item())
                
                elapsed = (time.perf_counter() - start) * 1000
                
                dl_pred.append(1 if phishing_prob > 0.5 else 0)
                dl_prob.append(phishing_prob)
                dl_latencies.append(elapsed)
                
                if (i + 1) % 500 == 0:
                    print(f"   {i+1}/{len(urls)} URLs...")
        
        print(f"   ✅ Avg: {np.mean(dl_latencies):.2f}ms")
        
        # Gradient Boosting predictions
        print("\n⚡ Gradient Boosting predictions...")
        gb_pred, gb_prob = [], []
        gb_latencies = []
        
        for i, url in enumerate(urls):
            start = time.perf_counter()
            
            features_dict = self.feature_extractor.extract_features(url)
            features = list(features_dict.values())
            proba = self.gb_model.predict_proba([features])[0]
            phishing_prob = float(proba[1])
            
            elapsed = (time.perf_counter() - start) * 1000
            
            gb_pred.append(1 if phishing_prob > 0.5 else 0)
            gb_prob.append(phishing_prob)
            gb_latencies.append(elapsed)
            
            if (i + 1) % 500 == 0:
                print(f"   {i+1}/{len(urls)} URLs...")
        
        print(f"   ✅ Avg: {np.mean(gb_latencies):.2f}ms")
        
        # Hybrid voting
        print("\n⚡ Hybrid voting...")
        hybrid_pred = []
        for dl_p, gb_p in zip(dl_prob, gb_prob):
            is_phishing = (dl_p > CURRENT_THRESHOLD) and (gb_p > CURRENT_THRESHOLD)
            hybrid_pred.append(1 if is_phishing else 0)
        
        print(f"   ✅ Complete!")
        
        # Store results
        self.results = {
            'y_true': y_true,
            'distilbert': {'pred': np.array(dl_pred), 'prob': np.array(dl_prob), 'latency': dl_latencies},
            'gradient_boosting': {'pred': np.array(gb_pred), 'prob': np.array(gb_prob), 'latency': gb_latencies},
            'hybrid': {'pred': np.array(hybrid_pred), 'prob': None}
        }
        
        return self.results
    
    def plot_confusion_matrices(self):
        """Generate confusion matrix plots."""
        print("\n📊 Generating confusion matrices...")
        
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        models = ['distilbert', 'gradient_boosting', 'hybrid']
        titles = ['DistilBERT', 'Gradient Boosting', 'Hybrid Voting']
        
        for ax, model, title in zip(axes, models, titles):
            y_true = self.results['y_true']
            y_pred = self.results[model]['pred']
            
            cm = confusion_matrix(y_true, y_pred)
            
            # Plot
            sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax,
                       xticklabels=['Safe', 'Phishing'],
                       yticklabels=['Safe', 'Phishing'],
                       cbar_kws={'label': 'Count'})
            
            ax.set_title(f'{title}\nConfusion Matrix', fontsize=14, fontweight='bold')
            ax.set_ylabel('Actual', fontsize=12)
            ax.set_xlabel('Predicted', fontsize=12)
            
            # Add accuracy
            acc = accuracy_score(y_true, y_pred)
            ax.text(0.5, -0.15, f'Accuracy: {acc*100:.2f}%', 
                   ha='center', transform=ax.transAxes, fontsize=11, fontweight='bold')
        
        plt.tight_layout()
        save_path = self.output_dir / 'confusion_matrices.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def plot_metrics_comparison(self):
        """Generate metrics comparison bar chart."""
        print("📊 Generating metrics comparison...")
        
        models = ['distilbert', 'gradient_boosting', 'hybrid']
        model_names = ['DistilBERT', 'Gradient Boosting', 'Hybrid Voting']
        
        metrics_data = {
            'Accuracy': [],
            'Precision': [],
            'Recall': [],
            'F1-Score': []
        }
        
        for model in models:
            y_true = self.results['y_true']
            y_pred = self.results[model]['pred']
            
            metrics_data['Accuracy'].append(accuracy_score(y_true, y_pred) * 100)
            metrics_data['Precision'].append(precision_score(y_true, y_pred) * 100)
            metrics_data['Recall'].append(recall_score(y_true, y_pred) * 100)
            metrics_data['F1-Score'].append(f1_score(y_true, y_pred) * 100)
        
        # Plot
        fig, ax = plt.subplots(figsize=(12, 6))
        x = np.arange(len(model_names))
        width = 0.2
        
        colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12']
        
        for i, (metric, values) in enumerate(metrics_data.items()):
            offset = width * (i - 1.5)
            bars = ax.bar(x + offset, values, width, label=metric, color=colors[i])
            
            # Add value labels
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.2f}%', ha='center', va='bottom', fontsize=9)
        
        ax.set_xlabel('Model', fontsize=12, fontweight='bold')
        ax.set_ylabel('Score (%)', fontsize=12, fontweight='bold')
        ax.set_title('Performance Metrics Comparison', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(model_names)
        ax.legend(loc='lower right')
        ax.set_ylim([95, 100])
        ax.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        save_path = self.output_dir / 'metrics_comparison.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def plot_latency_breakdown(self):
        """Generate latency breakdown chart."""
        print("📊 Generating latency breakdown...")
        
        dl_latency = np.mean(self.results['distilbert']['latency'])
        gb_latency = np.mean(self.results['gradient_boosting']['latency'])
        voting_latency = 0.001  # Negligible
        
        components = ['DistilBERT\n(Tokenize + Inference)', 'Gradient\nBoosting', 'Voting\nLogic']
        times = [dl_latency, gb_latency, voting_latency]
        colors = ['#3498db', '#2ecc71', '#e74c3c']
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Bar chart
        bars = ax1.bar(components, times, color=colors, edgecolor='black', linewidth=1.5)
        ax1.set_ylabel('Time (ms)', fontsize=12, fontweight='bold')
        ax1.set_title('Latency Breakdown', fontsize=14, fontweight='bold')
        ax1.grid(axis='y', alpha=0.3)
        
        # Add value labels
        for bar, time in zip(bars, times):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{time:.2f}ms', ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # Add total
        total = sum(times)
        ax1.text(0.5, 0.95, f'Total: {total:.2f}ms', 
                transform=ax1.transAxes, ha='center', va='top',
                fontsize=12, fontweight='bold', 
                bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.7))
        
        # Pie chart
        percentages = [t/total*100 for t in times]
        wedges, texts, autotexts = ax2.pie(times, labels=components, autopct='%1.1f%%',
                                            colors=colors, startangle=90,
                                            textprops={'fontsize': 10, 'fontweight': 'bold'})
        ax2.set_title('Latency Distribution', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        save_path = self.output_dir / 'latency_breakdown.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def plot_roc_curves(self):
        """Generate ROC curves."""
        print("📊 Generating ROC curves...")
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        models = ['distilbert', 'gradient_boosting']
        model_names = ['DistilBERT', 'Gradient Boosting']
        colors = ['#3498db', '#2ecc71']
        
        for model, name, color in zip(models, model_names, colors):
            y_true = self.results['y_true']
            y_prob = self.results[model]['prob']
            
            fpr, tpr, _ = roc_curve(y_true, y_prob)
            roc_auc = auc(fpr, tpr)
            
            ax.plot(fpr, tpr, color=color, lw=2, 
                   label=f'{name} (AUC = {roc_auc:.4f})')
        
        # Diagonal line
        ax.plot([0, 1], [0, 1], color='gray', lw=2, linestyle='--', label='Random Classifier')
        
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('False Positive Rate', fontsize=12, fontweight='bold')
        ax.set_ylabel('True Positive Rate', fontsize=12, fontweight='bold')
        ax.set_title('ROC Curves', fontsize=14, fontweight='bold')
        ax.legend(loc='lower right', fontsize=11)
        ax.grid(alpha=0.3)
        
        plt.tight_layout()
        save_path = self.output_dir / 'roc_curves.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def plot_precision_recall_curves(self):
        """Generate Precision-Recall curves."""
        print("📊 Generating Precision-Recall curves...")
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        models = ['distilbert', 'gradient_boosting']
        model_names = ['DistilBERT', 'Gradient Boosting']
        colors = ['#3498db', '#2ecc71']
        
        for model, name, color in zip(models, model_names, colors):
            y_true = self.results['y_true']
            y_prob = self.results[model]['prob']
            
            precision, recall, _ = precision_recall_curve(y_true, y_prob)
            
            ax.plot(recall, precision, color=color, lw=2, label=name)
        
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('Recall', fontsize=12, fontweight='bold')
        ax.set_ylabel('Precision', fontsize=12, fontweight='bold')
        ax.set_title('Precision-Recall Curves', fontsize=14, fontweight='bold')
        ax.legend(loc='lower left', fontsize=11)
        ax.grid(alpha=0.3)
        
        plt.tight_layout()
        save_path = self.output_dir / 'precision_recall_curves.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def plot_error_rates(self):
        """Generate FP/FN rate comparison."""
        print("📊 Generating error rates comparison...")
        
        models = ['distilbert', 'gradient_boosting', 'hybrid']
        model_names = ['DistilBERT', 'Gradient Boosting', 'Hybrid Voting']
        
        fp_rates = []
        fn_rates = []
        
        for model in models:
            y_true = self.results['y_true']
            y_pred = self.results[model]['pred']
            
            cm = confusion_matrix(y_true, y_pred)
            tn, fp, fn, tp = cm.ravel()
            
            fp_rate = (fp / (fp + tn)) * 100
            fn_rate = (fn / (fn + tp)) * 100
            
            fp_rates.append(fp_rate)
            fn_rates.append(fn_rate)
        
        # Plot
        fig, ax = plt.subplots(figsize=(10, 6))
        x = np.arange(len(model_names))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, fp_rates, width, label='False Positive Rate', 
                      color='#e74c3c', edgecolor='black')
        bars2 = ax.bar(x + width/2, fn_rates, width, label='False Negative Rate', 
                      color='#f39c12', edgecolor='black')
        
        # Add value labels
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.2f}%', ha='center', va='bottom', fontsize=9)
        
        ax.set_ylabel('Error Rate (%)', fontsize=12, fontweight='bold')
        ax.set_title('False Positive and False Negative Rates', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(model_names)
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        plt.tight_layout()
        save_path = self.output_dir / 'error_rates.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def plot_feature_importance(self):
        """Generate feature importance chart for Gradient Boosting."""
        print("📊 Generating feature importance...")
        
        # Get feature names
        sample_url = "https://example.com"
        features_dict = self.feature_extractor.extract_features(sample_url)
        feature_names = list(features_dict.keys())
        
        # Get importances
        importances = self.gb_model.feature_importances_
        
        # Sort by importance
        indices = np.argsort(importances)[::-1][:15]  # Top 15
        
        # Plot
        fig, ax = plt.subplots(figsize=(10, 8))
        
        colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(indices)))
        bars = ax.barh([feature_names[i] for i in indices], 
                       [importances[i]*100 for i in indices],
                       color=colors, edgecolor='black')
        
        ax.set_xlabel('Importance (%)', fontsize=12, fontweight='bold')
        ax.set_title('Top 15 Feature Importance (Gradient Boosting)', 
                    fontsize=14, fontweight='bold')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=0.3)
        
        # Add value labels
        for i, bar in enumerate(bars):
            width = bar.get_width()
            ax.text(width, bar.get_y() + bar.get_height()/2,
                   f'{width:.2f}%', ha='left', va='center', fontsize=9)
        
        plt.tight_layout()
        save_path = self.output_dir / 'feature_importance.png'
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"   ✅ Saved: {save_path}")
    
    def save_metrics_summary(self):
        """Save metrics summary as text file."""
        print("📊 Saving metrics summary...")
        
        summary = []
        summary.append("="*80)
        summary.append("PhishGuard - Results Summary")
        summary.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        summary.append("="*80)
        summary.append("")
        
        models = ['distilbert', 'gradient_boosting', 'hybrid']
        model_names = ['DistilBERT', 'Gradient Boosting', 'Hybrid Voting']
        
        for model, name in zip(models, model_names):
            y_true = self.results['y_true']
            y_pred = self.results[model]['pred']
            
            cm = confusion_matrix(y_true, y_pred)
            tn, fp, fn, tp = cm.ravel()
            
            acc = accuracy_score(y_true, y_pred)
            prec = precision_score(y_true, y_pred)
            rec = recall_score(y_true, y_pred)
            f1 = f1_score(y_true, y_pred)
            
            fp_rate = (fp / (fp + tn)) * 100
            fn_rate = (fn / (fn + tp)) * 100
            
            summary.append(f"\n{name}")
            summary.append("-"*40)
            summary.append(f"Accuracy:  {acc*100:.2f}%")
            summary.append(f"Precision: {prec*100:.2f}%")
            summary.append(f"Recall:    {rec*100:.2f}%")
            summary.append(f"F1-Score:  {f1*100:.2f}%")
            summary.append(f"FP Rate:   {fp_rate:.2f}%")
            summary.append(f"FN Rate:   {fn_rate:.2f}%")
            summary.append(f"\nConfusion Matrix:")
            summary.append(f"  TN: {tn:4d}  FP: {fp:4d}")
            summary.append(f"  FN: {fn:4d}  TP: {tp:4d}")
            
            if 'latency' in self.results[model]:
                avg_latency = np.mean(self.results[model]['latency'])
                summary.append(f"\nAvg Latency: {avg_latency:.2f}ms")
        
        summary.append("\n" + "="*80)
        summary.append(f"Total URLs Evaluated: {len(y_true)}")
        summary.append(f"Device: {self.device.type.upper()}")
        summary.append("="*80)
        
        save_path = self.output_dir / 'metrics_summary.txt'
        with open(save_path, 'w') as f:
            f.write('\n'.join(summary))
        
        print(f"   ✅ Saved: {save_path}")
    
    def generate_all(self, sample_size=None):
        """Generate all visualizations."""
        print("\n" + "="*80)
        print("🎨 PhishGuard Results Generator")
        print("="*80)
        
        # Run predictions
        self.run_predictions(sample_size=sample_size)
        
        # Generate all plots
        print("\n" + "="*80)
        print("📊 Generating Visualizations")
        print("="*80)
        
        self.plot_confusion_matrices()
        self.plot_metrics_comparison()
        self.plot_latency_breakdown()
        self.plot_roc_curves()
        self.plot_precision_recall_curves()
        self.plot_error_rates()
        self.plot_feature_importance()
        self.save_metrics_summary()
        
        print("\n" + "="*80)
        print("✅ All visualizations saved to:", self.output_dir)
        print("="*80)
        
        # List files
        files = sorted(self.output_dir.glob('*.png')) + sorted(self.output_dir.glob('*.txt'))
        print("\n📁 Generated files:")
        for f in files:
            print(f"   • {f.name}")


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate PhishGuard result visualizations')
    parser.add_argument('--sample', type=int, default=None,
                       help='Sample size (default: use full test set)')
    parser.add_argument('--test-path', type=str, default='data/processed/test.csv',
                       help='Path to test data')
    parser.add_argument('--output-dir', type=str, default='results',
                       help='Output directory for results')
    
    args = parser.parse_args()
    
    try:
        generator = ResultsGenerator(test_path=args.test_path, output_dir=args.output_dir)
        generator.generate_all(sample_size=args.sample)
        
        print("\n✅ Results generation complete!")
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print(f"\n   Please ensure:")
        print(f"   1. Test data exists: data/processed/test.csv")
        print(f"   2. DistilBERT model exists: models/phishguard_distilbert_best.pt")
        print(f"   3. Gradient Boosting model exists: models/gradient_boosting.pkl")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
