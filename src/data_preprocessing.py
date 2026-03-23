"""
PhishGuard - Data Preprocessing Module
Cleans and prepares data for model training
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, List
from urllib.parse import urlparse
import re
from sklearn.model_selection import train_test_split


class DataPreprocessor:
    """Preprocess and clean URL data for training."""
    
    def __init__(self, raw_data_path: str = "data/raw/combined_raw_data.csv",
                 output_dir: str = "data/processed"):
        """
        Initialize the preprocessor.
        
        Args:
            raw_data_path: Path to raw data CSV
            output_dir: Directory to save processed data
        """
        self.raw_data_path = Path(raw_data_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def load_data(self) -> pd.DataFrame:
        """Load raw data from CSV."""
        print(f"📂 Loading data from {self.raw_data_path}...")
        df = pd.read_csv(self.raw_data_path)
        print(f"✅ Loaded {len(df)} URLs")
        return df
    
    def clean_url(self, url: str) -> str:
        """
        Clean a single URL.
        
        Args:
            url: Raw URL string
            
        Returns:
            Cleaned URL string
        """
        if pd.isna(url):
            return ""
        
        # Convert to string and strip whitespace
        url = str(url).strip()
        
        # Lowercase
        url = url.lower()
        
        # Remove trailing slash
        url = url.rstrip('/')
        
        return url
    
    def remove_protocol(self, url: str, keep_protocol: bool = True) -> str:
        """
        Optionally remove protocol from URL.
        
        Args:
            url: URL string
            keep_protocol: Whether to keep the protocol
            
        Returns:
            URL with or without protocol
        """
        if not keep_protocol:
            url = re.sub(r'^https?://', '', url)
            url = re.sub(r'^www\.', '', url)
        return url
    
    def extract_url_features(self, url: str) -> dict:
        """
        Extract features from URL for analysis.
        
        Args:
            url: URL string
            
        Returns:
            Dictionary of URL features
        """
        try:
            parsed = urlparse(url)
            
            features = {
                'length': len(url),
                'domain_length': len(parsed.netloc),
                'path_length': len(parsed.path),
                'num_dots': url.count('.'),
                'num_hyphens': url.count('-'),
                'num_underscores': url.count('_'),
                'num_slashes': url.count('/'),
                'num_digits': sum(c.isdigit() for c in url),
                'num_special_chars': len(re.findall(r'[^a-zA-Z0-9]', url)),
                'has_ip': bool(re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', parsed.netloc)),
                'has_at_symbol': '@' in url,
                'has_double_slash_redirect': '//' in parsed.path,
                'tld': parsed.netloc.split('.')[-1] if '.' in parsed.netloc else '',
            }
            
            return features
        except:
            return {}
    
    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove duplicate URLs.
        
        Args:
            df: DataFrame with URL data
            
        Returns:
            DataFrame without duplicates
        """
        print("🔍 Removing duplicates...")
        original_count = len(df)
        df = df.drop_duplicates(subset=['url'], keep='first')
        removed_count = original_count - len(df)
        print(f"✅ Removed {removed_count} duplicates ({len(df)} remaining)")
        return df
    
    def remove_invalid_urls(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove invalid or empty URLs.
        
        Args:
            df: DataFrame with URL data
            
        Returns:
            DataFrame with valid URLs only
        """
        print("🔍 Removing invalid URLs...")
        original_count = len(df)
        
        # Remove empty URLs
        df = df[df['url'].notna()]
        df = df[df['url'].str.len() > 0]
        
        # Remove URLs that are too long (DistilBERT limit)
        df = df[df['url'].str.len() <= 512]
        
        # Remove URLs without proper domain
        df = df[df['url'].str.contains(r'[a-zA-Z0-9]', regex=True)]
        
        removed_count = original_count - len(df)
        print(f"✅ Removed {removed_count} invalid URLs ({len(df)} remaining)")
        return df
    
    def balance_dataset(self, df: pd.DataFrame, balance_ratio: float = 1.0) -> pd.DataFrame:
        """
        Balance the dataset (equal phishing and legitimate samples).
        
        Args:
            df: DataFrame with URL data
            balance_ratio: Ratio of phishing to legitimate (1.0 = equal)
            
        Returns:
            Balanced DataFrame
        """
        print("⚖️  Balancing dataset...")
        
        phishing = df[df['label'] == 1]
        legitimate = df[df['label'] == 0]
        
        print(f"   Before: {len(phishing)} phishing, {len(legitimate)} legitimate")
        
        # Calculate target counts
        if len(phishing) < len(legitimate):
            target_count = int(len(phishing) / balance_ratio)
            legitimate = legitimate.sample(n=target_count, random_state=42)
        else:
            target_count = int(len(legitimate) * balance_ratio)
            phishing = phishing.sample(n=target_count, random_state=42)
        
        # Combine and shuffle
        df = pd.concat([phishing, legitimate], ignore_index=True)
        df = df.sample(frac=1, random_state=42).reset_index(drop=True)
        
        print(f"   After: {len(df[df['label'] == 1])} phishing, {len(df[df['label'] == 0])} legitimate")
        
        return df
    
    def create_splits(self, df: pd.DataFrame, 
                     train_size: float = 0.7,
                     val_size: float = 0.15,
                     test_size: float = 0.15,
                     random_state: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Split data into train, validation, and test sets.
        
        Args:
            df: DataFrame with URL data
            train_size: Proportion for training set
            val_size: Proportion for validation set
            test_size: Proportion for test set
            random_state: Random seed for reproducibility
            
        Returns:
            Tuple of (train_df, val_df, test_df)
        """
        print("\n📊 Creating train/val/test splits...")
        
        # Verify proportions sum to 1.0
        assert abs(train_size + val_size + test_size - 1.0) < 0.01, "Sizes must sum to 1.0"
        
        # First split: train vs (val + test)
        train_df, temp_df = train_test_split(
            df, 
            test_size=(val_size + test_size),
            random_state=random_state,
            stratify=df['label']  # Maintain label distribution
        )
        
        # Second split: val vs test
        val_ratio = val_size / (val_size + test_size)
        val_df, test_df = train_test_split(
            temp_df,
            test_size=(1 - val_ratio),
            random_state=random_state,
            stratify=temp_df['label']
        )
        
        print(f"\n   Train set: {len(train_df)} ({train_size*100:.1f}%)")
        print(f"     - Phishing: {len(train_df[train_df['label'] == 1])}")
        print(f"     - Legitimate: {len(train_df[train_df['label'] == 0])}")
        
        print(f"\n   Validation set: {len(val_df)} ({val_size*100:.1f}%)")
        print(f"     - Phishing: {len(val_df[val_df['label'] == 1])}")
        print(f"     - Legitimate: {len(val_df[val_df['label'] == 0])}")
        
        print(f"\n   Test set: {len(test_df)} ({test_size*100:.1f}%)")
        print(f"     - Phishing: {len(test_df[test_df['label'] == 1])}")
        print(f"     - Legitimate: {len(test_df[test_df['label'] == 0])}")
        
        return train_df, val_df, test_df
    
    def preprocess_pipeline(self, keep_protocol: bool = True,
                          balance_data: bool = True,
                          save_splits: bool = True) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Complete preprocessing pipeline.
        
        Args:
            keep_protocol: Whether to keep http:// prefix
            balance_data: Whether to balance phishing/legitimate ratio
            save_splits: Whether to save splits to CSV files
            
        Returns:
            Tuple of (train_df, val_df, test_df)
        """
        print("=" * 60)
        print("🚀 Starting Data Preprocessing Pipeline")
        print("=" * 60)
        
        # Load data
        df = self.load_data()
        
        # Clean URLs
        print("\n🧹 Cleaning URLs...")
        df['url'] = df['url'].apply(self.clean_url)
        df['url'] = df['url'].apply(lambda x: self.remove_protocol(x, keep_protocol))
        
        # Remove duplicates and invalid URLs
        df = self.remove_duplicates(df)
        df = self.remove_invalid_urls(df)
        
        # Balance dataset
        if balance_data:
            df = self.balance_dataset(df)
        
        # Create splits
        train_df, val_df, test_df = self.create_splits(df)
        
        # Save splits
        if save_splits:
            print("\n💾 Saving processed data...")
            train_df.to_csv(self.output_dir / "train.csv", index=False)
            val_df.to_csv(self.output_dir / "val.csv", index=False)
            test_df.to_csv(self.output_dir / "test.csv", index=False)
            print(f"   Saved to {self.output_dir}/")
        
        print("\n" + "=" * 60)
        print("✅ Preprocessing Complete!")
        print("=" * 60)
        
        return train_df, val_df, test_df


def main():
    """Main function to run preprocessing."""
    preprocessor = DataPreprocessor(
        raw_data_path="data/raw/combined_raw_data.csv",
        output_dir="data/processed"
    )
    
    train_df, val_df, test_df = preprocessor.preprocess_pipeline(
        keep_protocol=True,
        balance_data=True,
        save_splits=True
    )
    
    print("\n📁 Processed files are in 'data/processed' directory")
    print("   - train.csv")
    print("   - val.csv")
    print("   - test.csv")


if __name__ == "__main__":
    main()
