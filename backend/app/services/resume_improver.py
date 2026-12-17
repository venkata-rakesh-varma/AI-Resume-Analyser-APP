import json
import re
from typing import Optional

import requests
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import Job
from app.schemas.resume_improve_schema import (
    AtsScoreResponse,
    AtsSubScores,
    ResumeImproveAIOutput,
    ResumeImproveResponse,
    RewrittenItem,
    WeakDescriptionItem,
)
from app.services.job_matcher import get_resume_skills
from app.services.rag_service import OllamaUnavailableError


STRONG_ACTION_VERBS = {
    "built",
    "designed",
    "developed",
    "implemented",
    "architected",
    "engineered",
    "optimized",
    "automated",
    "deployed",
    "led",
    "created",
    "reduced",
    "improved",
    "integrated",
    "migrated",
    "tested",
    "scaled",
    "analyzed",
    "configured",
    "orchestrated",
}

KNOWN_TECH_KEYWORDS = [
    "python",
    "fastapi",
    "django",
    "flask",
    "sql",
    "postgresql",
    "mysql",
    "mongodb",
    "git",
    "docker",
    "kubernetes",
    "aws",
    "aws glue",
    "amazon s3",
    "amazon redshift",
    "apache spark",
    "apache airflow",
    "linux",
    "machine learning",
    "scikit-learn",
    "nlp",
    "react",
    "node.js",
    "express",
    "javascript",
    "typescript",
    "java",
    "spring boot",
    "rest api",
    "ci/cd",
    "pytest",
    "faiss",
]

SECTION_PATTERNS = {
    "contact": re.compile(r"(@|linkedin\.com|github\.com|\+?\d[\d\s\-()]{7,})", re.I),
    "summary": re.compile(r"\b(summary|objective|profile|about me)\b", re.I),
    "skills": re.compile(r"\b(skills|technical skills|technologies|tech stack)\b", re.I),
    "experience": re.compile(r"\b(experience|work history|employment|internship)\b", re.I),
    "projects": re.compile(r"\b(projects|academic projects|personal projects)\b", re.I),
    "education": re.compile(r"\b(education|b\.tech|b\.e|bachelor|master|university|degree)\b", re.I),
}


def _extract_keywords_from_job(job: Optional[Job], job_description: Optional[str]) -> list[str]:
    keywords: list[str] = []
    seen: set[str] = set()

    if job is not None:
        for skill in job.skills:
            name = skill.name.strip()
            if name and name.lower() not in seen:
                seen.add(name.lower())
                keywords.append(name)

    text_source = " ".join(
        part for part in [job.description if job else "", job_description or ""] if part
    ).lower()

    if text_source:
        for kw in KNOWN_TECH_KEYWORDS:
            pattern = r"(?<!\w)" + re.escape(kw) + r"(?!\w)"
            if re.search(pattern, text_source) and kw not in seen:
                seen.add(kw)
                keywords.append(kw)

    return keywords


def _evaluate_weak_descriptions(profile_dict: dict) -> list[WeakDescriptionItem]:
    weak_items: list[WeakDescriptionItem] = []

    for section_key, label in [("projects", "Projects"), ("experience", "Experience")]:
        entries = profile_dict.get(section_key) or []
        for entry in entries:
            text = str(entry).strip()
            if not text:
                continue
            words = text.split()
            lower_words = {w.strip(".,:;!?()").lower() for w in words}
            has_verb = bool(lower_words & STRONG_ACTION_VERBS)
            has_metric = bool(re.search(r"\d+%|\d+x|\b\d{2,}\b", text))

            issues: list[str] = []
            if len(words) < 10:
                issues.append("too brief to convey scope and technical depth")
            if not has_verb:
                issues.append("lacks a strong action verb")
            if not has_metric:
                issues.append("no measurable outcome or scale indicator")

            if issues:
                weak_items.append(
                    WeakDescriptionItem(
                        section=label,
                        original=text,
                        issue="; ".join(issues),
                        suggestion=(
                            f"Start with a strong action verb, name the technologies used, and clarify the "
                            f"real outcome (without inventing metrics you did not measure)."
                        ),
                    )
                )

    return weak_items


