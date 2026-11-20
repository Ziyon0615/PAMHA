"""
FastAPI main application with all routes and middleware
"""

from fastapi import FastAPI, Depends, HTTPException, status, Header, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path
import os
import json
from datetime import datetime

from app.models.database import init_db, get_db_connection, insert_and_get_id
from app.models.schemas import *
from app.utils.auth import create_access_token, hash_password, verify_password, verify_token, get_user_from_token
from app.services.nlp_service import NLPService
from app.services.prediction_service import MentalHealthPredictionService

# Initialize database on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    yield
    # Shutdown (if needed)

app = FastAPI(
    title="Mental Health Support System",
    description="AI-powered mental health management system for academic institutions",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "MENTAL_HEALTH_ALLOWED_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static frontend files
frontend_path = Path(__file__).parent.parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

# Helper function to get current user
def get_current_user(authorization: str = Header(None)) -> dict:
    """Extract and verify current user from JWT token."""
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth scheme")
        
        token_user = get_user_from_token(token)
        if not token_user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, username, role, is_active FROM users WHERE id = ?",
                (token_user['id'],)
            )
            user = cursor.fetchone()
        finally:
            conn.close()

        if not user or not bool(user['is_active']):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is inactive")

        return {
            "id": user['id'],
            "username": user['username'],
            "role": user['role']
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

def require_student(current_user: dict) -> None:
    if current_user['role'] != UserRole.STUDENT:
        raise HTTPException(status_code=403, detail="Assessments are available to students only")

def validate_assessment_responses(responses: list, expected_count: int, assessment_name: str) -> None:
    if len(responses) != expected_count:
        raise HTTPException(
            status_code=400,
            detail=f"{assessment_name} requires exactly {expected_count} responses"
        )
    if any(isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1, 2, 3) for value in responses):
        raise HTTPException(
            status_code=400,
            detail=f"{assessment_name} responses must be whole numbers from 0 to 3"
        )

def create_safety_notifications(cursor, student_user_id: int, title: str, message: str) -> None:
    cursor.execute(
        "SELECT id FROM users WHERE role IN (?, ?) AND is_active = TRUE",
        (UserRole.COUNSELOR, UserRole.ADMIN)
    )
    for recipient in cursor.fetchall():
        cursor.execute("""
            INSERT INTO notifications
            (user_id, notification_type, title, message, action_url)
            VALUES (?, 'safety_review', ?, ?, ?)
        """, (
            recipient['id'], title, message,
            f"/students/{student_user_id}/review"
        ))

# ============= AUTHENTICATION ROUTES =============

@app.post("/api/auth/register", response_model=dict)
async def register(user: UserCreate):
    """Register a new user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE email = ? OR username = ?", (user.email, user.username))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Hash password
        pwd_hash = hash_password(user.password)
        
        # Create user
        user_id = insert_and_get_id(cursor, """
            INSERT INTO users (username, email, password_hash, role, first_name, last_name)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user.username, user.email, pwd_hash, user.role, user.first_name, user.last_name))
        conn.commit()
        
        # If student, create profile
        if user.role == UserRole.STUDENT:
            cursor.execute("""
                INSERT INTO student_profiles (user_id) VALUES (?)
            """, (user_id,))
            conn.commit()
        
        return {"id": user_id, "message": "User registered successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/auth/login", response_model=dict)
async def login(login_data: UserLogin):
    """Login user and return JWT token."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "SELECT id, username, role, password_hash, is_active FROM users WHERE username = ?",
            (login_data.username,)
        )
        user = cursor.fetchone()
        
        if not user or not verify_password(login_data.password, user['password_hash']):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not bool(user['is_active']):
            raise HTTPException(status_code=403, detail="This account has been deactivated. Contact an administrator.")
        
        # Create token
        token_data = {
            "user_id": user['id'],
            "username": user['username'],
            "role": user['role']
        }
        access_token = create_access_token(token_data)
        
        return {"access_token": access_token, "token_type": "bearer", "role": user['role']}
    
    except HTTPException:
        raise
    finally:
        conn.close()

# ============= USER PROFILE ROUTES =============

@app.get("/api/users/profile", response_model=dict)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get current user's profile."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, username, email, first_name, last_name, role, created_at
            FROM users WHERE id = ?
        """, (current_user['id'],))
        
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return dict(user)
    finally:
        conn.close()

