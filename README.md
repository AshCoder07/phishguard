# 🛡️ PhishGuard AI - Intelligent Phishing Detection System

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-red.svg)](https://pytorch.org/)
[![Transformers](https://img.shields.io/badge/🤗-Transformers-yellow.svg)](https://huggingface.co/transformers/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Lightweight, explainable AI system for phishing URL detection using DistilBERT transformers**

---

## 📋 Project Overview

PhishGuard AI is a research project that uses transformer-based deep learning (DistilBERT) to detect phishing URLs with explainable predictions. Unlike traditional blacklist or rule-based systems, PhishGuard analyzes URL patterns at the character level and provides human-readable explanations for its decisions.

### Key Features
- ✅ Detects phishing URLs with 96%+ accuracy (target)
- ✅ Runs in real-time on CPU (< 100ms inference)
- ✅ Explains predictions with visual heatmaps (SHAP)
- ✅ Character-level transformer analysis
- ✅ Handles adversarial obfuscation techniques

### Project Goals
1. **Research**: Publish novel approach in IEEE conference
2. **Technical**: Build working phishing detection system
3. **Academic**: Complete final year project with distinction
4. **Impact**: Demonstrate practical ML application

---

## 🏗️ Project Structure

```
phishguard/
├── data/
│   ├── raw/                    # Raw collected data
│   └── processed/              # Cleaned and split data
├── notebooks/
│   ├── 01_data_collection.ipynb      # Week 1: Data gathering
│   ├── 02_eda.ipynb                  # Week 2: Exploratory analysis
│   ├── 03_data_preprocessing.ipynb   # Week 2: Data cleaning
│   ├── 04_baseline_models.ipynb      # Week 3: RF, XGBoost baselines
│   ├── 05_distilbert_training.ipynb  # Week 4-5: Transformer training
│   └── 06_explainability.ipynb       # Week 6: SHAP integration
├── src/
│   ├── data_collection.py      # Data scraping utilities
│   ├── data_preprocessing.py   # Data cleaning pipeline
│   ├── model.py                # DistilBERT model definition
│   ├── train.py                # Training script
│   ├── evaluate.py             # Evaluation metrics
│   └── explain.py              # SHAP explainability
├── models/                     # Saved model checkpoints
├── results/                    # Evaluation results
│   └── figures/                # Visualizations
├── config.yaml                 # Configuration settings
├── requirements.txt            # Python dependencies
├── prd.txt                     # Product Requirements Document
└── README.md                   # This file
```

---

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/your-username/phishguard.git
cd phishguard
```

### 2. Create Virtual Environment

```powershell
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1

# Or using conda
conda create -n phishguard python=3.8
conda activate phishguard
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run Data Collection

```python
# Quick test with sample data
python src/data_collection.py

# Or use Jupyter notebook
jupyter notebook notebooks/01_data_collection.ipynb
```

---

## 📊 Development Timeline (12 Weeks)

### Phase 1: Data & Baseline (Weeks 1-3)
- [x] **Week 1**: Data collection (60K URLs)
- [ ] **Week 2**: EDA and preprocessing
- [ ] **Week 3**: Baseline models (RF, XGBoost)

### Phase 2: Model Development (Weeks 4-8)
- [ ] **Week 4**: DistilBERT fine-tuning
- [ ] **Week 5**: Character-level tokenization experiments
- [ ] **Week 6**: Explainability integration (SHAP)
- [ ] **Week 7**: Model optimization
- [ ] **Week 8**: Comprehensive evaluation

### Phase 3: Demo & Documentation (Weeks 9-10)
- [ ] **Week 9**: Simple demo UI (Flask/Jupyter)
- [ ] **Week 10**: Documentation and testing

### Phase 4: Research Publication (Weeks 11-12)
- [ ] **Week 11**: User study
- [ ] **Week 12**: Paper writing and submission

---

## 🔬 Technology Stack

### Core ML
- **PyTorch**: Deep learning framework
- **Transformers**: HuggingFace DistilBERT
- **SHAP**: Model explainability

### Data Processing
- **Pandas**: Data manipulation
- **Scikit-learn**: Baselines and metrics
- **NumPy**: Numerical computing

### Visualization
- **Matplotlib**: Plotting
- **Seaborn**: Statistical visualization

### Development
- **Jupyter**: Interactive notebooks
- **Flask**: Simple web UI (optional)
- **pytest**: Testing

---

## 📖 Usage Examples

### Collect Data

```python
from src.data_collection import DataCollector

collector = DataCollector(data_dir="data/raw")
df = collector.collect_all(
    phishing_target=30000,
    legitimate_target=30000,
    use_sample=True  # Start with sample data
)
```

### Preprocess Data

```python
from src.data_preprocessing import DataPreprocessor

preprocessor = DataPreprocessor(
    raw_data_path="data/raw/combined_raw_data.csv",
    output_dir="data/processed"
)

train_df, val_df, test_df = preprocessor.preprocess_pipeline(
    keep_protocol=True,
    balance_data=True,
    save_splits=True
)
```

### Train Model (Coming Soon)

```python
from src.train import train_model

model = train_model(
    train_data="data/processed/train.csv",
    val_data="data/processed/val.csv",
    model_name="distilbert-base-uncased",
    epochs=5
)
```

---

## 📈 Expected Performance

| Metric | Target | Status |
|--------|--------|--------|
| Accuracy | ≥ 96% | 🔄 In Progress |
| Precision | ≥ 95% | 🔄 In Progress |
| Recall | ≥ 97% | 🔄 In Progress |
| F1-Score | ≥ 96% | 🔄 In Progress |
| Inference Time | < 100ms | 🔄 In Progress |
| Model Size | < 100 MB | 🔄 In Progress |

---

## 📚 Dataset

### Data Sources
- **PhishTank**: http://phishtank.com (~30K phishing URLs)
- **OpenPhish**: https://openphish.com (~10K phishing URLs)
- **Tranco List**: https://tranco-list.eu (~30K legitimate URLs)

### Dataset Statistics
- **Total URLs**: 60,000 (target)
- **Phishing**: 30,000 (50%)
- **Legitimate**: 30,000 (50%)
- **Train**: 42,000 (70%)
- **Validation**: 9,000 (15%)
- **Test**: 9,000 (15%)

---

## 🧪 Model Architecture

```
Input URL → Tokenizer → DistilBERT → Classifier → Prediction
                                      ↓
                              SHAP Explainer → Explanation
```

### DistilBERT Configuration
- **Base Model**: `distilbert-base-uncased`
- **Max Length**: 512 tokens
- **Classifier**: 768 → 256 → 2 (binary output)
- **Optimization**: Dynamic int8 quantization

---

## 🎯 Research Contribution

### Novel Aspects
1. **Character-level Analysis**: Fine-grained URL pattern detection
2. **Explainability**: SHAP-based interpretable predictions
3. **Lightweight**: CPU-optimized for practical deployment
4. **Robustness**: Tested against adversarial obfuscation

### Comparison with Baselines
- Random Forest (traditional features)
- XGBoost (traditional features
- Commercial tools (Google Safe Browsing API)

---

## 🤝 Contributing

This is an academic research project. Contributions are welcome!

### Development Workflow
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Make your changes
4. Run tests (`pytest tests/`)
5. Commit (`git commit -m "Add feature"`)
6. Push to branch (`git push origin feature/improvement`)
7. Create Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Team

**PhishGuard Team**
- Team Member 1: ML Engineer & Data Scientist
- Team Member 2: Backend & Deployment Engineer
- Team Member 3: Frontend & UX Developer (optional)

**Academic Supervisor**: [Professor Name]

---

## 📞 Contact

- **GitHub**: https://github.com/your-username/phishguard
- **Email**: your-email@college.edu
- **Documentation**: [Google Drive Link]

---

## 🙏 Acknowledgments

- **PhishTank**: For providing phishing URL dataset
- **HuggingFace**: For transformer models
- **SHAP**: For explainability library
- **Community**: Open-source contributors

---

## 📝 Citation

If you use this work in your research, please cite:

```bibtex
@misc{phishguard2026,
  title={PhishGuard: Lightweight Phishing Detection with Transformer Interpretability},
  author={Your Name},
  year={2026},
  publisher={GitHub},
  url={https://github.com/your-username/phishguard}
}
```

---

## 🔄 Project Status

**Current Phase**: Week 1 - Data Collection  
**Last Updated**: February 14, 2026  
**Status**: 🟢 Active Development

---

## 🎓 For Academic Use

This project is part of a final year CSE project targeting IEEE conference publication. 

**Project Duration**: 12 weeks (3 months)  
**Target Conference**: ICMLA 2026 / ICISSP 2026  
**Expected Outcome**: Working system + Research paper

---

**⭐ Star this repo if you find it useful!**
