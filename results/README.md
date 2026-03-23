# PhishGuard Results

This directory contains all generated visualizations and metrics from model evaluations.

## Generated Files

### Visualizations (PNG Images)

1. **confusion_matrices.png** - Confusion matrices for all three models (DistilBERT, Gradient Boosting, Hybrid)
2. **metrics_comparison.png** - Bar chart comparing Accuracy, Precision, Recall, F1-Score across models
3. **latency_breakdown.png** - Bar and pie charts showing inference time breakdown
4. **roc_curves.png** - ROC curves with AUC scores for DistilBERT and Gradient Boosting
5. **precision_recall_curves.png** - Precision-Recall curves for both models
6. **error_rates.png** - False Positive and False Negative rate comparisons
7. **feature_importance.png** - Top 15 most important features for Gradient Boosting model

### Metrics Summary

- **metrics_summary.txt** - Complete text summary of all metrics (accuracy, precision, recall, F1, FP/FN rates, confusion matrices, latency)

## How to Generate

Run the results generation script:

```powershell
# Full test set (~9,000 URLs, takes 5-10 minutes)
python scripts/generate_results.py

# Quick sample (e.g., 500 URLs)
python scripts/generate_results.py --sample 500

# Custom output directory
python scripts/generate_results.py --output-dir results/experiment_1
```

## Viewing Results

All images are saved in high resolution (300 DPI) and can be:
- Viewed directly in Windows Explorer
- Included in presentations/reports
- Analyzed for model performance insights

## Results Update

To regenerate results with latest model weights:
1. Ensure models are trained: `models/phishguard_distilbert_best.pt` and `models/gradient_boosting.pkl`
2. Run: `python scripts/generate_results.py`
3. Results will be saved to this directory (existing files will be overwritten)
