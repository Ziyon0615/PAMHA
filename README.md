# Mental Health Support System

A research prototype for screening, behavioral risk estimation, chatbot support, counseling requests, and role-based mental-health workflows in an academic institution. It uses validated questionnaire scoring and transparent rule-based risk estimates; it is not a diagnostic or emergency-care system.

## 🎯 Features

### Student Dashboard
- **AI-Powered Chatbot**: Real-time mental health support with NLP-based emotional recognition
- **Mental Health Assessments**: PHQ-9 (Depression), GAD-7 (Anxiety), DASS-21 (Stress) questionnaires
- **Risk Estimation**: Transparent rule-based estimation from validated behavioral inputs
- **Personalized Recommendations**: AI-generated wellness recommendations
- **Assessment History**: Track mental health progress over time

### Counselor Interface
- **Student Management**: View assigned students and their risk levels
- **Risk Analysis**: Access student predictions and assessment trends
- **Session Tracking**: Schedule and manage counseling sessions
- **Behavioral Insights**: Analyze student behavioral patterns

### Administrator Dashboard
- **Institutional Analytics**: System-wide mental health statistics
- **Report Generation**: Mental health overview and counselor workload reports
- **Risk Monitoring**: Track high-risk student populations
- **System Management**: User and role management

## 🏗️ System Architecture

```
Mental Health Support System
├── Backend (FastAPI + Python)
│   ├── Authentication & Security
│   ├── NLP Services (TextBlob, VADER)
│   ├── ML Prediction Services
│   ├── Database Management (SQLite)
│   └── REST APIs
└── Frontend (HTML, CSS, JavaScript)
    ├── Student Interface
    ├── Counselor Dashboard
    ├── Admin Dashboard
    └── Real-time Chatbot UI
```

## 🚀 Quick Start (Windows)

### Prerequisites
- Python 3.8 or higher (the Windows `py` launcher is recommended)
- Internet access for the first dependency installation

### Recommended start

From the project folder, run:

```powershell
.\start.bat
```

The script creates/uses `backend\venv`, installs dependencies, initializes SQLite, and starts both the API and web interface at `http://localhost:8000`.

### Manual setup

1. **Clone/Extract the project**
```bash
cd mental-health-system
```

2. **Create Virtual Environment**
```bash
py -m venv backend\venv
.\backend\venv\Scripts\Activate.ps1
```

3. **Install Dependencies**
```bash
python -m pip install -r requirements.txt
```

4. **Initialize Database**
```powershell
cd backend
python -c "from app.models.database import init_db; init_db()"
```

5. **Set a secret outside local development**
```powershell
$env:MENTAL_HEALTH_SECRET_KEY = "replace-with-a-long-random-secret"
```

6. **Run the application**
```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://localhost:8000`. The FastAPI application serves both the API and frontend, so a second frontend server is not needed.

## ☁️ Production Deployment

The production architecture is split across three services:

- **Vercel** serves the static frontend from the `frontend` root directory.
- **Render** runs the FastAPI backend using the repository's `render.yaml` Blueprint.
- **Neon** provides persistent PostgreSQL storage.

### 1. Neon

Create a Neon project and copy both connection strings:

- Pooled connection string → `DATABASE_URL` (normal application requests)
- Direct connection string → `DATABASE_URL_UNPOOLED` (schema migration)

Do not commit either value.

### 2. Render backend

Create a Blueprint from this repository. Render reads `render.yaml`. During initial setup, provide:

```text
DATABASE_URL=<Neon pooled connection string>
DATABASE_URL_UNPOOLED=<Neon direct connection string>
MENTAL_HEALTH_ALLOWED_ORIGINS=https://your-vercel-project.vercel.app
```

Render generates `MENTAL_HEALTH_SECRET_KEY`. Application startup creates the Neon schema before accepting requests, which also works on Render's free web-service plan. After deployment, verify:

```text
https://your-render-service.onrender.com/api/health
```

Create the first hosted administrator from a Render Shell:

