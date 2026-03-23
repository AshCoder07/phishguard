"""
Create smaller training dataset for quick experiments
"""
import pandas as pd

# Load full data
train_df = pd.read_csv('data/processed/train.csv')
val_df = pd.read_csv('data/processed/val.csv')
test_df = pd.read_csv('data/processed/test.csv')

# Sample 20% (balanced)
train_sample = train_df.groupby('label', group_keys=False).apply(lambda x: x.sample(frac=0.2, random_state=42))
val_sample = val_df.groupby('label', group_keys=False).apply(lambda x: x.sample(frac=0.2, random_state=42))

print(f"Original: {len(train_df)} train, {len(val_df)} val, {len(test_df)} test")
print(f"Sampled:  {len(train_sample)} train, {len(val_sample)} val, {len(test_df)} test (full)")

# Save
train_sample.to_csv('data/processed/train_quick.csv', index=False)
val_sample.to_csv('data/processed/val_quick.csv', index=False)

print("\n✅ Quick dataset created!")
print("   Train: data/processed/train_quick.csv")
print("   Val: data/processed/val_quick.csv")
print("   Use test.csv as-is for final evaluation")
print("\n⏱️  Expected training time: ~40 minutes (instead of 10 hours)")
