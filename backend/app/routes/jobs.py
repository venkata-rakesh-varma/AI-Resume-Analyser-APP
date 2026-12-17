
from typing import Union

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.connection import get_db
from app.models.models import Job, SavedJob, User
from app.schemas.auth_schema import SavedJobCreate, SavedJobOut
from app.schemas.job_schema import JobRecommendRequest
from app.schemas.resume_schema import ResumeProfile
from app.schemas.skill_gap_schema import SkillGapRequest, SkillGapResponse
from app.services.job_matcher import _normalize_weights, recommend_jobs
from app.services.skill_gap import analyze_skill_gaps

router = APIRouter()


@router.post("/recommend")
def get_job_recommendations(
    payload: Union[JobRecommendRequest, ResumeProfile],
    db: Session = Depends(get_db),
):
    jobs = db.query(Job).all()

    if isinstance(payload, JobRecommendRequest):
        weights_dict = payload.weights.model_dump() if payload.weights else None
        recommendations = recommend_jobs(
            profile=payload.profile.model_dump(),
            jobs=jobs,
            resume_text=payload.resume_text,
            preferred_location=payload.preferred_location,
            preferred_experience_level=payload.preferred_experience_level,
            years_of_experience=payload.years_of_experience,
            weights=weights_dict,
            top_n=payload.top_n,
        )
        applied_weights = _normalize_weights(weights_dict)
    else:
        recommendations = recommend_jobs(payload.model_dump(), jobs)
        applied_weights = _normalize_weights(None)

    return {
        "total_jobs": len(recommendations),
        "matching_config": {
            "weights": applied_weights,
            "one_to_one_assignment": True,
            "formula": "weighted sum of skill coverage, semantic similarity, description similarity, experience alignment, and location match",
        },
        "recommendations": recommendations,
    }


@router.post("/skill-gap", response_model=SkillGapResponse)
def get_skill_gap_analysis(
    payload: SkillGapRequest,
    db: Session = Depends(get_db),
):
    """Identify per-job and cross-job skill gaps and recommend learning resources."""
    query = db.query(Job)
    if payload.job_ids is not None:
        if not payload.job_ids:
            raise HTTPException(
                status_code=400,
                detail="job_ids cannot be an empty list when provided",
            )
        query = query.filter(Job.id.in_(payload.job_ids))

    jobs = query.all()
    if payload.job_ids is not None and not jobs:
        raise HTTPException(
            status_code=404,
            detail="No jobs found for the provided job_ids",
        )

    return analyze_skill_gaps(
        db=db,
        profile=payload.profile.model_dump(),
        jobs=jobs,
        top_n=None if payload.job_ids is not None else payload.top_n,
    )
@router.get("/saved", response_model=list[SavedJobOut])
def list_saved_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return jobs saved by the authenticated user."""
    rows = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id)
        .order_by(SavedJob.saved_at.desc())
        .all()
    )
    return [
        SavedJobOut(
            id=item.id,
            job_id=item.job_id,
            title=item.job.title,
            company=item.job.company,
            location=item.job.location,
            experience_level=item.job.experience_level,
            skills=[s.name for s in item.job.skills],
            notes=item.notes,
            saved_at=item.saved_at,
        )
        for item in rows
        if item.job is not None
    ]


@router.post("/saved", response_model=SavedJobOut, status_code=status.HTTP_201_CREATED)
def save_job(
    payload: SavedJobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bookmark a job for the authenticated user."""
    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    existing = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_id == payload.job_id)
        .first()
    )
    if existing is not None:
        existing.notes = payload.notes
        db.add(existing)
        db.commit()
        db.refresh(existing)
        saved = existing
    else:
        saved = SavedJob(
            user_id=current_user.id,
            job_id=payload.job_id,
            notes=payload.notes,
        )
        db.add(saved)
        db.commit()
        db.refresh(saved)

    return SavedJobOut(
        id=saved.id,
        job_id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        experience_level=job.experience_level,
        skills=[s.name for s in job.skills],
        notes=saved.notes,
        saved_at=saved.saved_at,
    )


@router.delete("/saved/{job_id}")
def unsave_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove a saved job bookmark for the authenticated user."""
    saved = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_id == job_id)
        .first()
    )
    if saved is None:
        raise HTTPException(status_code=404, detail="Saved job not found")
    db.delete(saved)
    db.commit()
    return {"message": "Job removed from saved list"}


@router.get("/")
def get_jobs(db: Session = Depends(get_db)):

    jobs = db.query(Job).all()

    return [
        {
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "description": job.description,
            "experience_level": job.experience_level,
            "location": job.location,
            "skills": [
                skill.name for skill in job.skills
            ]
        }
        for job in jobs
    ]


@router.get("/{job_id}")
def get_job(
    job_id: int,
    db: Session = Depends(get_db)
):

    job = db.query(Job).filter(
        Job.id == job_id
    ).first()

    if job is None:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "description": job.description,
        "experience_level": job.experience_level,
        "location": job.location,
        "skills": [
            skill.name for skill in job.skills
        ]
    }