```bash
python backend/provision_user.py --role admin --username admin --email admin@example.edu --first-name System --last-name Administrator
```

### 3. Vercel frontend

Import the same repository into Vercel and set the project **Root Directory** to `frontend`. Add this build-time environment variable for Production and Preview:

```text
BACKEND_API_URL=https://your-render-service.onrender.com
```

The Vercel build writes the Render API address into the generated frontend configuration. Redeploy after changing the variable.

## ✅ Smoke Test

The isolated smoke test uses a temporary database and never changes the normal application database:

```powershell
.\backend\venv\Scripts\python.exe backend\tests\smoke_test.py
```

It checks registration and login validation, all three assessments, chatbot safety routing, predictions, counseling sessions, counselor notifications, and administrator reports.

## 👥 Accounts

- Public registration creates student accounts only.
- Counselor and administrator accounts must be provisioned institutionally; they cannot be self-selected on the public registration form.
- Passwords require at least 8 characters with uppercase, lowercase, and a number.

Create an administrator from the project folder. The password is requested securely and is not placed in shell history:

```powershell
.\backend\venv\Scripts\python.exe backend\provision_user.py --role admin --username admin --email admin@example.edu --first-name System --last-name Administrator
```

Use the same command with `--role counselor` to create a counselor. For a hosted environment, `--password-env VARIABLE_NAME` can read the password from a protected environment variable.

## 📊 Available Assessments

### PHQ-9: Depression Screening
- 9 questions
- Scores: 0-27
- Risk Levels: Minimal, Mild, Moderate, Moderately Severe, Severe

### GAD-7: Anxiety Screening
- 7 questions
- Scores: 0-21
- Risk Levels: Minimal, Mild, Moderate, Severe

### DASS-21: Depression, Anxiety, Stress
- 21 questions covering three domains
- Comprehensive mental health assessment

## 🤖 AI/ML Components

### NLP Service
- **Sentiment Analysis**: VADER + TextBlob
- **Emotion Detection**: Keyword-based emotional recognition
- **Empathetic Responses**: Context-aware, supportive chatbot responses
- **Crisis Detection**: Identifies critical situations requiring immediate intervention

### Prediction Service
- **PHQ-9/GAD-7/DASS-21 Scoring**: Automated questionnaire analysis
- **Behavioral Pattern Analysis**: Risk assessment from activity logs
- **Risk Estimation**: Rule-based depression, anxiety, and stress risk scoring from bounded behavioral inputs
- **Personalized Recommendations**: Action items based on risk level

## 🔐 Security Features

- JWT-based authentication
- Password hashing (PBKDF2)
- Role-based access control (RBAC)
- Restricted CORS origins (configurable with `MENTAL_HEALTH_ALLOWED_ORIGINS`)
- Client- and server-side validation for registration, login, assessments, and behavioral inputs
- Public registration restricted to the student role

## 📱 API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login

### Chatbot
- `POST /api/chatbot/message` - Send message
- `GET /api/chatbot/history` - Get conversation history

### Assessments
- `POST /api/assessments/phq-9` - Submit PHQ-9
- `POST /api/assessments/gad-7` - Submit GAD-7
- `POST /api/assessments/dass-21` - Submit DASS-21
- `GET /api/assessments/history` - Get assessment history

### Predictions
- `GET /api/predictions/current` - Get current prediction
- `POST /api/predictions/generate` - Generate new prediction

### Admin
- `GET /api/admin/dashboard` - Admin dashboard data
- `GET /api/admin/reports` - Generate reports

## 🗄️ Database Schema

The system uses SQLite with the following main tables:
- **users** - User accounts and authentication
- **student_profiles** - Student information
- **counselor_profiles** - Counselor details
- **mental_health_assessments** - Assessment responses and scores
- **chatbot_conversations** - Chat history with sentiment
- **mental_health_predictions** - ML predictions
- **counseling_sessions** - Session management
- **user_activity_log** - Behavioral tracking
- **notifications** - User notifications
- **admin_reports** - Generated reports

## 🔧 Configuration