@app.put("/api/users/profile", response_model=dict)
async def update_profile(updates: dict, current_user: dict = Depends(get_current_user)):
    """Update user profile."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Only allow updating specific fields
        allowed_fields = ['first_name', 'last_name']
        update_data = {k: v for k, v in updates.items() if k in allowed_fields}
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No valid fields to update")
        
        set_clause = ", ".join([f"{k} = ?" for k in update_data.keys()])
        values = list(update_data.values()) + [current_user['id']]
        
        cursor.execute(f"""
            UPDATE users SET {set_clause}, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, values)
        
        conn.commit()
        return {"message": "Profile updated successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

# ============= CHATBOT ROUTES =============

@app.post("/api/chatbot/message", response_model=ChatResponse)
async def chat(message: ChatMessage, current_user: dict = Depends(get_current_user)):
    """Send message to chatbot and get response."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        user_message = message.message.strip()
        if not user_message:
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Analyze message
        sentiment, sentiment_score = NLPService.detect_sentiment(user_message)
        emotion = NLPService.detect_emotions(user_message)
        response_text = NLPService.generate_response(user_message, emotion)
        crisis_language_detected = NLPService.contains_crisis_language(user_message)
        
        # Generate session ID if not provided
        session_id = message.session_id or f"session_{current_user['id']}_{datetime.now().timestamp()}"
        
        # Store conversation in database
        cursor.execute("""
            INSERT INTO chatbot_conversations 
            (user_id, message, response, sentiment, emotion_detected, session_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (current_user['id'], user_message, response_text, sentiment, emotion, session_id))

        if crisis_language_detected:
            create_safety_notifications(
                cursor,
                current_user['id'],
                "Urgent chat review requested",
                "A student message contained language that requires prompt human review."
            )
        
        conn.commit()
        
        return ChatResponse(
            response=response_text,
            sentiment=sentiment,
            emotion_detected=emotion,
            session_id=session_id
        )
    
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/chatbot/history", response_model=list)
async def get_chat_history(session_id: str = None, current_user: dict = Depends(get_current_user)):
    """Get chatbot conversation history."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        if session_id:
            query = """
                SELECT message, response, sentiment, emotion_detected, created_at
                FROM chatbot_conversations
                WHERE user_id = ? AND session_id = ?
                ORDER BY created_at ASC
            """
            cursor.execute(query, (current_user['id'], session_id))
        else:
            query = """
                SELECT message, response, sentiment, emotion_detected, created_at
                FROM chatbot_conversations
                WHERE user_id = ?
                ORDER BY created_at DESC LIMIT 50
            """
            cursor.execute(query, (current_user['id'],))
        
        conversations = [dict(row) for row in cursor.fetchall()]
        return conversations
    
    finally:
        conn.close()

# ============= MENTAL HEALTH ASSESSMENT ROUTES =============

@app.post("/api/assessments/phq-9", response_model=dict)
async def submit_phq9(responses: list = Body(...), current_user: dict = Depends(get_current_user)):
    """Submit PHQ-9 depression screening assessment."""
    require_student(current_user)
    validate_assessment_responses(responses, 9, "PHQ-9")
    
    score, severity, recommendation = MentalHealthPredictionService.assess_phq_9(responses)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Store assessment
        cursor.execute("""
            INSERT INTO mental_health_assessments
            (user_id, assessment_type, score, risk_level, responses)
            VALUES (?, ?, ?, ?, ?)
        """, (current_user['id'], AssessmentType.PHQ_9, score, 
              "high" if score >= 15 else "moderate" if score >= 10 else "low", 
              json.dumps(responses)))

        requires_follow_up = responses[8] > 0
        if requires_follow_up:
            create_safety_notifications(
                cursor,
                current_user['id'],
                "PHQ-9 safety follow-up required",
                "A student selected a non-zero response to PHQ-9 item 9. A qualified professional should review the response promptly."
            )
            recommendation = (
                "Your response to item 9 needs a prompt, private follow-up with a qualified counselor. "
                "If you may act on these thoughts, contact local emergency services now."
            )
        
        conn.commit()
        
        return {
            "score": score,
            "severity": severity,
            "recommendation": recommendation,
            "requires_follow_up": requires_follow_up
        }
    
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/assessments/gad-7", response_model=dict)
async def submit_gad7(responses: list = Body(...), current_user: dict = Depends(get_current_user)):
    """Submit GAD-7 anxiety screening assessment."""
    require_student(current_user)
    validate_assessment_responses(responses, 7, "GAD-7")
    
    score, severity, recommendation = MentalHealthPredictionService.assess_gad_7(responses)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Store assessment
        cursor.execute("""
            INSERT INTO mental_health_assessments
            (user_id, assessment_type, score, risk_level, responses)
            VALUES (?, ?, ?, ?, ?)
        """, (current_user['id'], AssessmentType.GAD_7, score,
              "high" if score >= 15 else "moderate" if score >= 10 else "low",
              json.dumps(responses)))
        
        conn.commit()
        
        return {
            "score": score,
            "severity": severity,
            "recommendation": recommendation
        }
    
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/assessments/dass-21", response_model=dict)
async def submit_dass21(responses: list = Body(...), current_user: dict = Depends(get_current_user)):
    """Submit DASS-21 depression, anxiety, and stress screening assessment."""
    require_student(current_user)
    validate_assessment_responses(responses, 21, "DASS-21")
    scores, overall_severity, recommendation = MentalHealthPredictionService.assess_dass_21(responses)

    risk_map = {
        "normal": "low",
        "mild": "low",
        "moderate": "moderate",
        "severe": "high",
        "extremely severe": "severe"
    }
    risk_level = risk_map.get(overall_severity, "moderate")
    summary_score = max(scores['depression'], scores['anxiety'], scores['stress'])

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO mental_health_assessments
            (user_id, assessment_type, score, risk_level, responses)
            VALUES (?, ?, ?, ?, ?)
        """, (
            current_user['id'], AssessmentType.DASS_21, summary_score,
            risk_level, json.dumps(responses)
        ))

        if risk_level in ("high", "severe"):
            create_safety_notifications(
                cursor,
                current_user['id'],
                "DASS-21 review recommended",
                "A student received a high DASS-21 subscale result that requires human review."
            )

        conn.commit()
        return {
            "score": summary_score,
            "scores": scores,
            "severity": overall_severity,
            "risk_level": risk_level,
            "recommendation": recommendation,
            "requires_follow_up": risk_level in ("high", "severe")
        }
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/assessments/history", response_model=list)
async def get_assessment_history(current_user: dict = Depends(get_current_user)):
    """Get user's assessment history."""
    require_student(current_user)
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT assessment_type, score, risk_level, assessment_date
            FROM mental_health_assessments
            WHERE user_id = ?
            ORDER BY assessment_date DESC LIMIT 20
        """, (current_user['id'],))
        
        assessments = [dict(row) for row in cursor.fetchall()]
        return assessments
    
    finally:
        conn.close()

# ============= HEALTH PREDICTION ROUTES =============

@app.get("/api/predictions/current", response_model=dict)
async def get_current_prediction(current_user: dict = Depends(get_current_user)):
    """Get current mental health risk prediction."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get most recent prediction
        cursor.execute("""
            SELECT depression_risk_score, anxiety_risk_score, stress_risk_score,
                   overall_risk_level, prediction_reason, recommended_action
            FROM mental_health_predictions
            WHERE user_id = ?
            ORDER BY prediction_date DESC LIMIT 1
        """, (current_user['id'],))
        
        prediction = cursor.fetchone()
        if prediction:
            return dict(prediction)
        
        return {
            "depression_risk_score": 0.0,
            "anxiety_risk_score": 0.0,
            "stress_risk_score": 0.0,
            "overall_risk_level": "not_assessed",
            "prediction_reason": "No predictions yet",
            "recommended_action": ""
        }
    
    finally:
        conn.close()

