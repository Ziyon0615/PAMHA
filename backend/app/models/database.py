import sqlite3
import os
from datetime import datetime
from pathlib import Path

DATABASE_PATH = Path(
    os.getenv(
        "MENTAL_HEALTH_DB_PATH",
        str(Path(__file__).parent.parent.parent / "mental_health.db")
    )
).resolve()

def _connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Initialize the database with all required tables."""
    conn = _connect()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'counselor', 'teacher', 'admin')),
            first_name TEXT,
            last_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT 1
        )
    """)

    # Student profiles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            student_id TEXT UNIQUE,
            major TEXT,
            academic_year INTEGER,
            gpa REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Counselor profiles table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS counselor_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            specialization TEXT,
            license_number TEXT,
            office_location TEXT,
            availability_hours TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Mental health assessments (Questionnaire responses)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mental_health_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            assessment_type TEXT CHECK(assessment_type IN ('PHQ-9', 'GAD-7', 'DASS-21')),
            score INTEGER NOT NULL,
            risk_level TEXT CHECK(risk_level IN ('low', 'moderate', 'high', 'severe')),
            responses TEXT,
            assessment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Chatbot conversations
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chatbot_conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            sentiment TEXT CHECK(sentiment IN ('positive', 'neutral', 'negative')),
            emotion_detected TEXT,
            session_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Counseling sessions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS counseling_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            counselor_id INTEGER NOT NULL,
            session_date TIMESTAMP,
            duration_minutes INTEGER,
            session_notes TEXT,
            risk_assessment TEXT,
            recommended_follow_up TEXT,
            status TEXT CHECK(status IN ('scheduled', 'completed', 'cancelled')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(student_id) REFERENCES users(id),
            FOREIGN KEY(counselor_id) REFERENCES users(id)
        )
    """)

    # Mental health predictions (ML model output)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mental_health_predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            depression_risk_score REAL,
            anxiety_risk_score REAL,
            stress_risk_score REAL,
            overall_risk_level TEXT CHECK(overall_risk_level IN ('low', 'moderate', 'high', 'severe')),
            prediction_reason TEXT,
            recommended_action TEXT,
            prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reviewed_by_counselor_id INTEGER,
            reviewed_at TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(reviewed_by_counselor_id) REFERENCES users(id)
        )
    """)

    # User activity log (for behavioral pattern analysis)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity_type TEXT NOT NULL,
            activity_description TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # Admin reports
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_by_id INTEGER NOT NULL,
            report_type TEXT NOT NULL,
            report_data TEXT,
            generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(created_by_id) REFERENCES users(id)
        )
    """)

    # Notifications
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            notification_type TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read BOOLEAN DEFAULT 0,
            action_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()
    print(f"Database initialized at {DATABASE_PATH}")

def get_db_connection():
    """Get a database connection."""
    conn = _connect()
    conn.row_factory = sqlite3.Row
    return conn

if __name__ == "__main__":
    init_db()
