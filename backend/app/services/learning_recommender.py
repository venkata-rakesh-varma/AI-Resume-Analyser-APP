from collections import OrderedDict
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import Resource
from app.schemas.skill_gap_schema import (
    DeduplicatedResourceOut,
    LearningResourceOut,
    LearningSkillGroup,
)


SKILL_LOOKUP_ALIASES: dict[str, str] = {
    "k8s": "kubernetes",
    "postgres": "postgresql",
    "psql": "postgresql",
    "js": "javascript",
    "ml": "machine learning",
    "spark": "apache spark",
    "pyspark": "apache spark",
    "airflow": "apache airflow",
    "s3": "amazon s3",
    "redshift": "amazon redshift",
    "glue": "aws glue",
    "sklearn": "scikit-learn",
    "node": "node.js",
    "nodejs": "node.js",
    "express.js": "express",
    "reactjs": "react",
}


def normalize_skill_for_lookup(skill_name: str) -> str:
    """Normalize a skill name and resolve known shorthand aliases."""
    cleaned = " ".join(skill_name.strip().lower().split())
    return SKILL_LOOKUP_ALIASES.get(cleaned, cleaned)


def _to_resource_out(resource: Resource) -> LearningResourceOut:
    return LearningResourceOut(
        id=resource.id,
        title=resource.title,
        skill_name=resource.skill_name,
        url=resource.url,
        description=resource.description,
    )


def list_resources(
    db: Session,
    skill: Optional[str] = None,
) -> list[LearningResourceOut]:
    """Retrieve curated learning resources from PostgreSQL, optionally filtered by skill."""
    query = db.query(Resource)
    if skill and skill.strip():
        normalized = normalize_skill_for_lookup(skill)
        query = query.filter(func.lower(Resource.skill_name) == normalized)

    rows = query.order_by(Resource.skill_name.asc(), Resource.id.asc()).all()
    seen_keys: set[tuple[str, str]] = set()
    unique_rows: list[LearningResourceOut] = []
    for row in rows:
        dedup_key = (
            row.title.strip().lower(),
            (row.url or "").strip().lower(),
        )
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        unique_rows.append(_to_resource_out(row))
    return unique_rows


def recommend_resources_for_skills(
    db: Session,
    skills: list[str],
    priorities: Optional[dict[str, tuple[float, str]]] = None,
) -> dict:
    """Fetch and deduplicate learning resources for a list of skills."""
    priorities = priorities or {}

    cleaned_skills: list[str] = []
    seen_skill_keys: set[str] = set()
    for raw in skills:
        trimmed = raw.strip()
        if not trimmed:
            continue
        key = trimmed.lower()
        if key not in seen_skill_keys:
            seen_skill_keys.add(key)
            cleaned_skills.append(trimmed)

    if not cleaned_skills:
        return {
            "requested_skills": [],
            "skill_recommendations": [],
            "recommended_resources": [],
            "skills_without_resources": [],
            "total_unique_resources": 0,
        }

    lookup_names = {normalize_skill_for_lookup(s) for s in cleaned_skills}
    db_resources = (
        db.query(Resource)
        .filter(func.lower(Resource.skill_name).in_(lookup_names))
        .order_by(Resource.id.asc())
        .all()
    )

    by_skill: dict[str, list[Resource]] = {}
    for res in db_resources:
        by_skill.setdefault(res.skill_name.strip().lower(), []).append(res)

    skill_groups: list[LearningSkillGroup] = []
    skills_without_resources: list[str] = []
    dedup_map: OrderedDict[tuple[str, str], DeduplicatedResourceOut] = OrderedDict()

    for skill in cleaned_skills:
        skill_lower = skill.lower()
        lookup_key = normalize_skill_for_lookup(skill)
        matched_rows = by_skill.get(lookup_key, [])

        prio_score, prio_level = priorities.get(
            skill_lower,
            priorities.get(lookup_key, (0.0, "medium")),
        )

        # Deduplicate resources even within the same skill group
        per_skill_out: list[LearningResourceOut] = []
        per_skill_seen: set[tuple[str, str]] = set()
        for res in matched_rows:
            dedup_key = (
                res.title.strip().lower(),
                (res.url or "").strip().lower(),
            )
            if dedup_key not in per_skill_seen:
                per_skill_seen.add(dedup_key)
                per_skill_out.append(_to_resource_out(res))

            if dedup_key not in dedup_map:
                dedup_map[dedup_key] = DeduplicatedResourceOut(
                    id=res.id,
                    title=res.title,
                    skill_name=res.skill_name,
                    url=res.url,
                    description=res.description,
                    covers_skills=[skill],
                    priority_score=prio_score,
                )
            else:
                existing = dedup_map[dedup_key]
                if skill not in existing.covers_skills:
                    existing.covers_skills.append(skill)
                if prio_score > existing.priority_score:
                    existing.priority_score = prio_score

        has_resources = len(per_skill_out) > 0
        if not has_resources:
            skills_without_resources.append(skill)

        skill_groups.append(
            LearningSkillGroup(
                skill=skill,
                priority_score=prio_score,
                priority_level=prio_level,
                has_resources=has_resources,
                resources=per_skill_out,
                note=(
                    None
                    if has_resources
                    else f"No learning resources currently available in database for '{skill}'."
                ),
            )
        )

    recommended_resources = sorted(
        dedup_map.values(),
        key=lambda item: (-item.priority_score, item.id),
    )

    return {
        "requested_skills": cleaned_skills,
        "skill_recommendations": skill_groups,
        "recommended_resources": recommended_resources,
        "skills_without_resources": skills_without_resources,
        "total_unique_resources": len(recommended_resources),
    }