def analyze_ats_score(
    db: Session,
    resume_text: str,
    profile_dict: Optional[dict] = None,
    job_id: Optional[int] = None,
    job_description: Optional[str] = None,
) -> AtsScoreResponse:
    """Compute deterministic ATS compatibility score, formatting audit, and job keyword gaps."""
    text = resume_text.strip()
    lower_text = text.lower()
    profile_dict = profile_dict or {}

    detected_sections: list[str] = []
    missing_sections: list[str] = []
    for name, pattern in SECTION_PATTERNS.items():
        if pattern.search(text):
            detected_sections.append(name)
        else:
            missing_sections.append(name)

    section_completeness = round((len(detected_sections) / len(SECTION_PATTERNS)) * 100, 2)

    has_email = bool(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)) or bool(
        profile_dict.get("email")
    )
    has_phone = bool(re.search(r"(\+?\d[\d\s\-()]{7,}\d)", text)) or bool(profile_dict.get("phone"))
    contact_info = round(((1 if has_email else 0) + (1 if has_phone else 0)) * 50.0, 2)

    formatting_issues: list[str] = []
    formatting_score = 100.0
    word_count = len(text.split())
    if word_count < 120:
        formatting_issues.append("Resume is very short (<120 words); expand project and experience details.")
        formatting_score -= 20.0
    elif word_count > 1200:
        formatting_issues.append("Resume exceeds ~1200 words; trim redundant phrasing for 1-2 page ATS readability.")
        formatting_score -= 10.0

    if text.count("|") > 8:
        formatting_issues.append("Heavy pipe/table formatting detected; complex tables can scramble ATS parsers.")
        formatting_score -= 15.0

    if not re.search(r"(^|\n)\s*[-*•]", text):
        formatting_issues.append("Use concise bullet points (- or *) under experience and project sections.")
        formatting_score -= 10.0

    if "summary" in missing_sections:
        formatting_issues.append("Add a 2-3 sentence Professional Summary tailored to your target role.")
        formatting_score -= 10.0

    formatting_score = max(0.0, round(formatting_score, 2))

    # Impact & action verbs
    metric_hits = len(re.findall(r"\b\d+(?:\.\d+)?%|\b\d+x\b|\b\d+\s*(?:ms|s|users|records|apis|jobs)\b", lower_text))
    verb_hits = sum(1 for v in STRONG_ACTION_VERBS if re.search(rf"\b{re.escape(v)}\b", lower_text))
    impact_metrics = min(100.0, round(min(metric_hits, 4) * 15.0 + min(verb_hits, 5) * 8.0, 2))

    # Job keyword alignment
    target_job: Optional[Job] = None
    if job_id is not None:
        target_job = db.query(Job).filter(Job.id == job_id).first()

    target_keywords = _extract_keywords_from_job(target_job, job_description)
    resume_skill_set = get_resume_skills(profile_dict) if profile_dict else set()

    matched_keywords: list[str] = []
    recommended_keywords: list[str] = []
    for kw in target_keywords:
        kw_lower = kw.lower()
        in_text = bool(re.search(rf"(?<!\w){re.escape(kw_lower)}(?!\w)", lower_text))
        if in_text or kw_lower in resume_skill_set:
            matched_keywords.append(kw)
        else:
            recommended_keywords.append(kw)

    if target_keywords:
        keyword_alignment = round((len(matched_keywords) / len(target_keywords)) * 100.0, 2)
    else:
        # Fallback: measure breadth of recognized technical skills in resume
        detected_tech = [
            kw for kw in KNOWN_TECH_KEYWORDS
            if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", lower_text)
        ]
        keyword_alignment = min(100.0, round(len(detected_tech) * 12.5, 2))
        matched_keywords = detected_tech

    ats_score = round(
        0.25 * section_completeness
        + 0.15 * contact_info
        + 0.25 * formatting_score
        + 0.15 * impact_metrics
        + 0.20 * keyword_alignment,
        2,
    )

    if ats_score >= 80:
        quality_rating = "Strong"
    elif ats_score >= 60:
        quality_rating = "Good"
    elif ats_score >= 40:
        quality_rating = "Needs Improvement"
    else:
        quality_rating = "Weak"

    weak_descriptions = _evaluate_weak_descriptions(profile_dict)

    suggestions: list[str] = list(formatting_issues)
    if not has_email:
        suggestions.append("Include a professional email address in the header.")
    if not has_phone:
        suggestions.append("Include a reachable phone number in the contact header.")
    if recommended_keywords:
        suggestions.append(
            f"Consider highlighting or learning missing target keywords if applicable: {', '.join(recommended_keywords[:8])}."
        )
    if weak_descriptions:
        suggestions.append(
            f"Strengthen {len(weak_descriptions)} brief or passive project/experience bullet(s) using action verbs and concrete scope."
        )

    return AtsScoreResponse(
        ats_score=ats_score,
        quality_rating=quality_rating,
        sub_scores=AtsSubScores(
            section_completeness=section_completeness,
            contact_info=contact_info,
            formatting=formatting_score,
            impact_metrics=impact_metrics,
            keyword_alignment=keyword_alignment,
        ),
        detected_sections=detected_sections,
        missing_sections=missing_sections,
        formatting_issues=formatting_issues,
        missing_technical_skills=recommended_keywords,
        matched_keywords=matched_keywords,
        recommended_keywords=recommended_keywords,
        weak_descriptions=weak_descriptions,
        improvement_suggestions=suggestions,
    )


