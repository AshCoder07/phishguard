# PhishGuard Project Structure

## 📁 Clean & Organized Directory Layout

```
phishguard/
│
├── 📄 Core Application Files
│   ├── app.py                          # Flask web application (main entry point)
│   ├── config.py                       # Configuration settings (thresholds, modes)
│   ├── config.yaml                     # YAML configuration
│   ├── requirements.txt                # Python dependencies
│   ├── .gitignore                      # Git ignore rules
│   ├── README.md                       # Main project documentation
│   └── prd.txt                         # Product requirements document
│
├── 🧠 src/ - Source Code Modules
│   ├── train_distilbert.py            # DistilBERT model training
│   ├── baseline_models.py             # Gradient Boosting & Random Forest
│   ├── whitelist.py                   # Static whitelist (130 domains)
│   ├── feedback_manager.py            # Dynamic learning & feedback system
│   ├── hybrid_predict.py              # Hybrid voting prediction
│   ├── predict.py                     # Single model prediction
│   ├── explain.py                     # SHAP explainability
│   ├── data_collection.py             # Dataset collection scripts
│   └── __pycache__/                   # Python cache
│
├── 🗄️ database/ - Database Files
│   ├── feedback.db                    # SQLite database (predictions, feedback)
│   └── feedback.db.sql                # Database schema
│
├── 📊 data/ - Datasets
│   ├── raw/                           # Raw data files
│   │   ├── phishtank_urls.csv        # PhishTank phishing URLs
│   │   ├── tranco_urls.csv            # Tranco top legitimate URLs
│   │   └── combined_raw_data.csv      # Combined dataset
│   ├── processed/                     # Processed/split data
│   │   ├── train.csv                  # Training set (70%)
│   │   ├── val.csv                    # Validation set (15%)
│   │   └── test.csv                   # Test set (15%)
│   └── verified_online.csv            # PhishTank verified online URLs
│
├── 🤖 models/ - Trained Models
│   ├── phishguard_distilbert_best.pt  # DistilBERT model (798 MB)
│   ├── gradient_boosting.pkl          # GB model (15 MB)
│   └── random_forest.pkl              # RF model (12 MB)
│
├── 🎨 templates/ - Web Interface
│   └── index.html                     # Main web application UI
│
├── 📓 notebooks/ - Jupyter Notebooks
│   ├── 01_data_collection.ipynb       # Data collection exploration
│   ├── 02_eda.ipynb                   # Exploratory data analysis
│   └── 03_phishguard_demo.ipynb       # Model demo notebook
│
├── 📈 results/ - Outputs & Results
│   ├── plots/                         # Performance charts
│   ├── explanations/                  # SHAP explanations
│   └── checkpoints/                   # Training checkpoints
│
├── 🛠️ scripts/ - Utility Scripts
│   ├── check_data.py                  # Verify dataset integrity
│   ├── check_feedback.py              # Inspect feedback database
│   ├── check_gpu.py                   # Check CUDA/GPU availability
│   ├── demo_threshold.py              # Demo threshold tuning
│   ├── display_results.py             # Display performance metrics
│   ├── integrate_phishtank.py         # PhishTank API integration
│   ├── prepare_quick_train.py         # Prepare quick training data
│   ├── test_whitelist.py              # Test whitelist functionality
│   ├── train_full.py                  # Full dataset training
│   ├── verify_splits.py               # Verify data splits
│   └── setup.ps1                      # Windows setup script
│
└── 📚 docs/ - Documentation
    ├── ARCHITECTURE_SUMMARY.md        # Architecture overview
    ├── COMPARISON_WITH_GMAIL.md       # Gmail comparison analysis
    ├── HANDLING_FALSE_POSITIVES.md    # False positive strategies
    ├── PAPER_OUTLINE.md               # IEEE paper outline
    ├── PROJECT_REPORT.md              # Complete project report (100+ pages)
    ├── PROJECT_SUMMARY.md             # Executive summary
    ├── QUICKSTART.md                  # Quick start guide
    ├── SYSTEM_ARCHITECTURE.md         # Detailed system architecture
    ├── WEB_APP_README.md              # Web application documentation
    └── WHITELIST_SOLUTION.md          # Whitelist implementation guide

```

---

## 🎯 Key Directories Explained

### **Root Level** - Essential Files Only
- **app.py**: Main Flask application entry point
- **config.py**: Centralized configuration (thresholds, modes)
- **requirements.txt**: All Python dependencies
- **README.md**: Project overview and quick start

### **src/** - Core Source Code
All Python modules for:
- Model training (DistilBERT, Gradient Boosting)
- Prediction logic (hybrid voting)
- Whitelist management (130 trusted domains)
- Dynamic learning (feedback loop)
- Explainability (SHAP)

### **database/** - Data Storage
- SQLite database for predictions and user feedback
- Schema file for database initialization
- Tracks: predictions, feedback, domain reputation, auto-whitelist

