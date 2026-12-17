import re
from typing import Optional

from app.core.config import get_settings
from app.services.semantic_matcher import semantic_similarity, text_similarity


def get_resume_skills(profile: dict) -> set[str]:
    categories = [
        "technical_skills",
        "programming_languages",
        "frameworks",
        "databases",
        "cloud_technologies",
        "tools",
    ]

    skills = set()
    for category in categories:
        for skill in profile.get(category, []):
            cleaned = str(skill).strip().lower()
            if cleaned:
                skills.add(cleaned)
    return skills


def _normalize_weights(weights: Optional[dict[str, float]] = None) -> dict[str, float]:
    settings = get_settings()
    raw = {
        "skill": settings.match_weight_skill,
        "semantic": settings.match_weight_semantic,
        "description": settings.match_weight_description,
        "experience": settings.match_weight_experience,
        "location": settings.match_weight_location,
    }
    if weights:
        for key in raw:
            if key in weights and weights[key] is not None:
                raw[key] = max(0.0, float(weights[key]))

    total = sum(raw.values())
    if total <= 0:
        return {"skill": 0.50, "semantic": 0.20, "description": 0.15, "experience": 0.10, "location": 0.05}
    return {k: round(v / total, 4) for k, v in raw.items()}


def _parse_experience_range(level_text: Optional[str]) -> tuple[float, float]:
    if not level_text:
        return (0.0, 2.0)
    low = level_text.strip().lower()
    if "fresher" in low or "entry" in low or "intern" in low or "junior" in low:
        return (0.0, 1.0)
    if "senior" in low or "lead" in low:
        return (4.0, 10.0)
    if "mid" in low:
        return (2.0, 5.0)
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", low)]
    if len(nums) >= 2:
        return (nums[0], nums[1])
    if len(nums) == 1:
        return (nums[0], nums[0] + 2.0)
    return (0.0, 2.0)


