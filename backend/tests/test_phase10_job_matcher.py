from types import SimpleNamespace

from fastapi.testclient import TestClient

from main import app
from app.services.job_matcher import recommend_jobs
from app.services.semantic_matcher import semantic_similarity


client = TestClient(app)


def test_one_to_one_matching_prevents_single_skill_satisfying_multiple_requirements():
    # Only "aws" is on the resume; it must match "aws" once and NOT also match "aws glue" or "amazon s3"
    results = semantic_similarity(
        resume_skills=["aws"],
        required_skills=["aws", "aws glue", "amazon s3"],
    )
    matched = [r["required_skill"] for r in results if r["matched"]]
    assert matched == ["aws"]


def test_equivalent_skill_mapping():
    results = semantic_similarity(
        resume_skills=["k8s", "postgres", "sklearn"],
        required_skills=["kubernetes", "postgresql", "scikit-learn"],
    )
    assert all(r["matched"] for r in results)
    assert all(r["match_type"] == "equivalent" for r in results)


def test_weighted_explainable_recommendation_unit():
    jobs = [
        SimpleNamespace(
            id=1,
            title="Cloud Engineer",
            company="CloudTech",
            description="Manage cloud infrastructure using AWS Linux Docker and Kubernetes",
            experience_level="Fresher",
            location="Hyderabad",
            skills=[
                SimpleNamespace(name="AWS"),
                SimpleNamespace(name="Docker"),
                SimpleNamespace(name="Kubernetes"),
            ],
        ),
        SimpleNamespace(
            id=2,
            title="Remote Cloud Engineer",
            company="RemoteCloud",
            description="Manage cloud infrastructure using AWS Linux Docker and Kubernetes",
            experience_level="Fresher",
            location="Remote",
            skills=[
                SimpleNamespace(name="AWS"),
                SimpleNamespace(name="Docker"),
                SimpleNamespace(name="Kubernetes"),
            ],
        ),
    ]

    profile = {
        "technical_skills": ["AWS", "Docker", "Kubernetes"],
        "experience": ["Cloud Intern"],
    }
    recs = recommend_jobs(
        profile=profile,
        jobs=jobs,
        preferred_location="Remote",
        years_of_experience=0.5,
    )
    assert recs[0]["job_id"] == 2
    assert "score_breakdown" in recs[0]
    assert "explanation" in recs[0]
    assert len(recs[0]["score_reasons"]) >= 4


def test_jobs_recommend_accepts_legacy_and_advanced_payloads():
    legacy = client.post(
        "/jobs/recommend",
        json={"technical_skills": ["Python", "FastAPI", "PostgreSQL", "Git"]},
    )
    assert legacy.status_code == 200
    assert legacy.json()["total_jobs"] == 7

    advanced = client.post(
        "/jobs/recommend",
        json={
            "profile": {"technical_skills": ["Python", "FastAPI", "PostgreSQL", "Git"]},
            "preferred_location": "Hyderabad",
            "years_of_experience": 0.5,
            "weights": {
                "skill": 0.6,
                "semantic": 0.1,
                "description": 0.1,
                "experience": 0.1,
                "location": 0.1,
            },
            "top_n": 3,
        },
    )
    assert advanced.status_code == 200
    body = advanced.json()
    assert body["total_jobs"] == 3
    assert body["matching_config"]["one_to_one_assignment"] is True
    assert body["recommendations"][0]["title"] == "Python Developer"
