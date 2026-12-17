from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.models import Job, LearningProgress, Resource, User
from app.schemas.auth_schema import LearningProgressOut, LearningProgressUpsert
from app.schemas.rag_schema import (
    LearningChatRequest,
    LearningChatResponse,
    RagReindexResponse,
    RoadmapResponse,
)
from app.schemas.skill_gap_schema import (
    LearningRecommendRequest,
    LearningRecommendResponse,
    LearningResourceOut,
)
from app.services.learning_recommender import (
    list_resources,
    recommend_resources_for_skills,
)
from app.services.rag_service import (
    OllamaUnavailableError,
    answer_learning_query,
    generate_learning_roadmap,
    reindex_knowledge_base,
)
from app.services.skill_gap import analyze_skill_gaps

router = APIRouter()


@router.get("/resources", response_model=list[LearningResourceOut])
def get_learning_resources(
    skill: Optional[str] = Query(default=None, description="Optional skill name filter"),
    db: Session = Depends(get_db),
):
    """Return available learning resources from PostgreSQL."""
    return list_resources(db=db, skill=skill)


@router.post("/recommend", response_model=LearningRecommendResponse)
def recommend_learning_resources(
    payload: LearningRecommendRequest,
    db: Session = Depends(get_db),
):
    """Recommend deduplicated learning resources for explicit skills or a resume profile's skill gaps."""
    skills = list(payload.skills)
    priorities: dict[str, tuple[float, str]] = {}

    if not skills and payload.profile is not None:
        query = db.query(Job)
        if payload.job_ids:
            query = query.filter(Job.id.in_(payload.job_ids))
        jobs = query.all()
        gap_report = analyze_skill_gaps(
            db=db,
            profile=payload.profile.model_dump(),
            jobs=jobs,
            top_n=payload.top_n,
        )
        skills = [item.skill for item in gap_report.prioritized_missing_skills]
        priorities = {
            item.skill.lower(): (item.priority_score, item.priority_level)
            for item in gap_report.prioritized_missing_skills
        }

    if not skills and payload.profile is None:
        raise HTTPException(
            status_code=400,
            detail="Provide either a non-empty 'skills' list or a 'profile' to compute learning recommendations.",
        )

    result = recommend_resources_for_skills(
        db=db,
        skills=skills,
        priorities=priorities,
    )
    return LearningRecommendResponse(**result)


@router.post("/chat", response_model=LearningChatResponse)
def learning_assistant_chat(
    payload: LearningChatRequest,
    db: Session = Depends(get_db),
):
    """Answer technical learning questions using FAISS RAG and local Ollama."""
    try:
        return answer_learning_query(
            db=db,
            query=payload.query,
            history=payload.history,
            top_k=payload.top_k,
            skill_filter=payload.skill_filter,
        )
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/roadmap", response_model=RoadmapResponse)
def get_learning_roadmap(
    skill: str = Query(..., min_length=1, max_length=100, description="Target skill for roadmap"),
    days: int = Query(default=30, ge=3, le=180, description="Number of days for the roadmap"),
    level: str = Query(default="beginner", description="Skill level (beginner, intermediate, advanced)"),
    db: Session = Depends(get_db),
):
    """Generate a personalized learning roadmap grounded in retrieved resources."""
    try:
        return generate_learning_roadmap(
            db=db,
            skill=skill,
            days=days,
            level=level,
        )
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/rag/reindex", response_model=RagReindexResponse)
def rebuild_rag_index(db: Session = Depends(get_db)):
    """Rebuild the FAISS index from PostgreSQL resources and markdown documentation."""
    return reindex_knowledge_base(db=db)


@router.get("/progress", response_model=list[LearningProgressOut])
def get_user_learning_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the authenticated user's learning progress entries."""
    rows = (
        db.query(LearningProgress)
        .filter(LearningProgress.user_id == current_user.id)
        .order_by(LearningProgress.updated_at.desc())
        .all()
    )
    return [
        LearningProgressOut(
            id=row.id,
            skill_name=row.skill_name,
            resource_id=row.resource_id,
            resource_title=row.resource.title if row.resource else None,
            resource_url=row.resource.url if row.resource else None,
            status=row.status,
            progress_percent=row.progress_percent,
            notes=row.notes,
            updated_at=row.updated_at,
        )
        for row in rows
    ]


@router.post("/progress", response_model=LearningProgressOut, status_code=status.HTTP_201_CREATED)
def upsert_user_learning_progress(
    payload: LearningProgressUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create or update learning progress for a skill or resource."""
    resource = None
    if payload.resource_id is not None:
        resource = db.query(Resource).filter(Resource.id == payload.resource_id).first()
        if resource is None:
            raise HTTPException(status_code=404, detail="Learning resource not found")

    cleaned_skill = payload.skill_name.strip()
    existing = (
        db.query(LearningProgress)
        .filter(
            LearningProgress.user_id == current_user.id,
            func.lower(LearningProgress.skill_name) == cleaned_skill.lower(),
            LearningProgress.resource_id == payload.resource_id,
        )
        .first()
    )

    percent = 100.0 if payload.status == "completed" else payload.progress_percent
    if existing is not None:
        existing.status = payload.status
        existing.progress_percent = percent
        existing.notes = payload.notes
        db.add(existing)
        db.commit()
        db.refresh(existing)
        entry = existing
    else:
        entry = LearningProgress(
            user_id=current_user.id,
            skill_name=cleaned_skill,
            resource_id=payload.resource_id,
            status=payload.status,
            progress_percent=percent,
            notes=payload.notes,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)

    return LearningProgressOut(
        id=entry.id,
        skill_name=entry.skill_name,
        resource_id=entry.resource_id,
        resource_title=resource.title if resource else (entry.resource.title if entry.resource else None),
        resource_url=resource.url if resource else (entry.resource.url if entry.resource else None),
        status=entry.status,
        progress_percent=entry.progress_percent,
        notes=entry.notes,
        updated_at=entry.updated_at,
    )


@router.delete("/progress/{progress_id}")
def delete_learning_progress(
    progress_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a learning progress entry belonging to the authenticated user."""
    entry = (
        db.query(LearningProgress)
        .filter(
            LearningProgress.id == progress_id,
            LearningProgress.user_id == current_user.id,
        )
        .first()
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="Learning progress entry not found")
    db.delete(entry)
    db.commit()
    return {"message": "Learning progress entry deleted"}
