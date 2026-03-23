"""
PhishGuard - Model Evaluation Script
Evaluate trained DistilBERT model on test set
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from transformers import DistilBertTokenizer
import pandas as pd
import numpy as np
from pathlib import Path
from tqdm import tqdm
from sklearn.metrics import (
    accuracy_score, 
    precision_score, 
    recall_score, 
    f1_score,
    confusion_matrix,
    classification_report
)
import matplotlib.pyplot as plt
import seaborn as sns

from train_distilbert import PhishingURLDataset, PhishGuardDistilBERT


def evaluate_model(model, dataloader, device):
    """
    Evaluate model on a dataset.
    
    Args:
        model: Trained model
        dataloader: Data loader
        device: Device to use
        
    Returns:
        predictions: List of predictions
        labels: List of true labels
        probabilities: List of prediction probabilities
    """
    model.eval()
    all_predictions = []
    all_labels = []
    all_probabilities = []
    
    with torch.no_grad():
        for batch in tqdm(dataloader, desc='Evaluating'):
            input_ids = batch['input_ids'].to(device)
            attention_mask = batch['attention_mask'].to(device)
            labels = batch['label'].to(device)
            
            logits = model(input_ids, attention_mask)
            probabilities = torch.softmax(logits, dim=1)
            predictions = torch.argmax(logits, dim=1)
            
            all_predictions.extend(predictions.cpu().numpy())
            all_labels.extend(labels.cpu().numpy())
            all_probabilities.extend(probabilities.cpu().numpy())
    
    return all_predictions, all_labels, all_probabilities


def calculate_metrics(y_true, y_pred):
    """Calculate evaluation metrics."""
    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, average='binary')
    recall = recall_score(y_true, y_pred, average='binary')
    f1 = f1_score(y_true, y_pred, average='binary')
    cm = confusion_matrix(y_true, y_pred)
    
    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'confusion_matrix': cm
    }


def plot_confusion_matrix(cm, save_path='results/confusion_matrix_distilbert.png'):
    """Plot confusion matrix."""
    plt.figure(figsize=(8, 6))
    sns.heatmap(
        cm, 
        annot=True, 
        fmt='d', 
        cmap='Blues',
        xticklabels=['Legitimate', 'Phishing'],
        yticklabels=['Legitimate', 'Phishing']
    )
    plt.title('DistilBERT Confusion Matrix')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    
    # Create results directory
    Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    print(f"✅ Confusion matrix saved to {save_path}")
    plt.close()


def compare_with_baseline(distilbert_metrics):
    """Compare DistilBERT with baseline models."""
    baseline_metrics = {
        'Random Forest': {
            'accuracy': 0.9831,
            'precision': 0.9878,
            'recall': 0.9783,
            'f1': 0.9830
        },
        'Gradient Boosting': {
            'accuracy': 0.9835,
            'precision': 0.9872,
            'recall': 0.9796,
            'f1': 0.9834
        },
        'DistilBERT': distilbert_metrics
    }
    
    print("\n" + "=" * 80)
    print("📊 MODEL COMPARISON")
    print("=" * 80)
    print(f"{'Model':<20} {'Accuracy':<12} {'Precision':<12} {'Recall':<12} {'F1-Score':<12}")
    print("-" * 80)
    
    for model_name, metrics in baseline_metrics.items():
        print(f"{model_name:<20} "
              f"{metrics['accuracy']*100:>10.2f}%  "
              f"{metrics['precision']*100:>10.2f}%  "
              f"{metrics['recall']*100:>10.2f}%  "
              f"{metrics['f1']*100:>10.2f}%")
    
    print("=" * 80)
    
    # Determine best model
    best_model = max(baseline_metrics.items(), key=lambda x: x[1]['accuracy'])
    print(f"\n🏆 Best Model: {best_model[0]} with {best_model[1]['accuracy']*100:.2f}% accuracy")


def main():
    """Main evaluation function."""
    print("🛡️  PhishGuard - Model Evaluation")
    print("=" * 70)
    
    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"💻 Device: {device}")
    
    # Load test data
    print("\n📥 Loading test data...")
    test_df = pd.read_csv('data/processed/test.csv')
    print(f"   Test set: {len(test_df)} URLs")
    
    # Initialize tokenizer
    print("\n🔧 Initializing tokenizer...")
    tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
    
    # Create test dataset
    test_dataset = PhishingURLDataset(
        test_df['url'].tolist(),
        test_df['label'].tolist(),
        tokenizer,
        max_length=512
    )
    
    test_loader = DataLoader(
        test_dataset,
        batch_size=64,
        shuffle=False,
        num_workers=0
    )
    
    # Load trained model
    print("\n🤖 Loading trained model...")
    model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
    
    checkpoint_path = Path('models/phishguard_distilbert_best.pt')
    if not checkpoint_path.exists():
        print(f"❌ Error: Model checkpoint not found at {checkpoint_path}")
        print("   Please train the model first using: python src/train_distilbert.py")
        return
    
    checkpoint = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.to(device)
    
    print(f"   ✅ Loaded checkpoint from epoch {checkpoint['epoch']}")
    print(f"   Validation accuracy during training: {checkpoint['val_acc']:.4f}")
    
    # Evaluate
    print("\n🔍 Evaluating on test set...")
    predictions, labels, probabilities = evaluate_model(model, test_loader, device)
    
    # Calculate metrics
    metrics = calculate_metrics(labels, predictions)
    
    # Print results
    print("\n" + "=" * 70)
    print("📊 TEST SET RESULTS")
    print("=" * 70)
    print(f"✅ Accuracy:  {metrics['accuracy']:.4f} ({metrics['accuracy']*100:.2f}%)")
    print(f"✅ Precision: {metrics['precision']:.4f} ({metrics['precision']*100:.2f}%)")
    print(f"✅ Recall:    {metrics['recall']:.4f} ({metrics['recall']*100:.2f}%)")
    print(f"✅ F1-Score:  {metrics['f1']:.4f} ({metrics['f1']*100:.2f}%)")
    print("=" * 70)
    
    # Confusion matrix
    print("\n📈 Confusion Matrix:")
    cm = metrics['confusion_matrix']
    print(f"   True Negatives:  {cm[0][0]:>6} (Legitimate correctly classified)")
    print(f"   False Positives: {cm[0][1]:>6} (Legitimate misclassified as Phishing)")
    print(f"   False Negatives: {cm[1][0]:>6} (Phishing misclassified as Legitimate)")
    print(f"   True Positives:  {cm[1][1]:>6} (Phishing correctly classified)")
    
    # Plot confusion matrix
    plot_confusion_matrix(cm)
    
    # Compare with baseline
    compare_with_baseline(metrics)
    
    # Error analysis
    print("\n🔍 Error Analysis:")
    false_positives = (np.array(labels) == 0) & (np.array(predictions) == 1)
    false_negatives = (np.array(labels) == 1) & (np.array(predictions) == 0)
    
    fp_urls = test_df[false_positives]['url'].tolist()[:5]
    fn_urls = test_df[false_negatives]['url'].tolist()[:5]
    
    print(f"\n❌ Sample False Positives ({sum(false_positives)} total):")
    for i, url in enumerate(fp_urls, 1):
        print(f"   {i}. {url}")
    
    print(f"\n❌ Sample False Negatives ({sum(false_negatives)} total):")
    for i, url in enumerate(fn_urls, 1):
        print(f"   {i}. {url}")
    
    print("\n✅ Evaluation complete!")


if __name__ == "__main__":
    main()
