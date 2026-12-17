import io
import uuid
from unittest.mock import patch

import pymupdf
import requests
from fastapi.testclient import TestClient

from main import app
from app.database.connection import SessionLocal
from app.models.models import User


client = TestClient(app)


def test_invalid_file_extensions_and_corrupt_headers():
    bad_ext = client.post(
        "/resume/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    fake_pdf = client.post(
        "/resume/upload",
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    fake_docx = client.post(
        "/resume/upload",
        files={"file": ("fake.docx", b"not actually a docx", "application/octet-stream")},
    )
    assert fake_docx.status_code == 400


def test_empty_file_and_empty_scanned_pdf():
    empty_file = client.post(
        "/resume/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_file.status_code == 400

    pdf = pymupdf.open()
    pdf.new_page()
    blank_pdf = pdf.tobytes()
    pdf.close()

    blank_resp = client.post(
        "/resume/upload",
        files={"file": ("blank.pdf", blank_pdf, "application/pdf")},
    )
    assert blank_resp.status_code == 422


def test_oversized_file_rejected_413():
    oversized = b"%PDF-" + (b"0" * (10 * 1024 * 1024 + 50))
    resp = client.post(
        "/resume/upload",
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert resp.status_code == 413


def test_duplicate_upload_detection_for_authenticated_user():
    email = f"dup_{uuid.uuid4().hex[:8]}@example.com"
    try:
        reg = client.post(
            "/auth/register",
            json={"email": email, "full_name": "Dup Checker", "password": "Password123!"},
        )
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        pdf = pymupdf.open()
        page = pdf.new_page()
        page.insert_text((72, 72), "Dup Checker\nSkills: Python, FastAPI, PostgreSQL, Git\nEducation: B.Tech")
        pdf_bytes = pdf.tobytes()
        pdf.close()

        first = client.post(
            "/resume/upload",
            headers=headers,
            files={"file": ("cv.pdf", pdf_bytes, "application/pdf")},
        )
        assert first.status_code == 200
        assert first.json()["is_duplicate"] is False
        file_hash = first.json()["file_hash"]

        with patch("app.routes.resume.extract_skills") as mock_extract:
            from app.schemas.resume_schema import ResumeProfile

            mock_extract.return_value = ResumeProfile(technical_skills=["Python"])
            client.post(
                "/resume/analyze",
                headers=headers,
                json={
                    "resume_text": first.json()["extracted_text"] + " additional resume details here for length",
                    "filename": "cv.pdf",
                    "file_hash": file_hash,
                },
            )

        second = client.post(
            "/resume/upload",
            headers=headers,
            files={"file": ("cv.pdf", pdf_bytes, "application/pdf")},
        )
        assert second.status_code == 200
        assert second.json()["is_duplicate"] is True
        assert second.json()["existing_resume_id"] is not None
    finally:
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == email).first()
            if user is not None:
                db.delete(user)
                db.commit()
        finally:
            db.close()


def test_missing_database_records_and_no_matching_jobs():
    assert client.get("/jobs/999999").status_code == 404
    assert client.post(
        "/jobs/skill-gap",
        json={"profile": {"technical_skills": ["Python"]}, "job_ids": [999999]},
    ).status_code == 404

    # Empty jobs list simulation
    from app.services.job_matcher import recommend_jobs

    assert recommend_jobs({"technical_skills": ["Python"]}, []) == []


def test_empty_resume_analyze_rejected_422():
    resp = client.post("/resume/analyze", json={"resume_text": "short"})
    assert resp.status_code == 422


def test_ollama_unavailable_handled_gracefully():
    with patch(
        "app.services.skill_extractor.requests.post",
        side_effect=requests.ConnectionError("Ollama down"),
    ):
        resp = client.post(
            "/resume/analyze",
            json={"resume_text": "A" * 80},
        )
        assert resp.status_code == 500
