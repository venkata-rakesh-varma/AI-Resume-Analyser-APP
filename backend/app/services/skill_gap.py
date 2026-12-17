from typing import Optional

from sqlalchemy.orm import Session

from app.models.models import Job
from app.schemas.skill_gap_schema import (
    JobSkillGapItem,
    PrioritizedSkillGap,
    SkillGapResponse,
    SkillGapSummary,
)
from app.services.job_matcher import recommend_jobs
from app.services.learning_recommender import recommend_resources_for_skills


def _classify_priority(frequency: int, priority_score: float) -> str:
    if frequency >= 3 or priority_score >= 60.0:
        return "high"
    if frequency == 2 or priority_score >= 35.0:
        return "medium"
    return "low"


def analyze_skill_gaps(
    db: Session,
    profile: dict,
    jobs: list[Job],
    top_n: Optional[int] = 5,
) -> SkillGapResponse:
    """Identify per-job and cross-job skill gaps, prioritize them, and attach learning resources."""
    recommendations = recommend_jobs(profile, jobs)
    if top_n is not None and top_n > 0:
        recommendations = recommendations[:top_n]

    per_job_gaps: list[JobSkillGapItem] = []
    skill_stats: dict[str, dict] = {}

    for rec in recommendations:
        missing_skills = rec.get("missing_skills", [])
        per_job_gaps.append(
            JobSkillGapItem(
                job_id=rec["job_id"],
                title=rec["title"],
                company=rec.get("company"),
                location=rec.get("location"),
                experience_level=rec.get("experience_level"),
                match_percentage=rec["match_percentage"],
                matched_skills=rec.get("matched_skills", []),
                missing_skills=missing_skills,
            )
        )

        for skill in missing_skills:
            key = skill.strip().lower()
            if not key:
                continue
            entry = skill_stats.setdefault(
                key,
                {
                    "skill": key,
                    "frequency": 0,
                    "job_ids": [],
                    "job_titles": [],
                    "match_scores": [],
                },
            )
            if rec["job_id"] not in entry["job_ids"]:
                entry["frequency"] += 1
                entry["job_ids"].append(rec["job_id"])
                entry["job_titles"].append(rec["title"])
                entry["match_scores"].append(float(rec["match_percentage"]))

    total_jobs = len(per_job_gaps)
    computed_skills: list[dict] = []
    priorities_map: dict[str, tuple[float, str]] = {}

    for key, entry in skill_stats.items():
        freq = entry["frequency"]
        avg_match = (
            sum(entry["match_scores"]) / len(entry["match_scores"])
            if entry["match_scores"]
            else 0.0
        )
        # Priority combines cross-job demand (up to 75 pts) and proximity to matching those jobs (up to 25 pts)
        frequency_component = (freq / total_jobs) * 75.0 if total_jobs > 0 else 0.0
        relevance_component = (avg_match / 100.0) * 25.0
        priority_score = round(min(100.0, frequency_component + relevance_component), 2)
        priority_level = _classify_priority(freq, priority_score)

        entry["priority_score"] = priority_score
        entry["priority_level"] = priority_level
        computed_skills.append(entry)
        priorities_map[key] = (priority_score, priority_level)

    computed_skills.sort(
        key=lambda item: (-item["frequency"], -item["priority_score"], item["skill"])
    )

    ordered_missing_skills = [item["skill"] for item in computed_skills]
    learning_result = recommend_resources_for_skills(
        db=db,
        skills=ordered_missing_skills,
        priorities=priorities_map,
    )

    group_by_skill = {
        group.skill.lower(): group
        for group in learning_result["skill_recommendations"]
    }

    prioritized_missing_skills: list[PrioritizedSkillGap] = []
    high_count = 0
    medium_count = 0
    low_count = 0

    for item in computed_skills:
        group = group_by_skill.get(item["skill"].lower())
        resources = group.resources if group else []
        has_resources = group.has_resources if group else False
        note = group.note if group else None

        if item["priority_level"] == "high":
            high_count += 1
        elif item["priority_level"] == "medium":
            medium_count += 1
        else:
            low_count += 1

        prioritized_missing_skills.append(
            PrioritizedSkillGap(
                skill=item["skill"],
                frequency=item["frequency"],
                job_ids=item["job_ids"],
                job_titles=item["job_titles"],
                priority_score=item["priority_score"],
                priority_level=item["priority_level"],
                has_resources=has_resources,
                resources=resources,
                note=note,
            )
        )

    summary = SkillGapSummary(
        total_jobs_analyzed=total_jobs,
        total_unique_missing_skills=len(prioritized_missing_skills),
        high_priority_count=high_count,
        medium_priority_count=medium_count,
        low_priority_count=low_count,
        resources_found_count=learning_result["total_unique_resources"],
        skills_without_resources_count=len(learning_result["skills_without_resources"]),
    )

    return SkillGapResponse(
        per_job_gaps=per_job_gaps,
        prioritized_missing_skills=prioritized_missing_skills,
        recommended_resources=learning_result["recommended_resources"],
        skills_without_resources=learning_result["skills_without_resources"],
        summary=summary,
    )
