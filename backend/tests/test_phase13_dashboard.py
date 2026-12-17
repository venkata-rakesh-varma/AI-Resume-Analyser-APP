import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from app.database.connection import SessionLocal
from app.models.models import User
from app.schemas.resume_schema import ResumeProfile


client = TestClient(app)


def test_dashboard_analytics_requires_auth():
    assert client.get("/dashboard/analytics").status_code == 401


def test_dashboard_analytics_returns_aggregated_metrics():
    email = f"dash_{uuid.uuid4().hex[:8]}@example.com"
    try:
        reg = client.post(
            "/auth/register",
            json={
                "email": email,
                "full_name": "Dashboard User",
                "password": "Password123!",
                "preferred_location": "Hyderabad",
            },
        )
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # Empty baseline
        empty_dash = client.get("/dashboard/analytics", headers=headers)
        assert empty_dash.status_code == 200
        assert empty_dash.json()["total_resumes_analyzed"] == 0

        # Add analyzed resume, saved job, learning progress
        mock_profile = ResumeProfile(
            name="Dashboard User",
            email=email,
            technical_skills=["Python", "FastAPI", "PostgreSQL", "Git"],
            programming_languages=["Python"],
            frameworks=["FastAPI"],
            databases=["PostgreSQL"],
            tools=["Git"],
        )
        with patch("app.routes.resume.extract_skills", return_value=mock_profile):
            client.post(
                "/resume/analyze",
                headers=headers,
                json={
                    "resume_text": "Dashboard User\nSkills: Python, FastAPI, PostgreSQL, Git\nProjects: FastAPI Backend.",
                    "filename": "dash_resume.pdf",
                },
            )

        client.post("/jobs/saved", headers=headers, json={"job_id": 1})
        client.post(
            "/learning/progress",
            headers=headers,
            json={"skill_name": "SQL", "status": "in_progress", "progress_percent": 60.0},
        )

        dash = client.get("/dashboard/analytics", headers=headers)
        assert dash.status_code == 200
        body = dash.json()
        assert body["total_resumes_analyzed"] == 1
        assert body["saved_jobs_count"] == 1
        assert body["average_learning_progress"] == 60.0
        assert len(body["best_matching_jobs"]) > 0
        assert len(body["recent_analysis_history"]) == 1
        assert body["learning_status_breakdown"]["in_progress"] == 1
    finally:
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            if user is not None:
                db.delete(user)
                db.commit()
        finally:
            db.close()
