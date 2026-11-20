# 🚀 Quick Start Guide - Mental Health Support System (Web App)

## Get Running in 2 Minutes ⚡

### Windows Users
```bash
1. Double-click: start.bat
2. Wait for "Uvicorn running on http://0.0.0.0:8000"
3. Open browser: http://localhost:8000
4. Done! ✅
```

### Linux/Mac Users
```bash
1. chmod +x start.sh
2. ./start.sh
3. Wait for "Uvicorn running on http://0.0.0.0:8000"
4. Open browser: http://localhost:8000
5. Done! ✅
```

### Manual Start (Any OS)
```bash
cd backend
pip install -r ../requirements.txt
uvicorn app.main:app --reload --port 8000
# Then open: http://localhost:8000
```

---

## 🎯 What You Can Do

### 1. Register (2 min)
```
Click "Register" → Fill info → Select role → Submit
```

### 2. Login (1 min)
```
Use your credentials → Click Login
```

### 3. Access Features
- 💬 **Chat**: Talk to AI 24/7
- 📋 **Tests**: Take mental health assessments
- 📊 **Dashboard**: See your status
- 👥 **Admin**: Manage system

---

## 📱 URLs & Ports

| Component | URL |
|-----------|-----|
| **Main App** | http://localhost:8000 |
| **API Docs** | http://localhost:8000/docs |
| **Health** | http://localhost:8000/api/health |

---

## 🆘 Quick Fixes

| Problem | Fix |
|---------|-----|
| Port 8000 in use | `uvicorn app.main:app --port 8001` |
| Python not found | Install from python.org |
| Database error | Auto-initializes on first run |

---

## 📚 What's Inside

✅ AI Chatbot with NLP
✅ Mental health assessments
✅ Risk prediction
✅ Admin dashboard
✅ Role-based access
✅ SQLite database
✅ Responsive design

---

**That's it! It's now a single integrated web application.** 🎉

For detailed docs, see README.md


