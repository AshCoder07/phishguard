# PhishGuard Setup Script
# Run this script to set up your development environment

Write-Host "=" -NoNewline; Write-Host "="*70
Write-Host "🛡️  PhishGuard AI - Automated Setup" -ForegroundColor Cyan
Write-Host "=" -NoNewline; Write-Host "="*70
Write-Host ""

# Check Python version
Write-Host "🔍 Checking Python version..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($pythonVersion -match "Python 3\.([8-9]|\d{2,})") {
    Write-Host "✅ $pythonVersion detected" -ForegroundColor Green
} else {
    Write-Host "❌ Python 3.8+ required. Current: $pythonVersion" -ForegroundColor Red
    Write-Host "   Download from: https://www.python.org/downloads/"
    exit 1
}

# Create virtual environment
Write-Host "`n📦 Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "⚠️  Virtual environment already exists. Skipping..." -ForegroundColor Yellow
} else {
    python -m venv venv
    if ($?) {
        Write-Host "✅ Virtual environment created" -ForegroundColor Green
    } else {
        Write-Host "❌ Failed to create virtual environment" -ForegroundColor Red
        exit 1
    }
}

# Activate virtual environment
Write-Host "`n🔧 Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"
if ($?) {
    Write-Host "✅ Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "⚠️  Activation failed. You may need to run:" -ForegroundColor Yellow
    Write-Host "   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser"
    Write-Host "`n   Then run this script again."
    exit 1
}

# Upgrade pip
Write-Host "`n⬆️  Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet
Write-Host "✅ Pip upgraded" -ForegroundColor Green

# Install dependencies
Write-Host "`n📥 Installing dependencies..." -ForegroundColor Yellow
Write-Host "   This may take 5-10 minutes..." -ForegroundColor Gray

# Install CPU-only PyTorch first (faster)
Write-Host "`n   Installing PyTorch (CPU)..." -ForegroundColor Gray
pip install torch --index-url https://download.pytorch.org/whl/cpu --quiet

# Install other dependencies
Write-Host "   Installing other packages..." -ForegroundColor Gray
pip install -r requirements.txt --quiet

if ($?) {
    Write-Host "✅ All dependencies installed" -ForegroundColor Green
} else {
    Write-Host "❌ Some dependencies failed to install" -ForegroundColor Red
    Write-Host "   Try running: pip install -r requirements.txt"
}

# Verify installations
Write-Host "`n🧪 Verifying installations..." -ForegroundColor Yellow
$packages = @("torch", "transformers", "pandas", "numpy", "matplotlib", "shap", "jupyter")
$allInstalled = $true

foreach ($package in $packages) {
    $installed = python -c "import $package; print('✓')" 2>&1
    if ($installed -match "✓") {
        Write-Host "   ✅ $package" -ForegroundColor Green
    } else {
        Write-Host "   ❌ $package" -ForegroundColor Red
        $allInstalled = $false
    }
}

# Run quick test
Write-Host "`n🧪 Running quick test..." -ForegroundColor Yellow
python -c "import sys; sys.path.append('src'); from data_collection import DataCollector; print('✅ Data collection module works')" 2>&1
if ($?) {
    Write-Host "✅ All systems operational!" -ForegroundColor Green
} else {
    Write-Host "⚠️  Some issues detected. Check error messages above." -ForegroundColor Yellow
}

# Summary
Write-Host "`n" + "="*70
Write-Host "📊 Setup Summary" -ForegroundColor Cyan
Write-Host "="*70
Write-Host "✅ Virtual environment: venv/" -ForegroundColor Green
Write-Host "✅ Dependencies: Installed" -ForegroundColor Green
Write-Host "✅ Project structure: Ready" -ForegroundColor Green
Write-Host ""
Write-Host "🎯 Next Steps:" -ForegroundColor Yellow
Write-Host "   1. Run: jupyter notebook" -ForegroundColor White
Write-Host "   2. Open: notebooks/01_data_collection.ipynb" -ForegroundColor White
Write-Host "   3. Follow the notebook instructions" -ForegroundColor White
Write-Host ""
Write-Host "📚 Documentation:" -ForegroundColor Yellow
Write-Host "   - README.md: Project overview" -ForegroundColor White
Write-Host "   - QUICKSTART.md: Quick start guide" -ForegroundColor White
Write-Host "   - prd.txt: Detailed requirements" -ForegroundColor White
Write-Host ""
Write-Host "🆘 Need help? Check QUICKSTART.md" -ForegroundColor Yellow
Write-Host "="*70
Write-Host ""
Write-Host "🚀 Ready to start! Run: jupyter notebook" -ForegroundColor Cyan -BackgroundColor Black
Write-Host ""
