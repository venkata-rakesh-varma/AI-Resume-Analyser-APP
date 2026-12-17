import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app
from app.database.connection import SessionLocal
from app.models.models import User
from app.schemas.resume_schema import ResumeProfile


client = TestClient(app)


def _unique_email() -> str:
    return f"test_{uuid.uuid4().hex[:10]}@example.com"


def _cleanup_user(email: str) -> None:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user is not None:
            db.delete(user)
            db.commit()
    finally:
        db.close()


def test_register_login_refresh_profile_and_logout():
    email = _unique_email()
    password = "StrongPassword123!"
    try:
        # Register
        reg = client.post(
            "/auth/register",
            json={
                "email": email,
                "full_name": "Test Candidate",
                "password": password,
                "preferred_location": "Hyderabad",
                "experience_level": "Fresher",
                "years_of_experience": 0.5,
            },
        )
        assert reg.status_code == 201
        reg_data = reg.json()
        assert reg_data["user"]["email"] == email
        assert "hashed_password" not in reg_data["user"]
        assert reg_data["access_token"]
        assert reg_data["refresh_token"]

        # Duplicate registration blocked
        dup = client.post(
            "/auth/register",
            json={"email": email, "full_name": "Dup", "password": password},
        )
        assert dup.status_code == 409

        # Login with wrong password fails
        bad_login = client.post(
            "/auth/login",
            json={"email": email, "password": "WrongPassword999"},
        )
        assert bad_login.status_code == 401

        # Login succeeds
        login = client.post(
            "/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200
        tokens = login.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        # Profile GET & PUT
        me = client.get("/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["full_name"] == "Test Candidate"

        upd = client.put(
            "/auth/me",
            headers=headers,
            json={"preferred_location": "Remote", "years_of_experience": 1.0},
        )
        assert upd.status_code == 200
        assert upd.json()["preferred_location"] == "Remote"

        # Refresh token rotation
        old_refresh = tokens["refresh_token"]
        refreshed = client.post("/auth/refresh", json={"refresh_token": old_refresh})
        assert refreshed.status_code == 200
        new_tokens = refreshed.json()
        assert new_tokens["refresh_token"] != old_refresh

        # Old refresh token cannot be reused
        reused = client.post("/auth/refresh", json={"refresh_token": old_refresh})
        assert reused.status_code == 401

        # Logout revokes remaining refresh token
        new_headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
        out = client.post(
            "/auth/logout",
            headers=new_headers,
            json={"refresh_token": new_tokens["refresh_token"]},
        )
        assert out.status_code == 200
        after_logout = client.post(
            "/auth/refresh",
            json={"refresh_token": new_tokens["refresh_token"]},
        )
        assert after_logout.status_code == 401
    finally:
        _cleanup_user(email)


def test_invalid_auth_tokens_return_401():
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401
    assert client.get("/resume/history").status_code == 401


def test_saved_jobs_learning_progress_and_resume_history():
    email = _unique_email()
    try:
        reg = client.post(
            "/auth/register",
            json={"email": email, "full_name": "History User", "password": "Password123!"},
        )
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # Save and unsave job
        save_resp = client.post("/jobs/saved", headers=headers, json={"job_id": 1, "notes": "Target role"})
        assert save_resp.status_code == 201
        assert save_resp.json()["job_id"] == 1

        saved_list = client.get("/jobs/saved", headers=headers)
        assert saved_list.status_code == 200
        assert len(saved_list.json()) == 1

        unsave_resp = client.delete("/jobs/saved/1", headers=headers)
        assert unsave_resp.status_code == 200

        # Learning progress upsert & delete
        prog = client.post(
            "/learning/progress",
            headers=headers,
            json={"skill_name": "Docker", "status": "in_progress", "progress_percent": 50.0},
        )
        assert prog.status_code == 201
        prog_id = prog.json()["id"]

        prog_list = client.get("/learning/progress", headers=headers)
        assert prog_list.status_code == 200
        assert len(prog_list.json()) == 1

        assert client.delete(f"/learning/progress/{prog_id}", headers=headers).status_code == 200

        # Resume analyze persistence & history
        mock_profile = ResumeProfile(
            name="History User",
            email=email,
            technical_skills=["Python", "FastAPI", "PostgreSQL"],
            programming_languages=["Python"],
            frameworks=["FastAPI"],
            databases=["PostgreSQL"],
        )
        with patch("app.routes.resume.extract_skills", return_value=mock_profile):
            analyzed = client.post(
                "/resume/analyze",
                headers=headers,
                json={
                    "resume_text": "History User\nSkills: Python, FastAPI, PostgreSQL\nProjects: Built REST API with FastAPI.",
                    "filename": "my_resume.pdf",
                },
            )
        assert analyzed.status_code == 200
        resume_id = analyzed.json()["resume_id"]
        assert resume_id is not None

        hist = client.get("/resume/history", headers=headers)
        assert hist.status_code == 200
        assert hist.json()["total"] == 1
        assert hist.json()["resumes"][0]["id"] == resume_id

        detail = client.get(f"/resume/{resume_id}", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["filename"] == "my_resume.pdf"

        assert client.delete(f"/resume/{resume_id}", headers=headers).status_code == 200
    finally:
        _cleanup_user(email)
