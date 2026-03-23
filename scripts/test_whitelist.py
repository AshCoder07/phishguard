"""Quick test for whitelist function"""
import sys
sys.path.append('src')
from whitelist import is_whitelisted, LEGITIMATE_DOMAINS

print(f"Total domains in whitelist: {len(LEGITIMATE_DOMAINS)}")
print(f"medium.com in whitelist: {'medium.com' in LEGITIMATE_DOMAINS}")
print(f"naukri.com in whitelist: {'naukri.com' in LEGITIMATE_DOMAINS}")
print()

test_urls = [
    'https://medium.com',
    'https://medium.com/@rishu__2701/mastering-sliding-window',
    'https://www.medium.com/some-article',
    'https://naukri.com/code360/problem-lists/zero-to-one-sde-sheet',
    'https://www.naukri.com',
]

print("Testing whitelist function:")
print("=" * 70)
for url in test_urls:
    result = is_whitelisted(url)
    status = "✓ SAFE" if result else "✗ PHISHING"
    print(f"{status:12} | {url}")

