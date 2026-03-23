"""Check GPU availability for PyTorch"""
import torch

print("=" * 60)
print("🔍 GPU Check")
print("=" * 60)
print(f"PyTorch Version: {torch.__version__}")
print(f"CUDA Available: {torch.cuda.is_available()}")

if torch.cuda.is_available():
    print(f"CUDA Version: {torch.version.cuda}")
    print(f"GPU Count: {torch.cuda.device_count()}")
    print(f"GPU Device: {torch.cuda.get_device_name(0)}")
    print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
else:
    print("\n⚠️  CUDA not available!")
    print("   Possible reasons:")
    print("   1. No NVIDIA GPU installed")
    print("   2. PyTorch CPU-only version installed")
    print("   3. CUDA drivers not installed")
    print("\nTo install PyTorch with CUDA support:")
    print("   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121")

print("=" * 60)
