"""
Quick script to retrain Gradient Boosting model with current scikit-learn version
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import pandas as pd
import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report
from baseline_models import URLFeatureExtractor

print("="*70)
print("🔄 Retraining Gradient Boosting Model")
print("="*70)

# Load training data
print("\n📥 Loading training data...")
train_df = pd.read_csv('data/processed/train.csv')
val_df = pd.read_csv('data/processed/val.csv')

print(f"   Training set: {len(train_df)} URLs")
print(f"   Validation set: {len(val_df)} URLs")

# Extract features
print("\n🔧 Extracting features...")
feature_extractor = URLFeatureExtractor()

print("   Training set features...")
X_train = []
for i, url in enumerate(train_df['url']):
    features_dict = feature_extractor.extract_features(url)
    X_train.append(list(features_dict.values()))
    if (i + 1) % 10000 == 0:
        print(f"      {i+1}/{len(train_df)} URLs...")

print("   Validation set features...")
X_val = []
for i, url in enumerate(val_df['url']):
    features_dict = feature_extractor.extract_features(url)
    X_val.append(list(features_dict.values()))
    if (i + 1) % 2000 == 0:
        print(f"      {i+1}/{len(val_df)} URLs...")

X_train = np.array(X_train)
X_val = np.array(X_val)
y_train = train_df['label'].values
y_val = val_df['label'].values

print(f"\n   Features shape: {X_train.shape}")

# Train Gradient Boosting
print("\n🌲 Training Gradient Boosting Classifier...")
gb_model = GradientBoostingClassifier(
    n_estimators=100,
    max_depth=10,
    learning_rate=0.1,
    random_state=42,
    verbose=1
)

gb_model.fit(X_train, y_train)

# Evaluate
print("\n📊 Evaluating on validation set...")
y_pred = gb_model.predict(X_val)
accuracy = accuracy_score(y_val, y_pred)
print(f"\n   Validation Accuracy: {accuracy*100:.2f}%")
print("\n", classification_report(y_val, y_pred, target_names=['Safe', 'Phishing']))

# Save model
print("\n💾 Saving model...")
joblib.dump(gb_model, 'models/gradient_boosting.pkl')
print("✅ Model saved to models/gradient_boosting.pkl (using joblib)")
print("\n🎉 Retraining complete!")
print("\nYou can now run: python scripts/generate_results.py")