### **data/** - Datasets
- **raw/**: Original datasets (60K URLs)
- **processed/**: Train/val/test splits
- Organized by collection source (PhishTank, Tranco)

### **models/** - Trained Models
Pre-trained models ready to use:
- DistilBERT: 99.33% accuracy, 798 MB
- Gradient Boosting: 98.35% accuracy, 15 MB
- Hybrid: 99.45% accuracy (voting)

### **templates/** - Web UI
HTML/CSS/JavaScript for the web interface
- Modern responsive design
- Feedback buttons
- Real-time prediction display

### **notebooks/** - Exploratory Analysis
Jupyter notebooks for:
- Data exploration
- Model experimentation
- Demo presentations

### **results/** - Model Outputs
Generated results:
- Training plots (loss, accuracy curves)
- SHAP explanation visualizations
- Performance metrics

### **scripts/** - Utilities & Tools
Helper scripts for:
- Data validation
- System diagnostics (GPU check)
- Testing (whitelist, database)
- Training utilities
- Result visualization

### **docs/** - Comprehensive Documentation
All project documentation:
- Architecture diagrams
- Project reports
- IEEE paper materials
- Implementation guides
- Comparison analyses

---

## 🚀 Quick Start with New Structure

### **1. Run Web Application**
```bash
# From root directory
python app.py

# Open browser to http://localhost:5000
```

### **2. Run Utility Scripts**
```bash
# Check system
python scripts/check_gpu.py

# Display results
python scripts/display_results.py

# Test whitelist
python scripts/test_whitelist.py

# Check feedback database
python scripts/check_feedback.py
```

### **3. Train Models**
```bash
# Quick training (from root)
python src/train_distilbert.py

# Full dataset training
python scripts/train_full.py
```

### **4. Make Predictions**
```bash
# Single model
python src/predict.py "http://example.com"

# Hybrid model
python src/hybrid_predict.py "http://example.com"

# With explanations
python src/explain.py
```

---

## 📝 Updated Import Paths

After reorganization, all imports remain the same because:
- **app.py** adds `src/` to Python path
- **scripts/** use relative paths (`../database/`, `../src/`)
- **Database paths** updated to `database/feedback.db`

### Example: Running from Root
```python
# app.py automatically handles paths
python app.py  # ✅ Works

# Scripts use relative paths
cd scripts
python display_results.py  # ✅ Works
```

---

## 🔧 Configuration Files

### Main Config: config.py
```python
# Voting thresholds
STRICT_THRESHOLD = 0.5      # More false positives
BALANCED_THRESHOLD = 0.7    # Recommended
CONSERVATIVE_THRESHOLD = 0.85  # Fewer false positives

# Active mode
ACTIVE_MODE = 'balanced'

# Feature flags
ENABLE_WHITELIST = True
```

### Database Config: database/feedback.db.sql
- 5 tables: predictions, feedback_reports, domain_reputation, auto_whitelist, training_queue
- 6 indexes for performance
- 2 views for analytics

---

## 📊 File Count Summary

| Directory   | File Count | Purpose                          |
|-------------|------------|----------------------------------|
| **Root**    | 7 files    | Core application & config        |
| **src/**    | 9 modules  | Source code & models             |
| **database/**| 2 files    | SQLite database & schema         |
| **data/**   | 3+ dirs    | Datasets (60K URLs)              |
| **models/** | 3 models   | Trained ML models (825 MB total) |
| **templates/**| 1 file    | Web interface HTML               |
| **notebooks/**| 3 books   | Jupyter exploration              |
| **results/**| Multiple   | Output plots & explanations      |
| **scripts/**| 11 scripts | Utility & helper scripts         |
| **docs/**   | 10 docs    | Comprehensive documentation      |

**Total**: ~50+ files organized across 10 directories

---

## 🎓 Benefits of New Structure

✅ **Clean Root**: Only essential files (app, config, readme)  
✅ **Logical Grouping**: Related files together (scripts/, docs/)  
✅ **Easy Navigation**: Clear purpose for each directory  
✅ **Scalability**: Easy to add new scripts/docs without clutter  
✅ **Professional**: Follows Python project best practices  
✅ **Version Control**: Better .gitignore organization  
✅ **Team Collaboration**: Clear file locations  

---

## 📦 Deployment Structure

For production deployment:
```
phishguard/
├── app.py                  # Main app (keep)
├── config.py               # Config (keep)
├── requirements.txt        # Dependencies (keep)
├── src/                    # Source code (keep)
├── models/                 # Trained models (keep)
├── database/               # Database (keep)
├── templates/              # UI (keep)
└── .env                    # Environment variables (add)

# Exclude from deployment:
# scripts/, docs/, notebooks/, results/, data/raw/
```

---

## 🔍 Finding Files

| Need to find...           | Location                        | Command                          |
|---------------------------|---------------------------------|----------------------------------|
| Web application           | `app.py` (root)                 | `python app.py`                  |
| Training script           | `src/train_distilbert.py`       | `python src/train_distilbert.py` |
| Whitelist domains         | `src/whitelist.py`              | Open in editor                   |
| Results visualization     | `scripts/display_results.py`    | `python scripts/display_results.py` |
| Project report            | `docs/PROJECT_REPORT.md`        | Open in editor                   |
| Architecture diagram      | `docs/SYSTEM_ARCHITECTURE.md`   | Open in editor                   |
| Database schema           | `database/feedback.db.sql`      | Open in editor                   |
| Dataset statistics        | `scripts/check_data.py`         | `python scripts/check_data.py`   |
| GPU check                 | `scripts/check_gpu.py`          | `python scripts/check_gpu.py`    |

---

## 🛡️ Security & Privacy

- Database stored in `database/` (not web-accessible)
- Models in `models/` (large files, exclude from git)
- User data in SQLite (local, not cloud)
- No external API calls (privacy-preserving)

---

## 📌 Quick Links

- **Main App**: [app.py](app.py)
- **Documentation**: [docs/](docs/)
- **Scripts**: [scripts/](scripts/)
- **Source Code**: [src/](src/)
- **Database**: [database/](database/)
- **Models**: [models/](models/)

---

**Last Updated**: February 16, 2026  
**Structure Version**: 2.0 (Reorganized)  
**Project Status**: ✅ Production Ready
