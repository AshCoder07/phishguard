import pandas as pd

print("=" * 60)
print("📊 PROCESSED DATASET VERIFICATION")
print("=" * 60)

# Load datasets
train = pd.read_csv('data/processed/train.csv')
val = pd.read_csv('data/processed/val.csv')
test = pd.read_csv('data/processed/test.csv')

# Training set
print(f"\n📈 Training Set: {len(train)} URLs")
print(f"   - Phishing: {len(train[train['label'] == 1])} ({len(train[train['label'] == 1])/len(train)*100:.1f}%)")
print(f"   - Legitimate: {len(train[train['label'] == 0])} ({len(train[train['label'] == 0])/len(train)*100:.1f}%)")

# Validation set
print(f"\n📊 Validation Set: {len(val)} URLs")
print(f"   - Phishing: {len(val[val['label'] == 1])} ({len(val[val['label'] == 1])/len(val)*100:.1f}%)")
print(f"   - Legitimate: {len(val[val['label'] == 0])} ({len(val[val['label'] == 0])/len(val)*100:.1f}%)")

# Test set
print(f"\n🧪 Test Set: {len(test)} URLs")
print(f"   - Phishing: {len(test[test['label'] == 1])} ({len(test[test['label'] == 1])/len(test)*100:.1f}%)")
print(f"   - Legitimate: {len(test[test['label'] == 0])} ({len(test[test['label'] == 0])/len(test)*100:.1f}%)")

# Total
total = len(train) + len(val) + len(test)
print(f"\n✅ Total URLs across all sets: {total}")

# Sample data
print("\n📋 Sample from Training Set:")
print(train.head(5)[['url', 'label', 'source']].to_string(index=False))

print("\n" + "=" * 60)
print("✅ All datasets ready for model training!")
print("=" * 60)
