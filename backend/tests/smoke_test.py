"""End-to-end smoke test using a temporary SQLite database."""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(base_url: str, method: str, path: str, payload=None, token: str | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base_url + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body) if body else None
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        return error.code, json.loads(body) if body else None


def expect(condition: bool, label: str):
    if not condition:
        raise AssertionError(label)
    print(f"PASS  {label}")


def seed_privileged_users(database_path: Path):
    sys.path.insert(0, str(BACKEND_DIR))
    from app.utils.auth import hash_password

    connection = sqlite3.connect(database_path)
    try:
        for username, role, first_name, last_name in (
            ("smoke_counselor", "counselor", "Casey", "Counselor"),
            ("smoke_admin", "admin", "Avery", "Admin"),
        ):
            cursor = connection.execute(
                """
                INSERT INTO users
                (username, email, password_hash, role, first_name, last_name)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    username,
                    f"{username}@example.edu",
                    hash_password("StrongPass1"),
                    role,
                    first_name,
                    last_name,
                ),
            )
            if role == "counselor":
                connection.execute(
                    """
                    INSERT INTO counselor_profiles
                    (user_id, specialization, office_location, availability_hours)
                    VALUES (?, 'Student wellness', 'Guidance Office', 'Weekdays')
                    """,
                    (cursor.lastrowid,),
                )
        connection.commit()
    finally:
        connection.close()


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="barrameda-smoke-") as temp_directory:
        database_path = Path(temp_directory) / "smoke.db"
        port = free_port()
        base_url = f"http://127.0.0.1:{port}"
        environment = os.environ.copy()
        environment["MENTAL_HEALTH_DB_PATH"] = str(database_path)
        environment["MENTAL_HEALTH_SECRET_KEY"] = "smoke-test-secret-key"

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=BACKEND_DIR,
            env=environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )

        try:
            for _ in range(60):
                try:
                    status, _ = request(base_url, "GET", "/api/health")
                    if status == 200:
                        break
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Server did not become ready")

            expect(request(base_url, "GET", "/api/health")[0] == 200, "health endpoint")
            with urllib.request.urlopen(base_url + "/", timeout=10) as response:
                homepage = response.read().decode("utf-8")
            expect("Student wellness Platform" in homepage, "redesigned frontend served")

            seed_privileged_users(database_path)

            weak_user = {
                "username": "ab",
                "email": "invalid",
                "first_name": "A",
                "last_name": "B",
                "password": "weak",
                "role": "student",
            }
            expect(request(base_url, "POST", "/api/auth/register", weak_user)[0] == 422, "forced registration validation")

            privileged_user = {
                "username": "public_admin",
                "email": "public_admin@example.edu",
                "first_name": "Public",
                "last_name": "Admin",
                "password": "StrongPass1",
                "role": "admin",
            }
            expect(request(base_url, "POST", "/api/auth/register", privileged_user)[0] == 422, "public privileged-role registration blocked")

            student = {
                "username": "smoke_student",
                "email": "smoke_student@example.edu",
                "first_name": "Sam",
                "last_name": "Student",
                "password": "StrongPass1",
                "role": "student",
            }
            expect(request(base_url, "POST", "/api/auth/register", student)[0] == 200, "student registration")
            expect(request(base_url, "POST", "/api/auth/register", student)[0] == 400, "duplicate registration blocked")
            expect(request(base_url, "POST", "/api/auth/login", {"username": "smoke_student", "password": "wrong"})[0] == 401, "invalid login rejected")

            status, login = request(base_url, "POST", "/api/auth/login", {"username": "smoke_student", "password": "StrongPass1"})
            expect(status == 200 and login.get("access_token"), "student login")
            student_token = login["access_token"]
            expect(request(base_url, "GET", "/api/users/profile", token=student_token)[0] == 200, "protected profile")

            phq_status, phq_result = request(base_url, "POST", "/api/assessments/phq-9", [0] * 8 + [1], student_token)
            expect(phq_status == 200 and phq_result.get("requires_follow_up"), f"PHQ-9 item 9 safety flag ({phq_status}: {phq_result})")
            expect(request(base_url, "POST", "/api/assessments/phq-9", [4] * 9, student_token)[0] == 400, "assessment range validation")
            expect(request(base_url, "POST", "/api/assessments/gad-7", [1] * 7, student_token)[0] == 200, "GAD-7 submission")
            status, dass = request(base_url, "POST", "/api/assessments/dass-21", [1] * 21, student_token)
            expect(status == 200 and len(dass["scores"]) == 6, "DASS-21 submission and subscales")

            status, benign_chat = request(base_url, "POST", "/api/chatbot/message", {"message": "My shoulder hurts after exercise"}, student_token)
            expect(status == 200 and "really concerned" not in benign_chat["response"].lower(), "benign physical-pain chat")
            status, crisis_chat = request(base_url, "POST", "/api/chatbot/message", {"message": "I want to hurt myself"}, student_token)
            expect(status == 200 and "really concerned" in crisis_chat["response"].lower(), "crisis-language chat response")

            behavioral_data = {
                "attendance_rate": 20,
                "academic_performance": 40,
                "social_engagement": 10,
                "chat_frequency": 20,
                "negative_sentiment_ratio": 0.9,
                "sleep_pattern": "poor",
                "assignment_submission_rate": 30,
            }
            status, prediction = request(base_url, "POST", "/api/predictions/generate", behavioral_data, student_token)
            expect(status == 200 and prediction["overall_risk_level"] in ("high", "severe"), "validated behavioral risk generation")
            expect(request(base_url, "GET", "/api/predictions/current", token=student_token)[1]["overall_risk_level"] in ("high", "severe"), "current prediction")

            status, counselors = request(base_url, "GET", "/api/counselors", token=student_token)
            expect(status == 200 and len(counselors) == 1, "available counselor list")
            future_date = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
            session_request = {"counselor_id": counselors[0]["id"], "session_date": future_date, "duration_minutes": 45}
            expect(request(base_url, "POST", "/api/sessions", session_request, student_token)[0] == 200, "counseling session request")

            status, counselor_login = request(base_url, "POST", "/api/auth/login", {"username": "smoke_counselor", "password": "StrongPass1"})
            counselor_token = counselor_login["access_token"]
            expect(status == 200, "counselor login")
            expect(len(request(base_url, "GET", "/api/sessions", token=counselor_token)[1]) == 1, "counselor session list")
            expect(len(request(base_url, "GET", "/api/counselor/high-risk-students", token=counselor_token)[1]) == 1, "high-risk student list")
            expect(len(request(base_url, "GET", "/api/notifications", token=counselor_token)[1]) >= 2, "human-review notifications")

            status, admin_login = request(base_url, "POST", "/api/auth/login", {"username": "smoke_admin", "password": "StrongPass1"})
            admin_token = admin_login["access_token"]
            expect(status == 200, "admin login")
            expect(request(base_url, "POST", "/api/assessments/gad-7", [1] * 7, admin_token)[0] == 403, "admin assessment access blocked")
            status, dashboard = request(base_url, "GET", "/api/admin/dashboard", token=admin_token)
            expect(status == 200 and dashboard["total_students"] == 1, "admin dashboard")
            expect(request(base_url, "GET", "/api/admin/reports?report_type=mental_health_overview", token=admin_token)[0] == 200, "admin report")

            status, users = request(base_url, "GET", "/api/admin/users", token=admin_token)
            expect(status == 200 and len(users) == 3, "admin user account list")
            admin_user = next(user for user in users if user["username"] == "smoke_admin")
            student_user = next(user for user in users if user["username"] == "smoke_student")
            expect(admin_user["is_current"] is True, "current admin identified")
            expect(
                request(base_url, "PUT", f"/api/admin/users/{admin_user['id']}/status", {"is_active": False}, admin_token)[0] == 400,
                "admin self-deactivation blocked",
            )
            expect(
                request(base_url, "PUT", f"/api/admin/users/{student_user['id']}/status", {"is_active": False}, admin_token)[0] == 200,
                "admin deactivates student account",
            )
            expect(request(base_url, "GET", "/api/users/profile", token=student_token)[0] == 401, "deactivation invalidates active session")
            expect(
                request(base_url, "POST", "/api/auth/login", {"username": "smoke_student", "password": "StrongPass1"})[0] == 403,
                "deactivated account login blocked",
            )
            expect(
                request(base_url, "PUT", f"/api/admin/users/{student_user['id']}/status", {"is_active": True}, admin_token)[0] == 200,
                "admin reactivates student account",
            )
            expect(
                request(base_url, "POST", "/api/auth/login", {"username": "smoke_student", "password": "StrongPass1"})[0] == 200,
                "reactivated account can login",
            )

            print("\nSMOKE TEST PASSED")
            return 0
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()


if __name__ == "__main__":
    raise SystemExit(main())
