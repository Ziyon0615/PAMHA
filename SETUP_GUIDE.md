# Mental Health Support System - Complete Setup Guide

## 📋 Table of Contents
1. [System Overview](#system-overview)
2. [Installation](#installation)
3. [Running the System](#running-the-system)
4. [First Time Setup](#first-time-setup)
5. [Testing the System](#testing-the-system)
6. [API Documentation](#api-documentation)

---

## 🏢 System Overview

### What is This System?
This is an **AI-powered mental health support platform** for academic institutions that:
- Predicts depression and anxiety risks using ML
- Provides real-time chatbot support with NLP
- Conducts standardized mental health assessments (PHQ-9, GAD-7, DASS-21)
- Manages counseling sessions and student interventions
- Generates institutional mental health reports

### Key Components

#### Backend (FastAPI + Python)
- REST API for all operations
- AI/ML services (NLP, predictions, risk assessment)
- SQLite database
- JWT authentication and security
- Runs on: `http://localhost:8000`

#### Frontend (HTML/CSS/JavaScript)
- Responsive web application
- Real-time chatbot interface
- Assessment questionnaires
- Role-based dashboards
- Runs on: `http://localhost:8080`

#### Supported User Roles
1. **Student** - Access chatbot, take assessments, view predictions
2. **Counselor** - View student data, manage sessions, analyze risks
3. **Teacher** - Monitor student welfare (extended role)
4. **Admin** - Manage system, generate reports, user management

---

## 💻 Installation

### System Requirements
- **OS**: Windows, macOS, or Linux
- **Python**: 3.8 or higher
- **RAM**: 2GB minimum
- **Disk Space**: 500MB

### Step-by-Step Installation

#### 1. Clone/Extract Project
```bash
# Navigate to project directory
cd C:\Users\Diony\Documents\barameda\Barrameda System\mental-health-system
```

#### 2. Install Python (if not already installed)
- Download from: https://www.python.org/downloads/
- Install Python 3.8 or higher
- During installation, check "Add Python to PATH"

#### 3. Verify Python Installation
```bash
python --version
pip --version
```

#### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

**Dependencies Include:**
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `textblob` - NLP library
- `nltk` - Natural language processing
- `PyJWT` - Token authentication
- `pydantic` - Data validation
- Plus others (see requirements.txt)

#### 5. Download NLTK Data (Required for NLP)
```bash
python -c "import nltk; nltk.download('vader_lexicon')"
```

#### 6. Initialize Database
```bash
cd backend
python -c "from app.models.database import init_db; init_db()"
cd ..
```

This creates `mental_health.db` with all required tables.

---

## 🚀 Running the System

### Option 1: Windows - Using start.bat
```bash
# Double-click start.bat
start.bat

# Or run from command prompt
./start.bat
```

Follow the menu to select:
1. Backend only
2. Frontend only
3. Both (Recommended)
4. Initialize database

### Option 2: Linux/macOS - Using start.sh
```bash
# Make script executable
chmod +x start.sh

# Run
./start.sh
```

### Option 3: Manual Start (Any OS)

**Terminal 1 - Backend:**
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
python -m http.server 8080
```

**Terminal 3 (Optional):**
```bash
# Monitor database
sqlite3 mental_health.db
```

### Access the Application
- **Frontend**: http://localhost:8080/public/index.html
- **API Documentation**: http://localhost:8000/docs
- **API Base**: http://localhost:8000/api

---

## ⚙️ First Time Setup

### 1. Initialize the System
```bash
# Backend start will auto-initialize, otherwise run:
python backend/app/models/database.py
```

### 2. Create Test Users

#### Student registration
Students can register through the public form. Public counselor and administrator registration is intentionally disabled.

#### Administrator or counselor provisioning
From the project folder, run the provisioning command and enter a strong password when prompted:

```powershell
.\backend\venv\Scripts\python.exe backend\provision_user.py --role admin --username admin --email admin@example.edu --first-name System --last-name Administrator
```

Change `--role admin` to `--role counselor` when creating a counselor account. The project does not ship with shared default credentials.

### 4. Verify Installation
1. Start the application with `start.bat`
2. Navigate to http://localhost:8000
3. Click Register and create a test account
4. Login and explore the dashboard
5. Try the chatbot by clicking "Chat Support"

---

## 🧪 Testing the System

### Test Scenarios

#### Test 1: User Registration and Login
1. Go to frontend
2. Click "Register"
3. Fill in details as student
4. Click "Register"
5. Switch to "Login" tab
6. Use credentials to login

#### Test 2: Take Assessment
1. After login, click "Assessments"
2. Click "Start Assessment" on any questionnaire
3. Answer 7-9 questions (depending on assessment)
4. Submit
5. View results

#### Test 3: Chat with Bot
1. Navigate to "Chat Support"
2. Types messages like:
   - "I'm feeling depressed"
   - "I'm very anxious about exams"
   - "I haven't been sleeping well"
3. Observe NLP responses and sentiment analysis

#### Test 4: Admin Functions
1. Register as admin role
2. Login with admin account
3. View dashboard statistics
4. Generate reports

### Debug Mode
Enable detailed logging:
```bash
# Backend with verbose logging
python -c "import logging; logging.basicConfig(level=logging.DEBUG)"
uvicorn app.main:app --reload
```

---

## 📚 API Documentation

### Interactive API Docs
When backend is running, visit: http://localhost:8000/docs

This shows:
- All endpoints
- Request/response schemas
- Try it out feature
- Curl examples

### Key Endpoints

#### Authentication
```
POST /api/auth/register
POST /api/auth/login
```

#### Chatbot
```
POST /api/chatbot/message
GET /api/chatbot/history
```

#### Assessments
```
POST /api/assessments/phq-9
POST /api/assessments/gad-7
GET /api/assessments/history
```

#### Predictions
```
GET /api/predictions/current
POST /api/predictions/generate
```

#### Admin
```
GET /api/admin/dashboard
GET /api/admin/reports
```

See http://localhost:8000/docs for complete list with examples.

---

## 🔧 Configuration

### Backend Configuration

**File**: `backend/app/utils/auth.py`

```python
SECRET_KEY = "your-secret-key-here"  # CHANGE THIS!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
```

**File**: `backend/app/main.py`

```python
app = FastAPI(
    title="Mental Health Support System",
    description="AI-powered mental health management",
    version="1.0.0"
)
```

### Frontend Configuration

**File**: `frontend/js/api.js`

```javascript
const API_BASE_URL = 'http://localhost:8000/api';
```

Change this if using different server address.

### Database Configuration

Default location: `mental_health.db`

To change:
```python
# backend/app/models/database.py
DATABASE_PATH = Path(__file__).parent.parent.parent / "custom_db.db"
```

---

## 🐛 Troubleshooting

### Problem: "Port 8000 already in use"
```bash
# Find process using port 8000
netstat -ano | findstr :8000  # Windows

# Kill process
taskkill /PID <PID> /F        # Windows

# Or use different port
uvicorn app.main:app --port 8001
```

### Problem: "No module named 'nltk'"
```bash
pip install nltk
python -c "import nltk; nltk.download('vader_lexicon')"
```

### Problem: "CORS Error"
- Ensure backend is running on port 8000
- Check API_BASE_URL in frontend/js/api.js
- Allow browser console to see detailed error

### Problem: "Database locked"
```bash
# Delete and reinitialize
rm mental_health.db
python backend/app/models/database.py
```

### Problem: "Slow Performance"
- Check available RAM
- Close unused processes
- Clear browser cache
- Restart servers

---

## 📊 Database

### SQLite Database Files
- Location: `mental_health.db` (project root)
- Tables: 9 main tables + indexes
- Size: ~1MB for normal use

### Backup Database
```bash
# Copy the database file
copy mental_health.db mental_health_backup.db
```

### Access Database Directly
```bash
sqlite3 mental_health.db
.tables                    # List all tables
SELECT * FROM users;       # View users
.exit                      # Exit
```

---

## 🔐 Security Notes

1. **Change SECRET_KEY** before production
2. **Use HTTPS** for production deployment
3. **Strong passwords** for admin accounts
4. **Regular backups** of database
5. **Update dependencies** regularly
6. **Use environment variables** for secrets

```bash
# Example: Set environment variables
set MENTAL_HEALTH_SECRET_KEY=your-secure-key
set DATABASE_URL=sqlite:///path/to/db.db
```

---

## 📈 Performance Tips

1. **Use database indexes** (already configured)
2. **Limit chat history** queries
3. **Cache assessments** results
4. **Optimize NLP** calls
5. **Clean old logs** regularly

---

## 📞 Support

### Common Issues
- See Troubleshooting section above
- Check browser console for errors
- Review API documentation

### Logs
- Backend logs appear in terminal
- Frontend errors in browser console (F12)
- Database queries can be logged

---

## 🎯 Next Steps

1. ✅ Complete installation
2. ✅ Run the system
3. ✅ Test core features
4. ✅ Create user accounts
5. ⬜ Customize for your institution
6. ⬜ Train on institutional data
7. ⬜ Deploy to production server

---

## 📚 Additional Resources

- FastAPI Docs: https://fastapi.tiangolo.com/
- TextBlob Docs: https://textblob.readthedocs.io/
- NLTK Docs: https://www.nltk.org/
- SQLite Docs: https://www.sqlite.org/docs.html
- Mental Health Resources: https://www.mentalhealth.gov/

---

**System Version**: 1.0.0
**Last Updated**: 2024
**Status**: Production Ready
