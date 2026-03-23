# PhishGuard - Simplified Architecture Overview

## Complete Request Flow (Summary)

```
USER INPUT
    │
    │ 1. Enter URL in browser
    │ 2. Click "Check URL" button
    │
    ▼
┌─────────────────────┐
│   WEB INTERFACE     │  HTML/CSS/JavaScript
│   (index.html)      │  • Form handling
└─────────────────────┘  • AJAX requests
    │                     • Result display
    │ HTTP POST: /api/predict
    │ Body: {"url": "..."}
    ▼
┌─────────────────────┐
│   FLASK API         │  Python Flask
│   (app.py)          │  • Route handling
└─────────────────────┘  • Input validation
    │                     • Response formatting
    │ predict_url(url, ip)
    ▼
┌─────────────────────────────────────────────────────────┐
│   PREDICTION ORCHESTRATOR                               │
│   ┌──────────────────────────────────────────────┐    │
│   │ TIER 1: Static Whitelist (130 domains)      │    │
│   │ • google.com, github.com, naukri.com, etc   │    │
│   │ • Response: Instant (<1ms)                   │    │
│   └──────────────────────────────────────────────┘    │
│           │ if not found                               │
│           ▼                                             │
│   ┌──────────────────────────────────────────────┐    │
│   │ TIER 2: Auto-Whitelist (Community-verified)  │    │
│   │ • Domains with 5+ false positive reports    │    │
│   │ • Response: Fast (~5ms, database query)     │    │
│   └──────────────────────────────────────────────┘    │
│           │ if not found                               │
│           ▼                                             │
│   ┌──────────────────────────────────────────────┐    │
│   │ TIER 3: Hybrid ML Models                     │    │
│   │ • DistilBERT + Gradient Boosting            │    │
│   │ • Response: Medium (~60ms, GPU inference)   │    │
│   └──────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────┬──────────────────────────┐
│   DISTILBERT MODEL       │   GRADIENT BOOSTING      │
│   ─────────────────      │   ──────────────────     │
│   1. Tokenize URL        │   1. Extract Features    │
│   2. GPU Forward Pass    │      • URL length        │
│   3. Softmax Output      │      • Special chars     │
│   → dl_score: 0.0-1.0    │      • 30+ features      │
│                          │   2. Tree Ensemble       │
│                          │   → gb_score: 0.0-1.0    │
└──────────────────────────┴──────────────────────────┘
    │                              │
    └──────────────┬───────────────┘
                   ▼
          ┌─────────────────────┐
          │   VOTING LOGIC      │
          │   ─────────────     │
          │   is_phishing =     │
          │   (dl > 0.7) AND    │
          │   (gb > 0.7)        │
          └─────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────┐
│   DYNAMIC LEARNING                                      │
│   ─────────────────                                     │
│   1. Log prediction to database                         │
│   2. Update domain reputation                           │
│   3. Return result + reputation                         │
└─────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────┐
│   DATABASE          │  SQLite
│   (feedback.db)     │  • predictions
└─────────────────────┘  • user_feedback
    │                     • domain_reputation
    │                     • training_queue
    ▼
JSON RESPONSE
    │
    ▼
┌─────────────────────┐
│   UI UPDATE         │  JavaScript
│   ─────────────     │  • Display result
└─────────────────────┘  • Show scores
    │                     • Render buttons
    │
    ▼
USER SEES RESULT
    │
    │ If incorrect prediction...
    │
    ▼
USER CLICKS FEEDBACK BUTTON
    │ ("✓ Actually Safe")
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│   FEEDBACK LOOP                                         │
│   ──────────────                                        │
│   1. Save to user_feedback table                        │
│   2. Update domain reputation score                     │
│   3. Check: false_positive_reports >= 5?               │
│      YES → Auto-whitelist domain                       │
│      YES → Add to training queue                       │
│   4. Return success message                             │
└─────────────────────────────────────────────────────────┘
    │
    ▼
NEXT REQUEST: Domain bypasses ML models
```

---

## Key Components Summary

### **1. Frontend (templates/index.html)**
- **Lines**: 470
- **Tech**: HTML5, CSS3, JavaScript
- **Features**: Form, AJAX, animated gradients, feedback buttons

### **2. Backend API (app.py)**
- **Lines**: 302
- **Tech**: Flask 2.2.3
- **Endpoints**: 7 (predict, feedback, reputation, stats, etc.)

### **3. DistilBERT Model (src/train_distilbert.py)**
- **Parameters**: 66M
- **Accuracy**: 99.33%
- **Inference**: ~50ms (GPU)

