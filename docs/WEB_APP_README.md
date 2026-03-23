# 🌐 PhishGuard Web Application

A beautiful single-page web application for real-time phishing URL detection.

## 🚀 Quick Start

### 1. Start the Server

```powershell
python app.py
```

The server will start on **http://localhost:5000**

### 2. Open Your Browser

Navigate to: **http://localhost:5000**

### 3. Test URLs

Try the built-in examples or enter your own URL!

**Example URLs to test:**
- ✅ `https://www.google.com` (Safe)
- ⚠️ `http://paypal-verify.tk/login` (Phishing)
- ✅ `https://www.github.com` (Safe)
- ⚠️ `http://www.micros0ft-update.com` (Phishing)

---

## 📋 Features

### ✨ **User Interface**
- 🎨 Modern gradient design
- 📱 Fully responsive (mobile-friendly)
- ⚡ Real-time URL analysis
- 🎭 Animated results
- 💡 Pre-loaded example URLs

### 🤖 **AI Backend**
- 🧠 DistilBERT transformer model
- 🎯 99.33% accuracy
- ⚡ <100ms inference time
- 📊 Detailed probability scores

### 📊 **Results Display**
- ✅ Safe/Phishing classification
- 🔢 Confidence percentage
- 📈 Phishing probability
- 🛡️ Safety score

---

## 🛠️ Technical Details

### **Stack:**
- **Backend:** Flask (Python)
- **Frontend:** HTML5 + CSS3 + JavaScript
- **AI Model:** DistilBERT (66M parameters)
- **GPU Support:** CUDA (if available)

### **API Endpoints:**

#### `POST /api/predict`
Analyze a URL for phishing.

**Request:**
```json
{
    "url": "https://example.com"
}
```

**Response:**
```json
{
    "url": "https://example.com",
    "is_phishing": false,
    "confidence": 0.952,
    "phishing_probability": 0.048,
    "legitimate_probability": 0.952
}
```

#### `GET /api/health`
Check server health status.

#### `GET /api/stats`
Get model performance statistics.

---

## 🎨 UI Preview

### Safe URL Detection
```
🛡️ PhishGuard AI
┌─────────────────────────────────┐
│ Check URL                       │
│ ┌─────────────────┬──────────┐ │
│ │ Enter URL...    │ Analyze  │ │
│ └─────────────────┴──────────┘ │
│                                 │
│ ✅ SAFE URL                     │
│ https://www.google.com          │
│ Confidence: 95.2%               │
└─────────────────────────────────┘
```

### Phishing Detection
```
┌─────────────────────────────────┐
│ ⚠️  PHISHING DETECTED           │
│ http://paypal-verify.tk/login   │
│ Phishing Score: 99.9%           │
│ Do not enter sensitive info!    │
└─────────────────────────────────┘
```

---

## 🔧 Configuration

Edit `app.py` to change:
- **Port:** Default 5000
- **Host:** Default 0.0.0.0 (all interfaces)
- **Debug Mode:** Enabled by default

---

## 📊 Model Performance

| Metric | Value |
|--------|-------|
| Accuracy | 99.33% |
| Parameters | 66 Million |
| Inference Time | <100ms |
| Training Data | 60,000 URLs |

---

## 🐛 Troubleshooting

### Issue: Model not found
**Solution:** Make sure `models/phishguard_distilbert_best.pt` exists. Train the model first:
```powershell
python src/train_distilbert.py --quick
```

### Issue: Port 5000 already in use
**Solution:** Change port in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=8080)  # Use port 8080
```

### Issue: Slow inference
**Solution:** 
- GPU: Ensure CUDA is properly installed
- CPU: Normal for first prediction (~500ms), subsequent ones are faster

---

## 🎯 For Presentation

1. **Start the server:** `python app.py`
2. **Open browser:** http://localhost:5000
3. **Demo flow:**
   - Show legitimate URL (Google) → ✅ Safe
   - Show phishing URL (paypal-verify.tk) → ⚠️ Detected
   - Explain confidence scores
   - Show model statistics at bottom

---

## 📝 Development

### Add New Features
Edit `templates/index.html` for UI changes
Edit `app.py` for backend logic

### Custom Styling
CSS is embedded in `index.html` (lines 8-220)

### API Integration
The frontend uses `fetch()` to call `/api/predict`

---

## 🎓 Credits

**PhishGuard AI**
- Model: DistilBERT (HuggingFace)
- Dataset: PhishTank + Tranco
- Framework: PyTorch, Flask

---

## 📧 Support

For issues or questions about the web app, check:
1. Model is trained and saved in `models/`
2. Flask and dependencies are installed
3. Port 5000 is available

---

**🛡️ Protecting users from phishing, one URL at a time!**
