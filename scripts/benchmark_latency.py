"""
PhishGuard - Latency Benchmark
Measures inference time for each component
"""

import sys
import os
import time
import numpy as np
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import torch
from transformers import DistilBertTokenizer
import joblib
from train_distilbert import PhishGuardDistilBERT
from baseline_models import URLFeatureExtractor
from whitelist import is_whitelisted
from feedback_manager import FeedbackManager


class LatencyBenchmark:
    """Benchmark latency for all PhishGuard components."""
    
    def __init__(self):
        """Initialize models and components."""
        print("🔧 Loading models...")
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"   Device: {self.device}")
        
        # Load DistilBERT
        self.tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
        self.dl_model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
        checkpoint = torch.load('../models/phishguard_distilbert_best.pt', map_location=self.device)
        self.dl_model.load_state_dict(checkpoint['model_state_dict'])
        self.dl_model.to(self.device)
        self.dl_model.eval()
        
        # Load Gradient Boosting
        self.gb_model = joblib.load('../models/gradient_boosting.pkl')
        self.feature_extractor = URLFeatureExtractor()
        
        # Feedback manager
        self.feedback_manager = FeedbackManager()
        
        print("✅ Models loaded!\n")
    
    def benchmark_whitelist(self, urls, iterations=100):
        """Benchmark whitelist lookup."""
        times = []
        
        for _ in range(iterations):
            for url in urls:
                start = time.perf_counter()
                is_whitelisted(url)
                elapsed = (time.perf_counter() - start) * 1000
                times.append(elapsed)
        
        return np.mean(times), np.std(times)
    
    def benchmark_tokenization(self, urls, iterations=50):
        """Benchmark DistilBERT tokenization."""
        times = []
        
        for _ in range(iterations):
            for url in urls:
                start = time.perf_counter()
                encoding = self.tokenizer.encode_plus(
                    url,
                    add_special_tokens=True,
                    max_length=256,
                    padding='max_length',
                    truncation=True,
                    return_attention_mask=True,
                    return_tensors='pt'
                )
                elapsed = (time.perf_counter() - start) * 1000
                times.append(elapsed)
        
        return np.mean(times), np.std(times)
    
    def benchmark_distilbert_inference(self, urls, iterations=50):
        """Benchmark DistilBERT GPU/CPU inference."""
        times = []
        
        with torch.no_grad():
            for _ in range(iterations):
                for url in urls:
                    # Tokenize
                    encoding = self.tokenizer.encode_plus(
                        url,
                        add_special_tokens=True,
                        max_length=256,
                        padding='max_length',
                        truncation=True,
                        return_attention_mask=True,
                        return_tensors='pt'
                    )
                    
                    input_ids = encoding['input_ids'].to(self.device)
                    attention_mask = encoding['attention_mask'].to(self.device)
                    
                    # Time inference only
                    start = time.perf_counter()
                    logits = self.dl_model(input_ids, attention_mask)
                    probabilities = torch.softmax(logits, dim=1)
                    _ = float(probabilities[0][1].item())
                    elapsed = (time.perf_counter() - start) * 1000
                    times.append(elapsed)
        
        return np.mean(times), np.std(times)
    
    def benchmark_gradient_boosting(self, urls, iterations=100):
        """Benchmark Gradient Boosting inference."""
        times = []
        
        for _ in range(iterations):
            for url in urls:
                start = time.perf_counter()
                features_dict = self.feature_extractor.extract_features(url)
                features = list(features_dict.values())
                gb_proba = self.gb_model.predict_proba([features])[0]
                _ = float(gb_proba[1])
                elapsed = (time.perf_counter() - start) * 1000
                times.append(elapsed)
        
        return np.mean(times), np.std(times)
    
    def benchmark_voting_logic(self, iterations=1000):
        """Benchmark voting logic computation."""
        times = []
        
        for _ in range(iterations):
            # Simulate voting logic
            dl_prob = 0.85
            gb_prob = 0.78
            threshold = 0.7
            
            start = time.perf_counter()
            is_phishing = (dl_prob > threshold) and (gb_prob > threshold)
            confidence = min(dl_prob, gb_prob) if is_phishing else max(1-dl_prob, 1-gb_prob)
            combined_prob = (dl_prob + gb_prob) / 2
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)
        
        return np.mean(times), np.std(times)
    
    def benchmark_database_logging(self, urls, iterations=20):
        """Benchmark database logging."""
        times = []
        
        for _ in range(iterations):
            for url in urls:
                result = {
                    'url': url,
                    'is_phishing': False,
                    'confidence': 0.95,
                    'phishing_probability': 0.05,
                    'method': 'benchmark_test'
                }
                
                start = time.perf_counter()
                self.feedback_manager.log_prediction(url, result, '127.0.0.1')
                elapsed = (time.perf_counter() - start) * 1000
                times.append(elapsed)
        
        return np.mean(times), np.std(times)
    
    def run_full_benchmark(self):
        """Run complete benchmark suite."""
        print("=" * 80)
        print("🚀 PhishGuard Latency Benchmark")
        print("=" * 80)
        
        # Test URLs
        test_urls = [
            "https://www.google.com/search?q=test",
            "https://secure-paypal-verify.com/login.php?id=12345",
            "https://github.com/user/repo/issues/42",
            "http://suspicious-site.tk/phishing.html"
        ]
        
        print(f"\n📊 Running benchmarks...")
        print(f"   Test URLs: {len(test_urls)}")
        print(f"   Device: {self.device}\n")
        
        # Benchmark each component
        components = {}
        
        print("⚡ Whitelist Check...")
        avg, std = self.benchmark_whitelist(test_urls[:2])
        components['Whitelist Check'] = {'time': avg, 'std': std}
        print(f"   {avg:.3f}ms ± {std:.3f}ms")
        
        print("\n⚡ DistilBERT Tokenization...")
        avg, std = self.benchmark_tokenization(test_urls)
        components['DistilBERT Tokenization'] = {'time': avg, 'std': std}
        print(f"   {avg:.2f}ms ± {std:.2f}ms")
        
        print("\n⚡ DistilBERT Inference...")
        avg, std = self.benchmark_distilbert_inference(test_urls)
        components['DistilBERT Inference'] = {'time': avg, 'std': std}
        print(f"   {avg:.2f}ms ± {std:.2f}ms")
        
        print("\n⚡ Gradient Boosting...")
        avg, std = self.benchmark_gradient_boosting(test_urls)
        components['Gradient Boosting'] = {'time': avg, 'std': std}
        print(f"   {avg:.2f}ms ± {std:.2f}ms")
        
        print("\n⚡ Voting Logic...")
        avg, std = self.benchmark_voting_logic()
        components['Voting Logic'] = {'time': avg, 'std': std}
        print(f"   {avg:.4f}ms ± {std:.4f}ms")
        
        print("\n⚡ Database Logging...")
        avg, std = self.benchmark_database_logging(test_urls[:2], iterations=10)
        components['Database Logging'] = {'time': avg, 'std': std}
        print(f"   {avg:.2f}ms ± {std:.2f}ms")
        
        # Calculate totals
        ml_path_time = (
            components['DistilBERT Tokenization']['time'] +
            components['DistilBERT Inference']['time'] +
            components['Gradient Boosting']['time'] +
            components['Voting Logic']['time'] +
            components['Database Logging']['time']
        )
        
        whitelist_path_time = (
            components['Whitelist Check']['time'] +
            components['Database Logging']['time']
        )
        
        # Print summary table
        self._print_summary_table(components, ml_path_time, whitelist_path_time)
    
    def _print_summary_table(self, components, ml_total, whitelist_total):
        """Print formatted summary table."""
        print("\n" + "=" * 80)
        print("📊 LATENCY BREAKDOWN")
        print("=" * 80)
        print(f"{'Component':<30} {'Time (ms)':<15} {'Percentage':<15} {'Visual':<20}")
        print("-" * 80)
        
        # Calculate percentages based on ML path
        for name, data in components.items():
            time_ms = data['time']
            percentage = (time_ms / ml_total) * 100
            bar_length = int(percentage / 5)  # Scale for visualization
            visual = '▓' * bar_length
            
            print(f"{name:<30} {time_ms:>8.2f}ms      {percentage:>6.1f}%        {visual:<20}")
        
        print("-" * 80)
        print(f"{'TOTAL (Whitelist Path)':<30} {whitelist_total:>8.2f}ms      {'Fast':<15} {'⚡ Express':<20}")
        print(f"{'TOTAL (ML Path)':<30} {ml_total:>8.2f}ms      {'100.0%':<15} {'🧠 Full AI':<20}")
        print("=" * 80)
        
        # Performance summary
        print("\n⚡ PERFORMANCE SUMMARY:")
        print(f"   • Whitelist Hit: ~{whitelist_total:.1f}ms (fast path)")
        print(f"   • ML Prediction: ~{ml_total:.1f}ms (full analysis)")
        print(f"   • Bottleneck: DistilBERT inference ({components['DistilBERT Inference']['time']:.1f}ms)")
        print(f"   • Device: {self.device.type.upper()}")
        
        if self.device.type == 'cuda':
            print(f"   • GPU Acceleration: ✅ Enabled")
        else:
            print(f"   • CPU Mode: Slower inference expected")
        
        print(f"\n💡 OPTIMIZATION TIPS:")
        if ml_total > 100:
            print(f"   ⚠️  Total latency ({ml_total:.0f}ms) exceeds 100ms target")
            if self.device.type == 'cpu':
                print(f"   → Consider GPU acceleration (10-20x speedup)")
            print(f"   → Expand whitelist to reduce ML path usage")
            print(f"   → Consider model quantization (INT8)")
        else:
            print(f"   ✅ Target achieved: <100ms per prediction!")
            print(f"   → Latency well within acceptable range")


def main():
    """Main benchmark function."""
    try:
        benchmark = LatencyBenchmark()
        benchmark.run_full_benchmark()
        
        print("\n✅ Benchmark complete!")
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: Model files not found")
        print(f"   {e}")
        print(f"\n   Please ensure:")
        print(f"   1. DistilBERT model exists: models/phishguard_distilbert_best.pt")
        print(f"   2. Gradient Boosting model exists: models/gradient_boosting.pkl")
        print(f"   3. Run from project root or scripts/ directory")
        
    except Exception as e:
        print(f"\n❌ Error during benchmark: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