@app.post("/api/predictions/generate", response_model=dict)
async def generate_prediction(behavioral_data: BehavioralData, current_user: dict = Depends(get_current_user)):
    """Generate mental health risk prediction based on behavioral data."""
    try:
        # Get predictions
        dep_risk, anx_risk, str_risk, risk_level, reason = \
            MentalHealthPredictionService.predict_risk_from_behavioral_data(behavioral_data.model_dump())
        
        recommendations = MentalHealthPredictionService.generate_recommendations(
            dep_risk, anx_risk, str_risk, risk_level
        )
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Store prediction
            cursor.execute("""
                INSERT INTO mental_health_predictions
                (user_id, depression_risk_score, anxiety_risk_score, stress_risk_score,
                 overall_risk_level, prediction_reason, recommended_action)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (current_user['id'], dep_risk, anx_risk, str_risk, risk_level, 
                  reason, "; ".join(recommendations)))
            
            conn.commit()
            
            return {
                "depression_risk": dep_risk,
                "anxiety_risk": anx_risk,
                "stress_risk": str_risk,
                "overall_risk_level": risk_level,
                "reason": reason,
                "recommendations": recommendations
            }
        
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            conn.close()
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============= COUNSELOR ROUTES =============

@app.get("/api/counselors", response_model=list)
async def get_available_counselors(current_user: dict = Depends(get_current_user)):
    """List active counselors available for session requests."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT u.id, u.first_name, u.last_name, cp.specialization,
                   cp.office_location, cp.availability_hours
            FROM users u
            LEFT JOIN counselor_profiles cp ON cp.user_id = u.id
            WHERE u.role = ? AND u.is_active = TRUE
            ORDER BY u.first_name, u.last_name
        """, (UserRole.COUNSELOR,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

@app.post("/api/sessions", response_model=dict)
async def create_counseling_session(
    session: CounselingSessionCreate,
    current_user: dict = Depends(get_current_user)
):
    """Allow a student to request a future counseling session."""
    if current_user['role'] != UserRole.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can request counseling sessions")

    now = datetime.now(session.session_date.tzinfo) if session.session_date.tzinfo else datetime.now()
    if session.session_date <= now:
        raise HTTPException(status_code=400, detail="Session date must be in the future")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id FROM users WHERE id = ? AND role = ? AND is_active = TRUE",
            (session.counselor_id, UserRole.COUNSELOR)
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Counselor not found")

        session_id = insert_and_get_id(cursor, """
            INSERT INTO counseling_sessions
            (student_id, counselor_id, session_date, duration_minutes, status)
            VALUES (?, ?, ?, ?, 'scheduled')
        """, (
            current_user['id'], session.counselor_id,
            session.session_date.isoformat(), session.duration_minutes
        ))
        conn.commit()
        return {"id": session_id, "message": "Counseling session requested successfully"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.get("/api/sessions", response_model=list)
async def get_counseling_sessions(current_user: dict = Depends(get_current_user)):
    """List sessions relevant to the signed-in user."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        base_query = """
            SELECT cs.id, cs.student_id, cs.counselor_id, cs.session_date,
                   cs.duration_minutes, cs.status,
                   us.first_name || ' ' || us.last_name AS student_name,
                   uc.first_name || ' ' || uc.last_name AS counselor_name
            FROM counseling_sessions cs
            JOIN users us ON us.id = cs.student_id
            JOIN users uc ON uc.id = cs.counselor_id
        """
        if current_user['role'] == UserRole.STUDENT:
            cursor.execute(base_query + " WHERE cs.student_id = ? ORDER BY cs.session_date", (current_user['id'],))
        elif current_user['role'] == UserRole.COUNSELOR:
            cursor.execute(base_query + " WHERE cs.counselor_id = ? ORDER BY cs.session_date", (current_user['id'],))
        elif current_user['role'] == UserRole.ADMIN:
            cursor.execute(base_query + " ORDER BY cs.session_date")
        else:
            raise HTTPException(status_code=403, detail="This role cannot access counseling sessions")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

@app.get("/api/counselor/students", response_model=list)
async def get_counselor_students(current_user: dict = Depends(get_current_user)):
    """Get list of students assigned to counselor."""
    if current_user['role'] != UserRole.COUNSELOR:
        raise HTTPException(status_code=403, detail="Only counselors can access this")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # For now, return all students (can be modified for assignment system)
        cursor.execute("""
            SELECT u.id, u.username, u.first_name, u.last_name, sp.student_id
            FROM users u
            LEFT JOIN student_profiles sp ON u.id = sp.user_id
            WHERE u.role = ?
            ORDER BY u.first_name
        """, (UserRole.STUDENT,))
        
        students = [dict(row) for row in cursor.fetchall()]
        return students
    
    finally:
        conn.close()

@app.get("/api/counselor/high-risk-students", response_model=list)
async def get_high_risk_students(current_user: dict = Depends(get_current_user)):
    """Return students whose latest prediction is high or severe."""
    if current_user['role'] != UserRole.COUNSELOR:
        raise HTTPException(status_code=403, detail="Only counselors can access this")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT u.id, u.first_name, u.last_name, mp.overall_risk_level,
                   mp.prediction_reason, mp.prediction_date
            FROM users u
            JOIN mental_health_predictions mp ON mp.user_id = u.id
            WHERE u.role = ?
              AND mp.id = (
                  SELECT mp2.id FROM mental_health_predictions mp2
                  WHERE mp2.user_id = u.id
                  ORDER BY mp2.prediction_date DESC, mp2.id DESC LIMIT 1
              )
              AND mp.overall_risk_level IN ('high', 'severe')
            ORDER BY mp.prediction_date DESC
        """, (UserRole.STUDENT,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

@app.get("/api/notifications", response_model=list)
async def get_notifications(current_user: dict = Depends(get_current_user)):
    """Return the signed-in user's recent safety and system notifications."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, notification_type, title, message, is_read, action_url, created_at
            FROM notifications
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC LIMIT 50
        """, (current_user['id'],))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

@app.get("/api/counselor/student/{student_id}/predictions", response_model=list)
async def get_student_predictions(student_id: int, current_user: dict = Depends(get_current_user)):
    """Get predictions for a specific student."""
    if current_user['role'] != UserRole.COUNSELOR:
        raise HTTPException(status_code=403, detail="Only counselors can access this")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT depression_risk_score, anxiety_risk_score, stress_risk_score,
                   overall_risk_level, prediction_reason, prediction_date
            FROM mental_health_predictions
            WHERE user_id = ?
            ORDER BY prediction_date DESC LIMIT 10
        """, (student_id,))
        
        predictions = [dict(row) for row in cursor.fetchall()]
        return predictions
    
    finally:
        conn.close()

# ============= ADMIN ROUTES =============

@app.get("/api/admin/users", response_model=list)
async def list_users(current_user: dict = Depends(get_current_user)):
    """List every user account for administrator account management."""
    if current_user['role'] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can access this")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, username, email, first_name, last_name, role, is_active, created_at
            FROM users
            ORDER BY
                CASE role
                    WHEN 'admin' THEN 1
                    WHEN 'counselor' THEN 2
                    WHEN 'teacher' THEN 3
                    ELSE 4
                END,
                last_name,
                first_name,
                username
        """)
        users = []
        for row in cursor.fetchall():
            user = dict(row)
            user['is_active'] = bool(user['is_active'])
            user['is_current'] = user['id'] == current_user['id']
            users.append(user)
        return users
    finally:
        conn.close()

