from types import SimpleNamespace
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app
from app.models.models import Resource
from app.services.learning_recommender import recommend_resources_for_skills
from app.services.skill_gap import analyze_skill_gaps


client = TestClient(app)


def _sample_profile() -> dict:
    return {
        "name": "Jane Doe",
        "email": "jane@example.com",
        "technical_skills": ["Python", "FastAPI", "PostgreSQL", "Git"],
        "programming_languages": ["Python"],
        "frameworks": ["FastAPI"],
        "databases": ["PostgreSQL"],
        "cloud_technologies": [],
        "tools": ["Git"],
    }


def test_list_learning_resources_endpoint():
    resp = client.get("/learning/resources")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 24
    titles = [(r["title"].lower(), (r["url"] or "").lower()) for r in data]
    assert len(titles) == len(set(titles))

    filtered = client.get("/learning/resources", params={"skill": "k8s"})
    assert filtered.status_code == 200
    filtered_data = filtered.json()
    assert len(filtered_data) >= 1
    assert all(r["skill_name"].lower() == "kubernetes" for r in filtered_data)


def test_jobs_skill_gap_endpoint_end_to_end():
    resp = client.post(
        "/jobs/skill-gap",
        json={"profile": _sample_profile(), "top_n": 5},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["summary"]["total_jobs_analyzed"] == 5
    assert len(body["per_job_gaps"]) == 5
    assert len(body["prioritized_missing_skills"]) > 0

    # SQL appears across multiple seeded jobs (Python Developer, Data Engineer, ML Engineer, Java Developer, AWS Data Engineer)
    prioritized = body["prioritized_missing_skills"]
    frequencies = [item["frequency"] for item in prioritized]
    assert frequencies == sorted(frequencies, reverse=True)

    # Deduplicated recommended_resources must have unique IDs and (title, url) pairs
    rec_resources = body["recommended_resources"]
    assert len(rec_resources) > 0
    seen_ids = [r["id"] for r in rec_resources]
    assert len(seen_ids) == len(set(seen_ids))


def test_learning_recommend_handles_missing_and_duplicate_resources():
    resp = client.post(
        "/learning/recommend",
        json={"skills": ["Python", "python", "Terraform", "Docker"]},
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["requested_skills"] == ["Python", "Terraform", "Docker"]
    assert "Terraform" in data["skills_without_resources"]

    by_skill = {item["skill"]: item for item in data["skill_recommendations"]}
    assert by_skill["Python"]["has_resources"] is True
    assert by_skill["Docker"]["has_resources"] is True
    assert by_skill["Terraform"]["has_resources"] is False
    assert by_skill["Terraform"]["resources"] == []
    assert by_skill["Terraform"]["note"] is not None

    rec_ids = [r["id"] for r in data["recommended_resources"]]
    assert len(rec_ids) == len(set(rec_ids))


def test_learning_recommend_validation_error_on_empty_payload():
    resp = client.post("/learning/recommend", json={"skills": []})
    assert resp.status_code == 400


def test_jobs_skill_gap_invalid_job_ids():
    resp = client.post(
        "/jobs/skill-gap",
        json={"profile": _sample_profile(), "job_ids": [999999]},
    )
    assert resp.status_code == 404


def test_deduplication_across_duplicate_db_rows_and_missing_skill_unit():
    dup_1 = Resource(
        id=1,
        title="SQL Mastery",
        skill_name="SQL",
        url="https://example.com/sql",
        description="Learn SQL",
    )
    dup_2 = Resource(
        id=2,
        title="SQL Mastery",
        skill_name="SQL",
        url="https://example.com/sql",
        description="Duplicate SQL row",
    )
    docker_res = Resource(
        id=3,
        title="Docker Guide",
        skill_name="Docker",
        url="https://example.com/docker",
        description="Learn Docker",
    )

    mock_db = MagicMock()
    (
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value
    ) = [dup_1, dup_2, docker_res]

    result = recommend_resources_for_skills(
        db=mock_db,
        skills=["SQL", "Docker", "NonExistentSkill"],
        priorities={"sql": (85.0, "high"), "docker": (40.0, "medium")},
    )

    assert result["total_unique_resources"] == 2
    assert result["skills_without_resources"] == ["NonExistentSkill"]
    sql_group = next(
        g for g in result["skill_recommendations"] if g.skill == "SQL"
    )
    assert len(sql_group.resources) == 1


def test_analyze_skill_gaps_cross_job_priority_unit():
    jobs = [
        SimpleNamespace(
            id=1,
            title="Backend Dev",
            company="A",
            location="Remote",
            experience_level="Fresher",
            skills=[SimpleNamespace(name="Python"), SimpleNamespace(name="SQL"), SimpleNamespace(name="Docker")],
        ),
        SimpleNamespace(
            id=2,
            title="Data Eng",
            company="B",
            location="Remote",
            experience_level="Fresher",
            skills=[SimpleNamespace(name="Python"), SimpleNamespace(name="SQL"), SimpleNamespace(name="Apache Spark")],
        ),
    ]

    mock_db = MagicMock()
    (
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value
    ) = [
        Resource(
            id=10,
            title="SQL Tutorial",
            skill_name="SQL",
            url="https://sqlbolt.com/",
            description="SQL lessons",
        )
    ]

    gap = analyze_skill_gaps(
        db=mock_db,
        profile={"technical_skills": ["Python"]},
        jobs=jobs,
        top_n=5,
    )

    assert gap.summary.total_jobs_analyzed == 2
    top_skill = gap.prioritized_missing_skills[0]
    assert top_skill.skill == "sql"
    assert top_skill.frequency == 2
    assert top_skill.priority_level in {"medium", "high"}
    assert "docker" in gap.skills_without_resources
    assert "apache spark" in gap.skills_without_resources