### **4. Gradient Boosting (src/baseline_models.py)**
- **Features**: 30+ engineered
- **Accuracy**: 98.35%
- **Inference**: ~5ms (CPU)

### **5. Whitelist (src/whitelist.py)**
- **Domains**: 130 curated
- **Lookup**: O(1) set
- **Coverage**: Tech, finance, education, gov, etc.

### **6. Dynamic Learning (src/feedback_manager.py)**
- **Lines**: 436
- **Database**: SQLite (5 tables)
- **Auto-Whitelist**: 5 reports + 80% FP rate

### **7. Configuration (config.py)**
- **Thresholds**: 0.5 (strict), 0.7 (balanced), 0.85 (conservative)
- **Active**: Balanced mode

---

## Performance Summary

| Metric | Value |
|--------|-------|
| **Hybrid Model Accuracy** | 99.45% |
| **False Positive Rate** | 0.3% |
| **False Negative Rate** | 0.9% |
| **Whitelist Latency** | <1ms |
| **ML Inference Latency** | 60ms |
| **Total Domains Whitelisted** | 130 (static) + dynamic |
| **Training Dataset** | 60,000 URLs |
| **GPU** | GTX 1650 (4GB VRAM) |

---

## Data Flow Types

### **Fast Path (Whitelist Hit)**
```
URL → Parse Domain → Check Set → Return Safe
Time: <1ms
Hit Rate: ~5-10% of requests
```

### **ML Path (Unknown URL)**
```
URL → Tokenize → DistilBERT (50ms) ┐
URL → Extract Features → GB (5ms)   ├→ Vote → Result
Database Logging (3ms)              ┘
Time: ~60ms
Hit Rate: ~90% of requests
```

### **Feedback Path (User Report)**
```
User Report → Database Insert → Update Reputation → 
Check Auto-Whitelist → Add to Training Queue → Response
Time: ~10ms
Trigger: User clicks feedback button
```

---

## Three-Tier Defense Strategy

```
┌─────────────────────────────────────────────────────────┐
│ TIER 1: STATIC WHITELIST                                │
│ • 130 manually curated domains                          │
│ • Tech giants, banks, universities                      │
│ • Zero false negatives (100% trusted)                   │
│ • Instant response (<1ms)                               │
└─────────────────────────────────────────────────────────┘
                       │ Not Found
                       ▼
┌─────────────────────────────────────────────────────────┐
│ TIER 2: AUTO-WHITELIST (Community-Driven)              │
│ • Domains with 5+ false positive reports               │
│ • 80%+ users agree it's legitimate                     │
│ • Self-healing system (learns from mistakes)           │
│ • Fast response (~5ms, database query)                 │
└─────────────────────────────────────────────────────────┘
                       │ Not Found
                       ▼
┌─────────────────────────────────────────────────────────┐
│ TIER 3: HYBRID ML MODELS                                │
│ • DistilBERT (deep learning, 99.33%)                   │
│ • Gradient Boosting (traditional ML, 98.35%)           │
│ • Voting: BOTH must agree for phishing detection       │
│ • Medium response (~60ms, GPU inference)               │
└─────────────────────────────────────────────────────────┘
```

### **Why Voting Reduces False Positives**

```
Scenario 1: BOTH models agree → High confidence
    DL: 0.95 (phishing)  GB: 0.88 (phishing)
    → PHISHING ✓ (confidence: 95%)

Scenario 2: ONLY one model flags → Low confidence
    DL: 0.97 (phishing)  GB: 0.14 (safe)
    → SAFE ✓ (reduces false positives)

Scenario 3: BOTH models say safe → Safe
    DL: 0.45 (safe)  GB: 0.32 (safe)
    → SAFE ✓
```

---

## Auto-Whitelist Logic

```python
# Triggered when user reports false positive
def check_auto_whitelist(domain):
    reports = get_false_positive_reports(domain)
    total_checks = get_total_checks(domain)
    
    if reports >= 5:  # Minimum threshold
        fp_rate = reports / total_checks
        
        if fp_rate > 0.8:  # 80% consensus
            # Auto-whitelist domain
            domain.auto_whitelisted = True
            domain.reputation_score = 95.0
            
            # Add to training queue for future model updates
            training_queue.add(
                url=domain,
                label=0,  # legitimate
                source='user_feedback',
                confidence=fp_rate
            )
            
            return True
    
    return False
```