### Runtime environment variables
```powershell
$env:MENTAL_HEALTH_SECRET_KEY = "replace-with-a-long-random-secret"
$env:MENTAL_HEALTH_ALLOWED_ORIGINS = "http://localhost:8000,http://127.0.0.1:8000"
$env:MENTAL_HEALTH_DB_PATH = "C:\path\to\mental_health.db"
```

### Database

- Local default: `backend/mental_health.db` (SQLite)
- Hosted: `DATABASE_URL` and `DATABASE_URL_UNPOOLED` (Neon PostgreSQL)

### API Base URL (Frontend)
The frontend uses the same origin:
```javascript
const API_BASE_URL = '/api';
```

## 📈 Usage Examples

### 1. Register and Login
1. Click "Register" tab
2. Fill in details
3. Create a student account using a strong password
4. Log in with the new credentials

### 2. Take an Assessment
1. Navigate to "Assessments"
2. Click "Start Assessment"
3. Answer all questions
4. View results and recommendations

### 3. Chat with Support Bot
1. Go to "Chat Support"
2. Type your message
3. Receive empathetic, context-aware responses
4. View sentiment analysis

### 4. Track Progress (Admin)
1. Go to Admin Dashboard
2. View system statistics
3. Generate reports
4. Monitor at-risk students

## 🐛 Troubleshooting

### Backend Won't Start
```bash
# Check if port 8000 is in use
netstat -an | grep 8000

# Run on different port
uvicorn app.main:app --port 8001
```

### Database Errors
```bash
# Reinitialize database
python -c "from app.models.database import init_db; init_db()"
```

### CORS Issues
- Ensure backend is running
- Check API_BASE_URL in frontend/js/api.js
- Browser console shows detailed errors

### NLP Import Errors
```bash
# Reinstall dependencies
pip install --upgrade textblob nltk
python -c "import nltk; nltk.download('vader_lexicon')"
```

## 📚 Project Structure

```
mental-health-system/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── models/
│   │   │   ├── database.py      # Database setup
│   │   │   └── schemas.py       # Pydantic models
│   │   ├── services/
│   │   │   ├── nlp_service.py   # NLP and chatbot
│   │   │   └── prediction_service.py  # ML predictions
│   │   ├── routes/              # API routes
│   │   └── utils/
│   │       └── auth.py          # Authentication
│   └── requirements.txt
├── frontend/
│   ├── public/
│   │   └── index.html
│   ├── css/
│   │   ├── style.css
│   │   ├── dashboard.css
│   │   └── chatbot.css
│   └── js/
│       ├── api.js
│       ├── auth.js
│       ├── dashboard.js
│       ├── chatbot.js
│       ├── assessments.js
│       └── ui.js
└── README.md
```

## 🎓 Research Hypotheses

**H₁**: Machine learning techniques significantly enhance assessment and prediction of depression and anxiety.

**H₂**: NLP significantly improves chatbot ability to recognize emotional cues and generate appropriate responses.

**H₃**: The AI-powered framework has significant positive impact on mental health awareness and support accessibility.

## 🤝 Contributing

To extend the system:

1. Add new assessment types in `backend/app/services/prediction_service.py`
2. Enhance NLP capabilities in `backend/app/services/nlp_service.py`
3. Add new API endpoints in `backend/app/main.py`
4. Update frontend components as needed

## 📄 License

This project is designed for academic research and institutional use.

## 🆘 Support

For issues or questions:
1. Check the Troubleshooting section
2. Review API documentation at `http://localhost:8000/docs` (when backend is running)
3. Check browser console for frontend errors
4. Review backend logs for API errors

## 🎯 Future Enhancements

- Advanced ML models (Random Forest, Neural Networks)
- Mobile app (React Native)
- Real-time notifications and alerts
- Video counseling integration
- Social features and peer support groups
- Enhanced reporting with visualizations
- Integration with institutional systems
- Multi-language support

---

**Version**: 1.0.0
**Last Updated**: 2024
**Status**: Research Prototype
