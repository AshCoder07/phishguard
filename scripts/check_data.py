import pandas as pd

# Load the collected data
df = pd.read_csv('data/raw/combined_raw_data.csv')

print("=" * 60)
print("📊 DATA COLLECTION RESULTS")
print("=" * 60)
print(f"\n✅ Total URLs collected: {len(df)}")
print(f"\n📍 Breakdown:")
print(f"   - Phishing URLs: {len(df[df['label'] == 1])} ({len(df[df['label'] == 1])/len(df)*100:.1f}%)")
print(f"   - Legitimate URLs: {len(df[df['label'] == 0])} ({len(df[df['label'] == 0])/len(df)*100:.1f}%)")

print(f"\n📋 Columns: {list(df.columns)}")

print(f"\n📄 First 5 rows:")
print(df.head().to_string())

print(f"\n💾 File size: {3922928 / (1024*1024):.2f} MB")
print(f"\n✅ Data collection successful!")
print("=" * 60)