**Example:**
- Medium.com checked 10 times → 8 false positives reported
- FP rate: 8/10 = 80%
- Conditions met: reports=8 >= 5, rate=80% >= 80%
- **Action**: Auto-whitelist medium.com
- **Effect**: Next check bypasses ML models

---

## Domain Reputation Calculation

```python
def calculate_reputation(domain):
    score = 50.0  # Neutral baseline
    
    # Penalize phishing predictions
    phishing_rate = phishing_predictions / total_checks
    score -= (phishing_rate * 50)  # Max penalty: -50
    
    # Reward false positive reports (users trust it)
    fp_rate = false_positive_reports / total_checks
    score += (fp_rate * 30)  # Max reward: +30
    
    # Clamp to 0-100 range
    return max(0, min(100, score))
```

**Examples:**
```
Domain A: 10 checks, 9 phishing, 0 FP reports
    → score = 50 - (0.9 × 50) + (0 × 30) = 5 (suspicious)

Domain B: 10 checks, 8 phishing, 7 FP reports
    → score = 50 - (0.8 × 50) + (0.7 × 30) = 31 (likely safe)

Domain C: 10 checks, 0 phishing, 0 FP reports
    → score = 50 - (0 × 50) + (0 × 30) = 50 (neutral)

Domain D: 10 checks, 1 phishing, 0 FP reports
    → score = 50 - (0.1 × 50) + (0 × 30) = 45 (slightly suspicious)
```

---

## Technology Stack

```
┌─────────────────────────────────────────────┐
│ FRONTEND                                    │
│ • HTML5, CSS3, JavaScript (Fetch API)      │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ BACKEND                                     │
│ • Flask 2.2.3                               │
│ • Flask-CORS 4.0.0                          │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ MACHINE LEARNING                            │
│ • PyTorch 2.2.2+cu121                       │
│ • Transformers 4.30.0                       │
│ • Scikit-learn 1.3.0                        │
│ • CUDA 12.1                                 │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ DATABASE                                    │
│ • SQLite3                                   │
│ • 5 tables, 6 indexes, 2 views              │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ DATA PROCESSING                             │
│ • Pandas 2.0.0                              │
│ • NumPy 1.24.0                              │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ INFRASTRUCTURE                              │
│ • GPU: NVIDIA GTX 1650 (4GB VRAM)           │
│ • OS: Windows 11                            │
│ • Python: 3.11                              │
└─────────────────────────────────────────────┘
```

---

## Future Enhancements

### **Phase 1 (Weeks 9-12)** - IEEE Paper Period
- [ ] Admin dashboard for training queue
- [ ] CSV export for feedback reports
- [ ] Email alerts for auto-whitelist events

### **Phase 2 (Months 3-6)** - Production Ready
- [ ] Automated retraining pipeline
- [ ] Browser extension (Chrome/Firefox)
- [ ] API authentication (JWT)
- [ ] PhishTank API integration

### **Phase 3 (6+ months)** - Advanced Features
- [ ] Screenshot analysis (visual phishing)
- [ ] Multi-language support
- [ ] Federated learning
- [ ] Real-time threat intelligence

---

## System Strengths

✓ **High Accuracy**: 99.45% hybrid model  
✓ **Low Latency**: 60ms ML, <1ms whitelist  
✓ **Continuous Learning**: Auto-whitelist from user feedback  
✓ **Explainable**: Shows both model scores  
✓ **Privacy-First**: Local processing, no external calls  
✓ **Scalable**: SQLite → PostgreSQL, add load balancer  
✓ **Production-Ready**: Error handling, logging, validation  

---

## Comparison with Gmail

| Feature | PhishGuard | Gmail Spam Filter |
|---------|-----------|-------------------|
| **Models** | DistilBERT + GB | Proprietary ML |
| **Whitelist** | 130 domains | Billions |
| **User Feedback** | Explicit (buttons) | Implicit (clicks) |
| **Auto-Learning** | 5 reports → whitelist | Instant |
| **Training Data** | 60K URLs | Billions of emails |
| **Latency** | 60ms | <1ms (cached) |
| **Explainability** | ✓ (2 scores) | ✗ (black box) |
| **Privacy** | ✓ (local) | ✗ (cloud) |

**Our Innovation**: Transparent, explainable, privacy-preserving, with community-driven continuous learning.

---

This simplified architecture is perfect for:
- IEEE paper diagrams
- Presentation slides
- Quick reference
- Stakeholder communication

For full technical details, see **SYSTEM_ARCHITECTURE.md** (53KB, comprehensive).
