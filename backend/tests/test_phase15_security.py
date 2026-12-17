from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from app.core.config import get_settings
from app.core.rate_limit import rate_limiter
from app.schemas.resume_schema import ResumeProfile


client = TestClient(app)


def test_health_and_cors_headers():
    resp = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
    assert resp.json()["database"] == "connected"
    assert "access-control-allow-origin" in resp.headers


def test_rate_limiter_enforces_limit_and_resets():
    settings = get_settings()
    orig_enabled = settings.rate_limit_enabled
    orig_limit = settings.rate_limit_per_minute
    try:
        rate_limiter.reset()
        settings.rate_limit_enabled = True
        settings.rate_limit_per_minute = 3

        for _ in range(3):
            r = client.get("/jobs/")
            assert r.status_code == 200

        blocked = client.get("/jobs/")
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
    finally:
        rate_limiter.reset()
        settings.rate_limit_enabled = orig_enabled
        settings.rate_limit_per_minute = orig_limit


def test_background_async_resume_analysis():
    mock_profile = ResumeProfile(
        name="Async User",
        technical_skills=["Python", "Docker", "FastAPI"],
    )
    with patch("app.routes.resume.extract_skills", return_value=mock_profile):
        queued = client.post(
            "/resume/analyze-async",
            json={
                "resume_text": "Async User\nSkills: Python, Docker, FastAPI\nProjects: Async API",
                "save": False,
            },
        )
        assert queued.status_code == 202
        task_id = queued.json()["task_id"]

        status_resp = client.get(f"/resume/tasks/{task_id}")
        assert status_resp.status_code == 200
        data = status_resp.json()
        assert data["status"] in {"pending", "running", "completed"}
        if data["status"] == "completed":
            assert data["profile"]["technical_skills"] == ["Python", "Docker", "FastAPI"]
