"""
Integrate PhishTank data with existing legitimate URLs
"""

import pandas as pd
from datetime import datetime

print("=" * 70)
print("🔄 Integrating PhishTank Data with Legitimate URLs")
print("=" * 70)

# Load PhishTank phishing URLs
print("\n📥 Loading PhishTank data...")
phishtank_df = pd.read_csv('verified_online.csv')
print(f"   ✅ Loaded {len(phishtank_df)} phishing URLs from PhishTank")

# Extract relevant columns and format
phishing_df = pd.DataFrame({
    'url': phishtank_df['url'],
    'label': 1,  # 1 = phishing
    'source': 'phishtank',
    'timestamp': datetime.now().isoformat(),
    'phish_id': phishtank_df['phish_id'],
    'target': phishtank_df['target']
})

# Load existing legitimate URLs (from Tranco)
print("\n📥 Loading legitimate URLs...")
existing_df = pd.read_csv('data/raw/combined_raw_data.csv')
legitimate_df = existing_df[existing_df['label'] == 0].copy()
print(f"   ✅ Loaded {len(legitimate_df)} legitimate URLs")

# Take equal number of each for balanced dataset
# Let's use 30,000 of each
n_samples = 30000

print(f"\n⚖️  Creating balanced dataset with {n_samples} URLs of each type...")

# Sample phishing URLs
if len(phishing_df) > n_samples:
    phishing_sampled = phishing_df.sample(n=n_samples, random_state=42)
    print(f"   📉 Sampled {n_samples} from {len(phishing_df)} phishing URLs")
else:
    phishing_sampled = phishing_df
    print(f"   ✅ Using all {len(phishing_df)} phishing URLs")

# Sample legitimate URLs
if len(legitimate_df) > n_samples:
    legitimate_sampled = legitimate_df.sample(n=n_samples, random_state=42)
    print(f"   📉 Sampled {n_samples} from {len(legitimate_df)} legitimate URLs")
else:
    legitimate_sampled = legitimate_df
    print(f"   ✅ Using all {len(legitimate_df)} legitimate URLs")

# Combine datasets
combined_df = pd.concat([phishing_sampled, legitimate_sampled], ignore_index=True)

# Shuffle the dataset
combined_df = combined_df.sample(frac=1, random_state=42).reset_index(drop=True)

# Save to data/raw
output_path = 'data/raw/combined_raw_data.csv'
combined_df.to_csv(output_path, index=False)

print("\n" + "=" * 70)
print("📊 FINAL DATASET SUMMARY")
print("=" * 70)
print(f"\n✅ Total URLs: {len(combined_df)}")
print(f"   - Phishing: {len(combined_df[combined_df['label'] == 1])} ({len(combined_df[combined_df['label'] == 1])/len(combined_df)*100:.1f}%)")
print(f"   - Legitimate: {len(combined_df[combined_df['label'] == 0])} ({len(combined_df[combined_df['label'] == 0])/len(combined_df)*100:.1f}%)")

print(f"\n📁 Saved to: {output_path}")
print(f"💾 File size: {combined_df.memory_usage(deep=True).sum() / (1024*1024):.2f} MB")

print("\n📋 Sample phishing URLs:")
for url in combined_df[combined_df['label'] == 1]['url'].head(5).values:
    print(f"   ⚠️  {url}")

print("\n📋 Sample legitimate URLs:")
for url in combined_df[combined_df['label'] == 0]['url'].head(5).values:
    print(f"   ✅ {url}")

print("\n" + "=" * 70)
print("✅ Data integration complete!")
print("🎯 Next step: Run 'python src/data_preprocessing.py'")
print("=" * 70)