@app.put("/api/admin/users/{user_id}/status", response_model=dict)
async def update_user_status(
    user_id: int,
    status_update: dict,
    current_user: dict = Depends(get_current_user)
):
    """Activate or deactivate a user account."""
    if current_user['role'] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can access this")

    is_active = status_update.get('is_active')
    if not isinstance(is_active, bool):
        raise HTTPException(status_code=400, detail="is_active must be true or false")
    if user_id == current_user['id'] and not is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, username, is_active FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        cursor.execute(
            "UPDATE users SET is_active = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (is_active, user_id)
        )
        conn.commit()
        return {
            "id": user_id,
            "username": user['username'],
            "is_active": is_active,
            "message": f"Account {'activated' if is_active else 'deactivated'} successfully"
        }
    except HTTPException:
        raise
    except Exception as error:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(error))
    finally:
        conn.close()

@app.get("/api/admin/dashboard", response_model=dict)
async def admin_dashboard(current_user: dict = Depends(get_current_user)):
    """Get admin dashboard data."""
    if current_user['role'] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can access this")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Total students
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE role = ?", (UserRole.STUDENT,))
        total_students = cursor.fetchone()['count']
        
        # At-risk students
        cursor.execute("""
            SELECT COUNT(DISTINCT user_id) as count FROM mental_health_predictions
            WHERE overall_risk_level IN ('high', 'severe')
        """)
        at_risk_students = cursor.fetchone()['count']
        
        # Recent assessments
        cursor.execute("""
            SELECT u.first_name, u.last_name, a.assessment_type, a.score, a.assessment_date
            FROM mental_health_assessments a
            JOIN users u ON a.user_id = u.id
            ORDER BY a.assessment_date DESC LIMIT 10
        """)
        recent_assessments = [dict(row) for row in cursor.fetchall()]
        
        # Upcoming sessions
        cursor.execute("""
            SELECT us.first_name, us.last_name, uc.first_name as counselor_first_name,
                   cs.session_date, cs.status
            FROM counseling_sessions cs
            JOIN users us ON cs.student_id = us.id
            JOIN users uc ON cs.counselor_id = uc.id
            WHERE cs.status = 'scheduled' AND cs.session_date > CURRENT_TIMESTAMP
            ORDER BY cs.session_date LIMIT 10
        """)
        upcoming_sessions = [dict(row) for row in cursor.fetchall()]
        
        return {
            "total_students": total_students,
            "at_risk_students": at_risk_students,
            "recent_assessments": recent_assessments,
            "upcoming_sessions": upcoming_sessions
        }
    
    finally:
        conn.close()

