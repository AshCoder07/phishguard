"""
Train PhishGuard on FULL dataset (41,732 URLs)
This will take ~10 hours but achieves best accuracy
"""

print("🚀 Starting FULL dataset training...")
print("⏱️  Expected time: ~10 hours on GTX 1650")
print("💡 You can run this overnight")
print("\nCommand: python src/train_distilbert.py\n")

import subprocess
import sys

# Confirm before starting
response = input("Start 10-hour training? (yes/no): ").lower()

if response == 'yes':
    print("\n🔥 Starting training...\n")
    subprocess.run([sys.executable, "src/train_distilbert.py"])
else:
    print("❌ Cancelled. Run manually: python src/train_distilbert.py")
