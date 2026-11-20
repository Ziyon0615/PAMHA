from datetime import datetime
from enum import Enum
import re

class UserRole(str, Enum):
    STUDENT = "student"
    COUNSELOR = "counselor"
    TEACHER = "teacher"
    ADMIN = "admin"

class RiskLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    SEVERE = "severe"

class Sentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"

class AssessmentType(str, Enum):
    PHQ_9 = "PHQ-9"  # Depression screening
    GAD_7 = "GAD-7"  # Anxiety screening
    DASS_21 = "DASS-21"  # Depression, Anxiety, Stress

class SessionStatus(str, Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

# Pydantic models for request/response
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Literal

class UserBase(BaseModel):
    username: str
    email: str
    first_name: str
    last_name: str
    role: UserRole

    @field_validator('username')
    @classmethod
    def validate_username(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r'[A-Za-z0-9_.-]{3,30}', value):
            raise ValueError('Username must be 3-30 characters and use only letters, numbers, dots, underscores, or hyphens')
        return value

    @field_validator('email')
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if len(value) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
            raise ValueError('Enter a valid email address')
        return value

    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = ' '.join(value.strip().split())
        if not 2 <= len(value) <= 50:
            raise ValueError('Name must be between 2 and 50 characters')
        if not re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ' -]+", value):
            raise ValueError('Name contains unsupported characters')
        return value

class UserCreate(UserBase):
    password: str

    @field_validator('role')
    @classmethod
    def validate_public_role(cls, value: UserRole) -> UserRole:
        if value != UserRole.STUDENT:
            raise ValueError('Public registration is available to students only')
        return value

    @field_validator('password')
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not 8 <= len(value) <= 128:
            raise ValueError('Password must be between 8 and 128 characters')
        if not re.search(r'[A-Z]', value):
            raise ValueError('Password must include an uppercase letter')
        if not re.search(r'[a-z]', value):
            raise ValueError('Password must include a lowercase letter')
        if not re.search(r'\d', value):
            raise ValueError('Password must include a number')
        return value

class UserLogin(BaseModel):
    username: str
    password: str

    @field_validator('username')
    @classmethod
    def validate_login_username(cls, value: str) -> str:
        value = value.strip()
        if not 3 <= len(value) <= 30:
            raise ValueError('Enter a valid username')
        return value

    @field_validator('password')
    @classmethod
    def validate_login_password(cls, value: str) -> str:
        if not 1 <= len(value) <= 128:
            raise ValueError('Enter your password')
        return value

class User(UserBase):
    id: int
    created_at: datetime
    is_active: bool

class StudentProfile(BaseModel):
    student_id: str
    major: str
    academic_year: int
    gpa: float

class CounselorProfile(BaseModel):
    specialization: str
    license_number: str
    office_location: str
    availability_hours: str

class MentalHealthAssessment(BaseModel):
    assessment_type: AssessmentType
    score: int
    responses: Optional[str] = None

class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    sentiment: Sentiment
    emotion_detected: Optional[str] = None
    session_id: str

class CounselingSessionCreate(BaseModel):
    counselor_id: int
    session_date: datetime
    duration_minutes: int

    @field_validator('duration_minutes')
    @classmethod
    def validate_duration(cls, value: int) -> int:
        if value not in (30, 45, 60, 90):
            raise ValueError('Session duration must be 30, 45, 60, or 90 minutes')
        return value

class CounselingSession(CounselingSessionCreate):
    id: int
    student_id: int
    status: SessionStatus
    session_notes: Optional[str] = None
    risk_assessment: Optional[str] = None

class MentalHealthPrediction(BaseModel):
    depression_risk_score: float
    anxiety_risk_score: float
    stress_risk_score: float
    overall_risk_level: RiskLevel
    prediction_reason: str
    recommended_action: str

class BehavioralData(BaseModel):
    attendance_rate: float = Field(ge=0, le=100)
    academic_performance: float = Field(ge=0, le=100)
    social_engagement: float = Field(ge=0, le=100)
    chat_frequency: int = Field(ge=0, le=10000)
    negative_sentiment_ratio: float = Field(ge=0, le=1)
    sleep_pattern: Literal['poor', 'irregular', 'normal']
    assignment_submission_rate: float = Field(ge=0, le=100)

class DashboardData(BaseModel):
    total_students: int
    at_risk_students: int
    recent_assessments: List[dict]
    upcoming_sessions: List[dict]