@app.get("/api/admin/reports", response_model=dict)
async def generate_report(report_type: str, current_user: dict = Depends(get_current_user)):
    """Generate institutional reports."""
    if current_user['role'] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can access this")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        if report_type == "mental_health_overview":
            # Overall mental health statistics
            cursor.execute("""
                SELECT overall_risk_level, COUNT(*) as count
                FROM mental_health_predictions
                GROUP BY overall_risk_level
            """)
            risk_distribution = {row['overall_risk_level']: row['count'] for row in cursor.fetchall()}
            
            return {
                "report_type": report_type,
                "risk_distribution": risk_distribution,
                "timestamp": datetime.now().isoformat()
            }
        
        elif report_type == "counselor_workload":
            # Counselor workload
            cursor.execute("""
                SELECT uc.id, uc.first_name, uc.last_name, COUNT(cs.id) as session_count
                FROM users uc
                LEFT JOIN counseling_sessions cs ON uc.id = cs.counselor_id
                WHERE uc.role = ?
                GROUP BY uc.id
            """, (UserRole.COUNSELOR,))
            
            counselor_workload = [dict(row) for row in cursor.fetchall()]
            return {
                "report_type": report_type,
                "counselor_workload": counselor_workload,
                "timestamp": datetime.now().isoformat()
            }
        
        else:
            raise HTTPException(status_code=400, detail="Invalid report type")
    
    finally:
        conn.close()

# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

# Serve frontend root
@app.get("/")
async def read_root():
    """Serve the index.html file."""
    from fastapi.responses import FileResponse
    index_path = Path(__file__).parent.parent.parent / "frontend" / "public" / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Mental Health Support System - API Ready"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
