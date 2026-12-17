import json
from unittest.mock import MagicMock, patch

import requests
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)

SAMPLE_RESUME = """
Jane Doe
jane.doe@example.com | +1-555-0199

Skills
Python, FastAPI, Git

Projects
- Built a chat app with Python.

Experience
- Intern at TechCorp.

Education
B.Tech in Computer Science
"""


def test_ats_score_endpoint_against_seeded_job():
    resp = client.post(
        "/resume/ats-score",
        json={
            "resume_text": SAMPLE_RESUME,
            "profile": {
                "name": "Jane Doe",
                "email": "jane.doe@example.com",
                "phone": "+1-555-0199",
                "technical_skills": ["Python", "FastAPI", "Git"],
                "projects": ["Built a chat app with Python."],
                "experience": ["Intern at TechCorp."],
                "education": ["B.Tech in Computer Science"],
            },
            "job_id": 1,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert 0 <= body["ats_score"] <= 100
    assert "sql" in [k.lower() for k in body["recommended_keywords"]]
    assert len(body["weak_descriptions"]) >= 1
    assert "summary" in body["missing_sections"]


def test_ats_score_job_not_found():
    resp = client.post(
        "/resume/ats-score",
        json={"resume_text": SAMPLE_RESUME, "job_id": 999999},
    )
    assert resp.status_code == 404


def test_resume_improve_truthful_rewrite_mocked_ollama():
    mock_ai_json = {
        "professional_summary": "Computer Science graduate skilled in Python, FastAPI, and Git with hands-on internship experience.",
        "improved_projects": [
            {
                "original": "Built a chat app with Python.",
                "improved": "Developed a Python chat application using modular backend components.",
                "rationale": "Uses stronger action verb and clarifies backend focus without inventing metrics.",
            }
        ],
        "improved_experience": [
            {
                "original": "Intern at TechCorp.",
                "improved": "Contributed to software development tasks as an Intern at TechCorp using Python and Git.",
                "rationale": "Adds active framing grounded in stated skills.",
            }
        ],
        "improvement_suggestions": [
            "Add database projects using SQL or PostgreSQL if you have worked with them."
        ],
    }

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"message": {"content": json.dumps(mock_ai_json)}}

    with patch("app.services.resume_improver.requests.post", return_value=mock_resp):
        resp = client.post(
            "/resume/improve",
            json={"resume_text": SAMPLE_RESUME, "job_id": 1},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["professional_summary"] == mock_ai_json["professional_summary"]
    assert len(data["improved_projects"]) == 1
    assert len(data["improved_experience"]) == 1
    assert "No skills, certifications, or employment history were fabricated" in data["grounding_notice"]


def test_resume_improve_ollama_unavailable_returns_503():
    with patch(
        "app.services.resume_improver.requests.post",
        side_effect=requests.ConnectionError("Ollama down"),
    ):
        resp = client.post(
            "/resume/improve",
            json={"resume_text": SAMPLE_RESUME},
        )
    assert resp.status_code == 503