def _infer_candidate_years(profile: dict, explicit_years: Optional[float] = None) -> float:
    if explicit_years is not None:
        return float(explicit_years)
    exp_list = profile.get("experience") or []
    if not exp_list:
        return 0.0
    combined = " ".join(str(e).lower() for e in exp_list)
    year_matches = [float(y) for y in re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", combined)]
    if year_matches:
        return max(year_matches)
    if "intern" in combined and len(exp_list) == 1:
        return 0.5
    return float(min(len(exp_list), 5))


def _compute_experience_score(
    profile: dict,
    job_level: Optional[str],
    preferred_level: Optional[str] = None,
    explicit_years: Optional[float] = None,
) -> tuple[float, str]:
    if preferred_level and job_level and preferred_level.strip().lower() == job_level.strip().lower():
        return 100.0, f"Matches your preferred experience level ({job_level})."

    cand_years = _infer_candidate_years(profile, explicit_years)
    min_y, max_y = _parse_experience_range(job_level)

    if min_y <= cand_years <= max_y:
        return 100.0, f"Estimated {cand_years:g} yrs aligns with '{job_level or 'Any'}'."
    if cand_years > max_y:
        diff = cand_years - max_y
        score = max(55.0, 100.0 - diff * 15.0)
        return round(score, 2), f"Candidate ({cand_years:g} yrs) exceeds '{job_level}' requirement."
    diff = min_y - cand_years
    score = max(20.0, 100.0 - diff * 35.0)
    return round(score, 2), f"Requires '{job_level}', candidate has ~{cand_years:g} yrs."


def _compute_location_score(
    job_location: Optional[str],
    preferred_location: Optional[str] = None,
) -> tuple[float, str]:
    job_loc = (job_location or "").strip()
    pref_loc = (preferred_location or "").strip()

    if not pref_loc:
        if job_loc.lower() == "remote":
            return 90.0, "Remote role (no location preference set)."
        return 75.0, f"Location '{job_loc or 'Unspecified'}' (no preference set)."

    if job_loc.lower() == "remote":
        return 100.0, "Remote role satisfies location flexibility."
    if pref_loc.lower() == job_loc.lower() or pref_loc.lower() in job_loc.lower():
        return 100.0, f"Exact location match ({job_loc})."
    return 25.0, f"Location '{job_loc}' differs from preferred '{pref_loc}'."


def _build_resume_narrative(profile: dict, resume_text: Optional[str] = None) -> str:
    if resume_text and resume_text.strip():
        return resume_text.strip()[:2500]
    parts: list[str] = []
    for field in [
        "technical_skills",
        "programming_languages",
        "frameworks",
        "databases",
        "cloud_technologies",
        "tools",
        "projects",
        "experience",
        "education",
    ]:
        vals = profile.get(field) or []
        if vals:
            parts.append(f"{field}: {', '.join(str(v) for v in vals)}")
    return " | ".join(parts)


def calculate_match(
    resume_skills: set[str],
    job,
    profile: Optional[dict] = None,
    resume_text: Optional[str] = None,
    preferred_location: Optional[str] = None,
    preferred_experience_level: Optional[str] = None,
    years_of_experience: Optional[float] = None,
    weights: Optional[dict[str, float]] = None,
):
    required_skills = list(
        {
            skill.name.strip().lower()
            for skill in job.skills
            if skill.name and skill.name.strip()
        }
    )

    if not required_skills:
        return None

    results = semantic_similarity(
        list(resume_skills),
        required_skills,
    )

    matched = []
    missing = []
    sim_sum = 0.0

    for item in results:
        if item["matched"]:
            matched.append(item["required_skill"])
            sim_sum += item["similarity"]
        else:
            missing.append(item["required_skill"])

    skill_score = round((len(matched) / len(required_skills)) * 100.0, 2)
    semantic_score = round((sim_sum / len(required_skills)) * 100.0, 2)

    narrative = _build_resume_narrative(profile or {}, resume_text)
    job_desc = f"{job.title}. {getattr(job, 'description', None) or ''} Skills: {', '.join(required_skills)}".strip()
    description_score = round(text_similarity(narrative, job_desc) * 100.0, 2)

    experience_score, exp_reason = _compute_experience_score(
        profile=profile or {},
        job_level=getattr(job, "experience_level", None),
        preferred_level=preferred_experience_level,
        explicit_years=years_of_experience,
    )
    location_score, loc_reason = _compute_location_score(
        job_location=getattr(job, "location", None),
        preferred_location=preferred_location,
    )

    norm_weights = _normalize_weights(weights)
    weighted_score = round(
        norm_weights["skill"] * skill_score
        + norm_weights["semantic"] * semantic_score
        + norm_weights["description"] * description_score
        + norm_weights["experience"] * experience_score
        + norm_weights["location"] * location_score,
        2,
    )

    exact_count = sum(1 for r in results if r.get("match_type") == "exact")
    equiv_count = sum(1 for r in results if r.get("match_type") == "equivalent")
    sem_count = sum(1 for r in results if r.get("match_type") == "semantic")

    reasons = [
        f"Matched {len(matched)}/{len(required_skills)} required skills ({exact_count} exact, {equiv_count} equivalent, {sem_count} semantic).",
        f"Job description alignment: {description_score:.1f}%.",
        exp_reason,
        loc_reason,
    ]
    if missing:
        reasons.append(f"Missing skills: {', '.join(missing)}.")

    explanation = (
        f"Overall {weighted_score:.1f}% = "
        f"{norm_weights['skill']:.2f}*Skill({skill_score:.1f}%) + "
        f"{norm_weights['semantic']:.2f}*Semantic({semantic_score:.1f}%) + "
        f"{norm_weights['description']:.2f}*Description({description_score:.1f}%) + "
        f"{norm_weights['experience']:.2f}*Experience({experience_score:.1f}%) + "
        f"{norm_weights['location']:.2f}*Location({location_score:.1f}%)."
    )

    return {
        "match_percentage": weighted_score,
        "skill_match_percentage": skill_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "semantic_details": results,
        "total_required_skills": len(required_skills),
        "score_breakdown": {
            "skill_score": skill_score,
            "semantic_score": semantic_score,
            "description_score": description_score,
            "experience_score": experience_score,
            "location_score": location_score,
            "weights_used": norm_weights,
        },
        "explanation": explanation,
        "score_reasons": reasons,
    }


def recommend_jobs(
    profile: dict,
    jobs,
    resume_text: Optional[str] = None,
    preferred_location: Optional[str] = None,
    preferred_experience_level: Optional[str] = None,
    years_of_experience: Optional[float] = None,
    weights: Optional[dict[str, float]] = None,
    top_n: Optional[int] = None,
):
    resume_skills = get_resume_skills(profile)
    recommendations = []

    for job in jobs:
        result = calculate_match(
            resume_skills=resume_skills,
            job=job,
            profile=profile,
            resume_text=resume_text,
            preferred_location=preferred_location,
            preferred_experience_level=preferred_experience_level,
            years_of_experience=years_of_experience,
            weights=weights,
        )
        if result is None:
            continue

        recommendations.append(
            {
                "job_id": job.id,
                "title": job.title,
                "company": job.company,
                "description": getattr(job, "description", None),
                "location": job.location,
                "experience_level": job.experience_level,
                **result,
            }
        )

    recommendations.sort(
        key=lambda item: (item["match_percentage"], item["skill_match_percentage"]),
        reverse=True,
    )

    if top_n is not None and top_n > 0:
        recommendations = recommendations[:top_n]

    return recommendations
