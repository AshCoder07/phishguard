"""
PhishGuard - Baseline Models Module
Train Random Forest and XGBoost classifiers on URL features
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, classification_report
from sklearn.feature_extraction.text import TfidfVectorizer
import re
from urllib.parse import urlparse
import pickle
from pathlib import Path
import time


class URLFeatureExtractor:
    """Extract features from URLs for traditional ML models."""
    
    def __init__(self):
        self.feature_names = []
        
    def extract_features(self, url: str) -> dict:
        """
        Extract comprehensive features from a single URL.
        
        Args:
            url: URL string
            
        Returns:
            Dictionary of features
        """
        try:
            parsed = urlparse(str(url))
            
            # Basic length features
            url_length = len(url)
            domain_length = len(parsed.netloc)
            path_length = len(parsed.path)
            
            # Character counts
            num_dots = url.count('.')
            num_hyphens = url.count('-')
            num_underscores = url.count('_')
            num_slashes = url.count('/')
            num_digits = sum(c.isdigit() for c in url)
            num_letters = sum(c.isalpha() for c in url)
            num_special_chars = len(re.findall(r'[^a-zA-Z0-9]', url))
            
            # Ratios
            digit_letter_ratio = num_digits / max(num_letters, 1)
            special_char_ratio = num_special_chars / max(url_length, 1)
            
            # Suspicious patterns
            has_ip = 1 if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', parsed.netloc) else 0
            has_at_symbol = 1 if '@' in url else 0
            has_double_slash = 1 if '//' in parsed.path else 0
            
            # Protocol
            has_https = 1 if parsed.scheme == 'https' else 0
            
            # TLD features
            tld = parsed.netloc.split('.')[-1] if '.' in parsed.netloc else ''
            suspicious_tlds = ['tk', 'ml', 'ga', 'cf', 'gq', 'xyz', 'top', 'club']
            has_suspicious_tld = 1 if tld.lower() in suspicious_tlds else 0
            
            # Domain features
            num_subdomains = parsed.netloc.count('.') - 1
            
            # URL shorteners
            shorteners = ['bit.ly', 'goo.gl', 'tinyurl', 'ow.ly', 't.co', 'is.gd', 'buff.ly', 'q-r.to', 'l.ead.me']
            is_shortened = 1 if any(s in url.lower() for s in shorteners) else 0
            
            # Entropy (measure of randomness)
            entropy = self._calculate_entropy(url)
            
            features = {
                'url_length': url_length,
                'domain_length': domain_length,
                'path_length': path_length,
                'num_dots': num_dots,
                'num_hyphens': num_hyphens,
                'num_underscores': num_underscores,
                'num_slashes': num_slashes,
                'num_digits': num_digits,
                'num_letters': num_letters,
                'num_special_chars': num_special_chars,
                'digit_letter_ratio': digit_letter_ratio,
                'special_char_ratio': special_char_ratio,
                'has_ip': has_ip,
                'has_at_symbol': has_at_symbol,
                'has_double_slash': has_double_slash,
                'has_https': has_https,
                'has_suspicious_tld': has_suspicious_tld,
                'num_subdomains': num_subdomains,
                'is_shortened': is_shortened,
                'entropy': entropy,
            }
            
            return features
            
        except Exception as e:
            # Return default values if parsing fails
            return self._get_default_features()
    
    def _calculate_entropy(self, url: str) -> float:
        """Calculate Shannon entropy of URL."""
        if not url:
            return 0.0
        
        # Count character frequencies
        char_counts = {}
        for char in url:
            char_counts[char] = char_counts.get(char, 0) + 1
        
        # Calculate entropy
        entropy = 0.0
        url_len = len(url)
        for count in char_counts.values():
            prob = count / url_len
            entropy -= prob * np.log2(prob)
        
        return entropy
    
    def _get_default_features(self) -> dict:
        """Return default feature values."""
        return {
            'url_length': 0, 'domain_length': 0, 'path_length': 0,
            'num_dots': 0, 'num_hyphens': 0, 'num_underscores': 0,
            'num_slashes': 0, 'num_digits': 0, 'num_letters': 0,
            'num_special_chars': 0, 'digit_letter_ratio': 0.0,
            'special_char_ratio': 0.0, 'has_ip': 0, 'has_at_symbol': 0,
            'has_double_slash': 0, 'has_https': 0, 'has_suspicious_tld': 0,
            'num_subdomains': 0, 'is_shortened': 0, 'entropy': 0.0,
        }
    
    def extract_features_batch(self, urls: list) -> pd.DataFrame:
        """
        Extract features from multiple URLs.
        
        Args:
            urls: List of URL strings
            
        Returns:
            DataFrame with features for each URL
        """
        features_list = []
        for url in urls:
            features = self.extract_features(url)
            features_list.append(features)
        
        return pd.DataFrame(features_list)


class BaselineModels:
    """Train and evaluate baseline models."""
    
    def __init__(self, models_dir: str = "models"):
        """
        Initialize baseline models trainer.
        
        Args:
            models_dir: Directory to save trained models
        """
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.feature_extractor = URLFeatureExtractor()
        self.models = {}
        
    def prepare_features(self, df: pd.DataFrame) -> tuple:
        """
        Prepare features from URLs.
        
        Args:
            df: DataFrame with 'url' and 'label' columns
            
        Returns:
            Tuple of (X, y)
        """
        print("🔧 Extracting features from URLs...")
        X = self.feature_extractor.extract_features_batch(df['url'].tolist())
        y = df['label'].values
        
        print(f"✅ Extracted {X.shape[1]} features from {X.shape[0]} URLs")
        return X, y
    
    def train_random_forest(self, X_train, y_train, X_val=None, y_val=None):
        """Train Random Forest classifier."""
        print("\n" + "="*60)
        print("🌲 Training Random Forest Classifier")
        print("="*60)
        
        # Train model
        start_time = time.time()
        rf = RandomForestClassifier(
            n_estimators=100,
            max_depth=20,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
            verbose=0
        )
        
        rf.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        print(f"✅ Training completed in {train_time:.2f} seconds")
        
        # Evaluate on training set
        y_train_pred = rf.predict(X_train)
        train_metrics = self._calculate_metrics(y_train, y_train_pred)
        
        print("\n📊 Training Set Performance:")
        self._print_metrics(train_metrics)
        
        # Evaluate on validation set if provided
        if X_val is not None and y_val is not None:
            y_val_pred = rf.predict(X_val)
            val_metrics = self._calculate_metrics(y_val, y_val_pred)
            
            print("\n📊 Validation Set Performance:")
            self._print_metrics(val_metrics)
        
        # Feature importance
        print("\n🔍 Top 10 Most Important Features:")
        feature_importance = pd.DataFrame({
            'feature': X_train.columns,
            'importance': rf.feature_importances_
        }).sort_values('importance', ascending=False)
        
        for idx, row in feature_importance.head(10).iterrows():
            print(f"   {row['feature']}: {row['importance']:.4f}")
        
        # Save model
        model_path = self.models_dir / "random_forest.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(rf, f)
        print(f"\n💾 Model saved to {model_path}")
        
        self.models['random_forest'] = rf
        return rf, val_metrics if X_val is not None else train_metrics
    
    def train_gradient_boosting(self, X_train, y_train, X_val=None, y_val=None):
        """Train Gradient Boosting classifier (similar to XGBoost)."""
        print("\n" + "="*60)
        print("🚀 Training Gradient Boosting Classifier")
        print("="*60)
        
        # Train model
        start_time = time.time()
        gb = GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            verbose=0
        )
        
        gb.fit(X_train, y_train)
        train_time = time.time() - start_time
        
        print(f"✅ Training completed in {train_time:.2f} seconds")
        
        # Evaluate on training set
        y_train_pred = gb.predict(X_train)
        train_metrics = self._calculate_metrics(y_train, y_train_pred)
        
        print("\n📊 Training Set Performance:")
        self._print_metrics(train_metrics)
        
        # Evaluate on validation set if provided
        if X_val is not None and y_val is not None:
            y_val_pred = gb.predict(X_val)
            val_metrics = self._calculate_metrics(y_val, y_val_pred)
            
            print("\n📊 Validation Set Performance:")
            self._print_metrics(val_metrics)
        
        # Feature importance
        print("\n🔍 Top 10 Most Important Features:")
        feature_importance = pd.DataFrame({
            'feature': X_train.columns,
            'importance': gb.feature_importances_
        }).sort_values('importance', ascending=False)
        
        for idx, row in feature_importance.head(10).iterrows():
            print(f"   {row['feature']}: {row['importance']:.4f}")
        
        # Save model
        model_path = self.models_dir / "gradient_boosting.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(gb, f)
        print(f"\n💾 Model saved to {model_path}")
        
        self.models['gradient_boosting'] = gb
        return gb, val_metrics if X_val is not None else train_metrics
    
    def _calculate_metrics(self, y_true, y_pred) -> dict:
        """Calculate evaluation metrics."""
        return {
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred),
            'recall': recall_score(y_true, y_pred),
            'f1': f1_score(y_true, y_pred),
            'confusion_matrix': confusion_matrix(y_true, y_pred)
        }
    
    def _print_metrics(self, metrics: dict):
        """Print metrics in a formatted way."""
        print(f"   Accuracy:  {metrics['accuracy']:.4f} ({metrics['accuracy']*100:.2f}%)")
        print(f"   Precision: {metrics['precision']:.4f}")
        print(f"   Recall:    {metrics['recall']:.4f}")
        print(f"   F1-Score:  {metrics['f1']:.4f}")
        
        cm = metrics['confusion_matrix']
        print(f"\n   Confusion Matrix:")
        print(f"                Predicted")
        print(f"                Legit  Phish")
        print(f"   Actual Legit  {cm[0][0]:5d}  {cm[0][1]:5d}")
        print(f"          Phish  {cm[1][0]:5d}  {cm[1][1]:5d}")


def main():
    """Main function to train baseline models."""
    print("=" * 70)
    print("🚀 PhishGuard - Baseline Models Training")
    print("=" * 70)
    
    # Load data
    print("\n📥 Loading data...")
    train_df = pd.read_csv('data/processed/train.csv')
    val_df = pd.read_csv('data/processed/val.csv')
    test_df = pd.read_csv('data/processed/test.csv')
    
    print(f"   Train: {len(train_df)} URLs")
    print(f"   Validation: {len(val_df)} URLs")
    print(f"   Test: {len(test_df)} URLs")
    
    # Initialize baseline models
    baseline = BaselineModels()
    
    # Prepare features
    X_train, y_train = baseline.prepare_features(train_df)
    X_val, y_val = baseline.prepare_features(val_df)
    X_test, y_test = baseline.prepare_features(test_df)
    
    # Train Random Forest
    rf_model, rf_metrics = baseline.train_random_forest(X_train, y_train, X_val, y_val)
    
    # Train Gradient Boosting
    gb_model, gb_metrics = baseline.train_gradient_boosting(X_train, y_train, X_val, y_val)
    
    # Final test set evaluation
    print("\n" + "=" * 70)
    print("🧪 FINAL TEST SET EVALUATION")
    print("=" * 70)
    
    # Random Forest on test set
    print("\n🌲 Random Forest:")
    y_test_pred_rf = rf_model.predict(X_test)
    test_metrics_rf = baseline._calculate_metrics(y_test, y_test_pred_rf)
    baseline._print_metrics(test_metrics_rf)
    
    # Gradient Boosting on test set
    print("\n🚀 Gradient Boosting:")
    y_test_pred_gb = gb_model.predict(X_test)
    test_metrics_gb = baseline._calculate_metrics(y_test, y_test_pred_gb)
    baseline._print_metrics(test_metrics_gb)
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 BASELINE MODELS SUMMARY")
    print("=" * 70)
    print(f"\n{'Model':<25} {'Accuracy':<12} {'Precision':<12} {'Recall':<12} {'F1-Score':<12}")
    print("-" * 70)
    print(f"{'Random Forest':<25} {test_metrics_rf['accuracy']:>10.2%}  {test_metrics_rf['precision']:>10.4f}  {test_metrics_rf['recall']:>10.4f}  {test_metrics_rf['f1']:>10.4f}")
    print(f"{'Gradient Boosting':<25} {test_metrics_gb['accuracy']:>10.2%}  {test_metrics_gb['precision']:>10.4f}  {test_metrics_gb['recall']:>10.4f}  {test_metrics_gb['f1']:>10.4f}")
    print("-" * 70)
    print(f"\n🎯 Target for DistilBERT: ≥96% accuracy")
    print(f"✅ Baselines established! These are the benchmarks to beat.")
    print("=" * 70)


if __name__ == "__main__":
    main()