def improve_resume(
    db: Session,
    resume_text: str,
    profile_dict: Optional[dict] = None,
    job_id: Optional[int] = None,
    job_description: Optional[str] = None,
) -> ResumeImproveResponse:
    """Evaluate resume quality, run ATS analysis, and generate truthful AI improvements via Ollama."""
    settings = get_settings()
    ats_report = analyze_ats_score(
        db=db,
        resume_text=resume_text,
        profile_dict=profile_dict,
        job_id=job_id,
        job_description=job_description,
    )

    target_context = ""
    if job_id is not None:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job is not None:
            target_context = (
                f"Target Job: {job.title} at {job.company or 'Company'} "
                f"({job.experience_level or ''}). Description: {job.description or ''}. "
                f"Required skills: {', '.join(s.name for s in job.skills)}."
            )
    elif job_description:
        target_context = f"Target Job Description: {job_description[:1500]}"

    prompt = (
        "You are a senior technical resume coach. Improve the resume below truthfully.\n"
        "STRICT RULES:\n"
        "1. NEVER fabricate qualifications, certifications, employers, job titles, dates, degrees, or metrics.\n"
        "2. Only rewrite projects and experience entries that actually appear in the supplied resume.\n"
        "3. If a metric is missing, do not invent numbers; focus on clear action verbs, architecture, and technologies already mentioned (or use placeholders like '[X%]' only if indicating where the candidate can fill in their real figure).\n"
        "4. Write a concise 2-3 sentence professional_summary grounded strictly in the resume.\n"
        "5. Return valid JSON matching the requested schema.\n\n"
        f"{target_context}\n\n"
        f"ATS Missing Keywords: {', '.join(ats_report.recommended_keywords)}\n"
        f"RESUME:\n{resume_text[:4000]}"
    )

    try:
        response = requests.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": settings.ollama_extract_model,
                "messages": [{"role": "user", "content": prompt}],
                "format": ResumeImproveAIOutput.model_json_schema(),
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_ctx": settings.ollama_num_ctx,
                    "num_predict": 650,
                },
            },
            timeout=180,
        )
        response.raise_for_status()
        content = response.json()["message"]["content"]
        ai_output = ResumeImproveAIOutput.model_validate(json.loads(content))
    except requests.RequestException as exc:
        raise OllamaUnavailableError(f"Ollama service is unavailable: {exc}") from exc
    except Exception as exc:
        raise RuntimeError(f"Failed to parse structured resume improvement output: {exc}") from exc

    merged_suggestions = list(ats_report.improvement_suggestions)
    for item in ai_output.improvement_suggestions:
        if item.strip() and item.strip() not in merged_suggestions:
            merged_suggestions.append(item.strip())

    return ResumeImproveResponse(
        overall_quality_score=ats_report.ats_score,
        ats_report=ats_report,
        professional_summary=ai_output.professional_summary,
        improved_projects=[
            RewrittenItem(**item.model_dump()) for item in ai_output.improved_projects
        ],
        improved_experience=[
            RewrittenItem(**item.model_dump()) for item in ai_output.improved_experience
        ],
        improvement_suggestions=merged_suggestions,
        grounding_notice=(
            "All suggestions and rewritten bullets are constrained strictly to facts present in your "
            "submitted resume. No skills, certifications, or employment history were fabricated."
        ),
        model_used=settings.ollama_extract_model,
    )
