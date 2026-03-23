# 🚀 PhishGuard - Quick Start Guide

## Week 1: Getting Started with Data Collection

Welcome to PhishGuard! This guide will help you get started with the project.

---

## ✅ Setup Complete!

The following has been created for you:

### 📁 Project Structure
```
phishguard/
├── data/
│   ├── raw/                    # Raw data storage
│   └── processed/              # Processed data
├── notebooks/
│   ├── 01_data_collection.ipynb
│   └── 02_eda.ipynb
├── src/
│   ├── __init__.py
│   ├── data_collection.py
│   └── data_preprocessing.py
├── models/                     # Model checkpoints
├── results/figures/            # Visualizations
├── config.yaml                 # Configuration
├── requirements.txt            # Dependencies
├── README.md                   # Documentation
└── .gitignore                  # Git ignore rules
```

---

## 🎯 Next Steps

### Step 1: Set Up Virtual Environment

```powershell
# Create virtual environment
python -m venv venv

# Activate it (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# If you get an error about execution policy:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 2: Install Dependencies

```powershell
# Install all required packages
pip install -r requirements.txt

# This will install:
# - PyTorch (for deep learning)
# - Transformers (HuggingFace)
# - Pandas, NumPy (data processing)
# - Matplotlib, Seaborn (visualization)
# - SHAP (explainability)
# - Jupyter (notebooks)
# - Flask (web UI - optional)
```

**Note**: This may take 5-10 minutes depending on your internet speed.

### Step 3: Run Data Collection

You have two options:

#### Option A: Run Python Script (Quick Test)
```powershell
# Run data collection with sample data
python src/data_collection.py

# This will create sample data in data/raw/
```

#### Option B: Use Jupyter Notebook (Recommended)
```powershell
# Start Jupyter
jupyter notebook

# Then open: notebooks/01_data_collection.ipynb
# Run all cells to collect data
```

### Step 4: Verify Data Collection

```powershell
# Check if data was created
ls data/raw/

# You should see:
# - combined_raw_data.csv (all URLs)
# - phishing_urls.csv (phishing only)
# - legitimate_urls.csv (legitimate only)
```

---

## 📊 Week 1 Tasks

- [x] ✅ Project structure created
- [x] ✅ Configuration files set up
- [x] ✅ Data collection scripts ready
- [ ] 🔄 Install dependencies
- [ ] 🔄 Collect sample data (1000 URLs)
- [ ] 🔄 Collect real data (60K URLs) - once ready

---

## 🔧 Troubleshooting

### Issue: Virtual environment activation fails
**Solution**: 
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Issue: PyTorch installation is slow
**Solution**: 
```powershell
# Install CPU-only version (faster)
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install transformers pandas numpy matplotlib seaborn shap jupyter
```

### Issue: Can't download PhishTank data
**Solution**: 
- Start with sample data (`use_sample=True` in notebook)
- PhishTank may require API key or have rate limits
- Alternative: Download manually from http://phishtank.com/developer_info.php

---

## 📚 Learning Resources

### Understanding the Code

1. **Data Collection** ([src/data_collection.py](src/data_collection.py))
   - Scrapes PhishTank for phishing URLs
   - Downloads Tranco list for legitimate URLs
   - Creates sample data for testing

2. **Data Preprocessing** ([src/data_preprocessing.py](src/data_preprocessing.py))
   - Cleans URLs (remove duplicates, invalid entries)
   - Balances dataset (50% phishing, 50% legitimate)
   - Splits data (70% train, 15% val, 15% test)

3. **Configuration** ([config.yaml](config.yaml))
   - Model settings (DistilBERT parameters)
   - Training hyperparameters
   - Performance targets

### Key Concepts

- **Phishing URLs**: Malicious URLs designed to steal credentials
- **Legitimate URLs**: Normal, safe websites
- **DistilBERT**: Lightweight version of BERT transformer
- **Character-level tokenization**: Analyzing URLs character by character
- **SHAP**: Explainability method to show why model makes predictions

---

## 🎯 Week 1 Goals

By end of Week 1, you should have:

1. ✅ Development environment set up
2. ✅ Dependencies installed
3. ✅ Sample data collected (1000 URLs)
4. ✅ Jupyter notebooks running
5. ✅ Git repository initialized

**Time Required**: 3-4 hours

---

## 📖 What's Next?

### Week 2: Exploratory Data Analysis
- Run `02_eda.ipynb` to analyze URL patterns
- Visualize differences between phishing and legitimate URLs
- Identify key features for model training

### Week 3: Baseline Models
- Train Random Forest classifier
- Train XGBoost classifier
- Establish performance benchmarks

---

## 💡 Tips for Success

1. **Start with Sample Data**: Don't wait for 60K URLs. Test with 1000 URLs first.

2. **Use Jupyter Notebooks**: Easier to visualize and debug than running scripts.

3. **Commit Often**: Use git to track your progress
   ```powershell
   git init
   git add .
   git commit -m "Initial project setup"
   ```

4. **Document Everything**: Take notes as you go. You'll need them for the paper.

5. **Ask Questions**: If stuck, check the PRD (prd.txt) for detailed explanations.

---

## 🆘 Getting Help

- **Check README.md**: Detailed project documentation
- **Check prd.txt**: Complete project requirements
- **Check notebooks**: Step-by-step guides with explanations
- **Check config.yaml**: All settings explained

---

## 🎉 Ready to Start!

You're all set! Run this command to begin:

```powershell
# Start Jupyter and open first notebook
jupyter notebook notebooks/01_data_collection.ipynb
```

**Good luck with your project! 🚀**

---

*Last Updated: February 14, 2026*
