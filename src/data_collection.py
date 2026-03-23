"""
PhishGuard - Data Collection Module
Collects phishing URLs from PhishTank and legitimate URLs from various sources
"""

import requests
import pandas as pd
import time
from pathlib import Path
from typing import List, Dict
import json
from datetime import datetime


class DataCollector:
    """Collects phishing and legitimate URLs from various sources."""
    
    def __init__(self, data_dir: str = "data/raw"):
        """
        Initialize the data collector.
        
        Args:
            data_dir: Directory to save collected data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
    def collect_phishtank_urls(self, max_urls: int = 30000) -> pd.DataFrame:
        """
        Collect phishing URLs from PhishTank.
        
        Args:
            max_urls: Maximum number of URLs to collect
            
        Returns:
            DataFrame with columns: url, label, source, timestamp
        """
        print("📥 Collecting phishing URLs from PhishTank...")
        
        try:
            # PhishTank API endpoint
            url = "http://data.phishtank.com/data/online-valid.json"
            
            print(f"Downloading from {url}...")
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            
            # Parse JSON
            data = response.json()
            print(f"✅ Downloaded {len(data)} phishing URLs")
            
            # Extract URLs
            urls = []
            for entry in data[:max_urls]:
                urls.append({
                    'url': entry.get('url', ''),
                    'label': 1,  # 1 = phishing
                    'source': 'phishtank',
                    'timestamp': datetime.now().isoformat(),
                    'phish_id': entry.get('phish_id', ''),
                    'verified': entry.get('verified', ''),
                    'submission_time': entry.get('submission_time', '')
                })
            
            df = pd.DataFrame(urls)
            
            # Save to CSV
            output_path = self.data_dir / "phishing_urls.csv"
            df.to_csv(output_path, index=False)
            print(f"💾 Saved {len(df)} phishing URLs to {output_path}")
            
            return df
            
        except Exception as e:
            print(f"❌ Error collecting PhishTank data: {e}")
            print("⚠️  Note: PhishTank may require API key or have rate limits")
            print("💡 Alternative: Download manually from http://phishtank.com/developer_info.php")
            return pd.DataFrame()
    
    def collect_openphish_urls(self, max_urls: int = 10000) -> pd.DataFrame:
        """
        Collect phishing URLs from OpenPhish feed.
        
        Args:
            max_urls: Maximum number of URLs to collect
            
        Returns:
            DataFrame with phishing URLs
        """
        print("📥 Collecting phishing URLs from OpenPhish...")
        
        try:
            url = "https://openphish.com/feed.txt"
            
            print(f"Downloading from {url}...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse URLs (one per line)
            urls = response.text.strip().split('\n')[:max_urls]
            
            df = pd.DataFrame({
                'url': urls,
                'label': 1,  # 1 = phishing
                'source': 'openphish',
                'timestamp': datetime.now().isoformat()
            })
            
            print(f"✅ Collected {len(df)} phishing URLs from OpenPhish")
            return df
            
        except Exception as e:
            print(f"❌ Error collecting OpenPhish data: {e}")
            return pd.DataFrame()
    
    def collect_alexa_top_sites(self, top_n: int = 30000) -> pd.DataFrame:
        """
        Collect legitimate URLs from Alexa Top Sites (or similar ranking).
        
        Note: Alexa ranking was discontinued. Alternative sources:
        - Tranco List: https://tranco-list.eu/
        - Majestic Million: https://majestic.com/reports/majestic-million
        
        Args:
            top_n: Number of top sites to collect
            
        Returns:
            DataFrame with legitimate URLs
        """
        print("📥 Collecting legitimate URLs from top sites...")
        
        # Using Tranco List as alternative to Alexa
        try:
            # Tranco provides a daily updated list of top domains
            url = "https://tranco-list.eu/top-1m.csv.zip"
            
            print(f"Downloading from Tranco List...")
            print("⚠️  This may take a few minutes...")
            
            # Download and read CSV directly
            df = pd.read_csv(url, names=['rank', 'domain'], compression='zip')
            
            # Take top N
            df = df.head(top_n)
            
            # Create URLs
            df['url'] = 'https://' + df['domain']
            df['label'] = 0  # 0 = legitimate
            df['source'] = 'tranco'
            df['timestamp'] = datetime.now().isoformat()
            
            # Select relevant columns
            df = df[['url', 'label', 'source', 'timestamp', 'rank', 'domain']]
            
            # Save to CSV
            output_path = self.data_dir / "legitimate_urls.csv"
            df.to_csv(output_path, index=False)
            print(f"💾 Saved {len(df)} legitimate URLs to {output_path}")
            
            return df
            
        except Exception as e:
            print(f"❌ Error collecting legitimate URLs: {e}")
            print("💡 Alternative: Use Majestic Million or manual collection")
            return pd.DataFrame()
    
    def create_sample_data(self, n_phishing: int = 100, n_legitimate: int = 100) -> pd.DataFrame:
        """
        Create sample data for testing (when APIs are unavailable).
        
        Args:
            n_phishing: Number of sample phishing URLs
            n_legitimate: Number of sample legitimate URLs
            
        Returns:
            DataFrame with sample URLs
        """
        print("⚠️  Creating sample data for testing...")
        
        # Sample phishing patterns
        phishing_samples = [
            f"http://paypa1-verify{i}.tk/login" for i in range(n_phishing // 10)
        ] + [
            f"http://secure-amazon{i}.ml/account" for i in range(n_phishing // 10)
        ] + [
            f"http://bank-update{i}.ga/verify" for i in range(n_phishing // 10)
        ] + [
            f"http://apple-id-locked{i}.cf/unlock" for i in range(n_phishing // 10)
        ] + [
            f"http://microsoft-security{i}.gq/alert" for i in range(n_phishing // 10)
        ] + [
            f"http://google-security{i}.tk/warning" for i in range(n_phishing // 10)
        ] + [
            f"http://netflix-billing{i}.ml/update" for i in range(n_phishing // 10)
        ] + [
            f"http://facebook-security{i}.ga/verify" for i in range(n_phishing // 10)
        ] + [
            f"http://instagram-support{i}.cf/help" for i in range(n_phishing // 10)
        ] + [
            f"http://whatsapp-verify{i}.gq/confirm" for i in range(n_phishing // 10)
        ]
        
        # Sample legitimate URLs
        legitimate_samples = [
            "https://google.com", "https://youtube.com", "https://facebook.com",
            "https://amazon.com", "https://wikipedia.org", "https://twitter.com",
            "https://instagram.com", "https://linkedin.com", "https://netflix.com",
            "https://microsoft.com", "https://apple.com", "https://github.com",
            "https://stackoverflow.com", "https://reddit.com", "https://ebay.com"
        ] * (n_legitimate // 15 + 1)
        legitimate_samples = legitimate_samples[:n_legitimate]
        
        # Create DataFrames
        phishing_df = pd.DataFrame({
            'url': phishing_samples[:n_phishing],
            'label': 1,
            'source': 'sample',
            'timestamp': datetime.now().isoformat()
        })
        
        legitimate_df = pd.DataFrame({
            'url': legitimate_samples,
            'label': 0,
            'source': 'sample',
            'timestamp': datetime.now().isoformat()
        })
        
        # Combine
        df = pd.concat([phishing_df, legitimate_df], ignore_index=True)
        
        print(f"✅ Created {len(phishing_df)} phishing + {len(legitimate_df)} legitimate sample URLs")
        
        return df
    
    def collect_all(self, phishing_target: int = 30000, legitimate_target: int = 30000,
                    use_sample: bool = False) -> pd.DataFrame:
        """
        Collect all data from multiple sources.
        
        Args:
            phishing_target: Target number of phishing URLs
            legitimate_target: Target number of legitimate URLs
            use_sample: If True, use sample data instead of real APIs
            
        Returns:
            Combined DataFrame with all collected URLs
        """
        print("=" * 60)
        print("🚀 Starting Data Collection")
        print("=" * 60)
        
        if use_sample:
            df = self.create_sample_data(n_phishing=phishing_target, n_legitimate=legitimate_target)
        else:
            # Collect phishing URLs
            phishing_dfs = []
            
            # Try PhishTank
            phishtank_df = self.collect_phishtank_urls(max_urls=phishing_target)
            if not phishtank_df.empty:
                phishing_dfs.append(phishtank_df)
            
            # Try OpenPhish if we need more
            if sum(len(df) for df in phishing_dfs) < phishing_target:
                openphish_df = self.collect_openphish_urls(max_urls=phishing_target)
                if not openphish_df.empty:
                    phishing_dfs.append(openphish_df)
            
            # Collect legitimate URLs
            legitimate_df = self.collect_alexa_top_sites(top_n=legitimate_target)
            
            # Combine all
            all_dfs = phishing_dfs + [legitimate_df] if not legitimate_df.empty else phishing_dfs
            
            if not all_dfs:
                print("⚠️  No data collected from APIs. Using sample data instead.")
                df = self.create_sample_data(n_phishing=phishing_target, n_legitimate=legitimate_target)
            else:
                df = pd.concat(all_dfs, ignore_index=True)
        
        # Save combined dataset
        output_path = self.data_dir / "combined_raw_data.csv"
        df.to_csv(output_path, index=False)
        
        print("\n" + "=" * 60)
        print("📊 Data Collection Summary")
        print("=" * 60)
        print(f"Total URLs collected: {len(df)}")
        print(f"Phishing URLs: {len(df[df['label'] == 1])}")
        print(f"Legitimate URLs: {len(df[df['label'] == 0])}")
        print(f"Saved to: {output_path}")
        print("=" * 60)
        
        return df


def main():
    """Main function to run data collection."""
    collector = DataCollector(data_dir="data/raw")
    
    # Start with sample data for quick testing
    # Set use_sample=False when ready to collect real data
    df = collector.collect_all(
        phishing_target=30000,
        legitimate_target=30000,
        use_sample=False  # Change to False for real data collection
    )
    
    print("\n✅ Data collection complete!")
    print(f"📁 Check the 'data/raw' directory for output files")


if __name__ == "__main__":
    main()
