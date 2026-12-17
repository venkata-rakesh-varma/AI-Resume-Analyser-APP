import hashlib
import os
import threading
from typing import Optional
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user, get_optional_current_user
from app.database.connection import SessionLocal, get_db
from app.models.models import Job, Resume, Skill, User
from app.schemas.resume_improve_schema import (
    AtsScoreRequest,
    AtsScoreResponse,
    ResumeImproveRequest,
    ResumeImproveResponse,
)
from app.services.job_matcher import get_resume_skills
from app.services.pdf_parser import extract_resume
from app.services.rag_service import OllamaUnavailableError
from app.services.resume_improver import analyze_ats_score, improve_resume
from app.services.skill_extractor import extract_skills

router = APIRouter()

UPLOAD_DIR = get_settings().upload_dir
os.makedirs(UPLOAD_DIR, exist_ok=True)

_TASKS_LOCK = threading.Lock()
_ANALYSIS_TASKS: dict[str, dict] = {}


class ResumeTextRequest(BaseModel):
    resume_text: str = Field(min_length=50, max_length=50000)
    filename: Optional[str] = Field(default=None, max_length=255)
    file_hash: Optional[str] = Field(default=None, max_length=64)
    save: bool = True


def _run_background_analysis(
    task_id: str,
    resume_text: str,
    filename: Optional[str],
    file_hash: Optional[str],
    save: bool,
    user_id: Optional[int],
) -> None:
    with _TASKS_LOCK:
        _ANALYSIS_TASKS[task_id]["status"] = "running"

    db = SessionLocal()
    try:
        profile = extract_skills(resume_text)
        profile_dict = profile.model_dump()
        ats = analyze_ats_score(db=db, resume_text=resume_text, profile_dict=profile_dict)

        saved_resume_id = None
        if user_id is not None and save:
            user = db.query(User).filter(User.id == user_id).first()
            if user is not None:
                saved = _persist_resume_for_user(
                    db=db,
                    user=user,
                    resume_text=resume_text,
                    profile_dict=profile_dict,
                    filename=filename,
                    file_hash=file_hash,
                    ats_score=ats.ats_score,
                )
                saved_resume_id = saved.id

        with _TASKS_LOCK:
            _ANALYSIS_TASKS[task_id] = {
                "task_id": task_id,
                "user_id": user_id,
                "status": "completed",
                "resume_id": saved_resume_id,
                "ats_score": ats.ats_score,
                "profile": profile_dict,
                "error": None,
            }
    except Exception as exc:
        with _TASKS_LOCK:
            _ANALYSIS_TASKS[task_id] = {
                "task_id": task_id,
                "user_id": user_id,
                "status": "failed",
                "resume_id": None,
                "ats_score": None,
                "profile": None,
                "error": str(exc),
            }
    finally:
        db.close()


def _persist_resume_for_user(
    db: Session,
    user: User,
    resume_text: str,
    profile_dict: dict,
    filename: Optional[str],
    file_hash: Optional[str],
    ats_score: float,
) -> Resume:
    resume = Resume(
        user_id=user.id,
        filename=filename or "pasted_resume.txt",
        file_hash=file_hash,
        extracted_text=resume_text,
        profile=profile_dict,
        ats_score=ats_score,
    )

    skill_names = sorted(get_resume_skills(profile_dict))
    for name in skill_names:
        skill = db.query(Skill).filter(func.lower(Skill.name) == name.lower()).first()
        if skill is None:
            skill = Skill(name=name)
            db.add(skill)
            db.flush()
        resume.skills.append(skill)

    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.post("/analyze")
def analyze_resume(
    data: ResumeTextRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    try:
        profile = extract_skills(data.resume_text)
        profile_dict = profile.model_dump()
        ats = analyze_ats_score(db=db, resume_text=data.resume_text, profile_dict=profile_dict)

        saved_resume_id = None
        if current_user is not None and data.save:
            saved = _persist_resume_for_user(
                db=db,
                user=current_user,
                resume_text=data.resume_text,
                profile_dict=profile_dict,
                filename=data.filename,
                file_hash=data.file_hash,
                ats_score=ats.ats_score,
            )
            saved_resume_id = saved.id

        return {
            "message": "Resume analyzed successfully",
            "resume_id": saved_resume_id,
            "ats_score": ats.ats_score,
            "profile": profile_dict,
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"AI analysis failed: {str(e)}",
        )


@router.post("/analyze-async", status_code=202)
def analyze_resume_async(
    data: ResumeTextRequest,
    background_tasks: BackgroundTasks,
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Queue AI resume extraction as a background task and return a polling task_id."""
    task_id = str(uuid.uuid4())
    user_id = current_user.id if current_user else None
    with _TASKS_LOCK:
        _ANALYSIS_TASKS[task_id] = {
            "task_id": task_id,
            "user_id": user_id,
            "status": "pending",
            "resume_id": None,
            "ats_score": None,
            "profile": None,
            "error": None,
        }
    background_tasks.add_task(
        _run_background_analysis,
        task_id,
        data.resume_text,
        data.filename,
        data.file_hash,
        data.save,
        user_id,
    )
    return {"task_id": task_id, "status": "pending"}


@router.get("/tasks/{task_id}")
def get_analysis_task_status(
    task_id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Check status of a background resume analysis task."""
    with _TASKS_LOCK:
        task = _ANALYSIS_TASKS.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Analysis task not found")
    if task["user_id"] is not None and (current_user is None or current_user.id != task["user_id"]):
        raise HTTPException(status_code=403, detail="Not authorized to access this task")
    return {k: v for k, v in task.items() if k != "user_id"}


@router.post("/ats-score", response_model=AtsScoreResponse)
def resume_ats_score(
    payload: AtsScoreRequest,
    db: Session = Depends(get_db),
):
    """Evaluate ATS-friendly formatting, section completeness, weak bullets, and job keywords."""
    if payload.job_id is not None:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if job is None:
            raise HTTPException(status_code=404, detail="Target job not found")

    return analyze_ats_score(
        db=db,
        resume_text=payload.resume_text,
        profile_dict=payload.profile.model_dump() if payload.profile else None,
        job_id=payload.job_id,
        job_description=payload.job_description,
    )


@router.post("/improve", response_model=ResumeImproveResponse)
def resume_improve(
    payload: ResumeImproveRequest,
    db: Session = Depends(get_db),
):
    """Generate truthful AI-powered resume improvement suggestions, summary, and bullet rewrites."""
    if payload.job_id is not None:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if job is None:
            raise HTTPException(status_code=404, detail="Target job not found")

    try:
        return improve_resume(
            db=db,
            resume_text=payload.resume_text,
            profile_dict=payload.profile.model_dump() if payload.profile else None,
            job_id=payload.job_id,
            job_description=payload.job_description,
        )
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Resume improvement failed: {str(exc)}",
        ) from exc


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    safe_name = os.path.basename(file.filename or "")
    ext = os.path.splitext(safe_name)[1].lower()

    if ext not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported",
        )

    file_id = str(uuid.uuid4())
    filename = file_id + ext
    path = os.path.join(UPLOAD_DIR, filename)

    try:
        content = await file.read(settings.max_upload_bytes + 1)

        if len(content) > settings.max_upload_bytes:
            raise HTTPException(
                status_code=413,
                detail="File size exceeds 10 MB",
            )

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Empty file",
            )

        if ext == ".pdf" and not content.startswith(b"%PDF"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file header",
            )
        if ext == ".docx" and not content.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=400,
                detail="Invalid DOCX file header",
            )

        file_hash = hashlib.sha256(content).hexdigest()
        existing_resume = None
        if current_user is not None:
            existing_resume = (
                db.query(Resume)
                .filter(Resume.user_id == current_user.id, Resume.file_hash == file_hash)
                .order_by(Resume.id.desc())
                .first()
            )

        with open(path, "wb") as f:
            f.write(content)

        text = extract_resume(path)

        if not text:
            raise HTTPException(
                status_code=422,
                detail="No text found. Scanned PDFs need OCR.",
            )

        return {
            "message": "Resume uploaded successfully",
            "file_id": file_id,
            "filename": safe_name,
            "file_hash": file_hash,
            "is_duplicate": existing_resume is not None,
            "existing_resume_id": existing_resume.id if existing_resume else None,
            "extracted_text": text,
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=400 if "corrupt" in str(e).lower() else 500,
            detail=f"Resume processing failed: {str(e)}",
        )

    finally:
        if os.path.exists(path):
            os.remove(path)


@router.get("/history")
def get_resume_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the authenticated user's analyzed resume history ordered newest first."""
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.id.desc())
        .all()
    )
    return {
        "total": len(resumes),
        "resumes": [
            {
                "id": r.id,
                "filename": r.filename,
                "file_hash": r.file_hash,
                "ats_score": r.ats_score,
                "profile": r.profile,
                "skills": [s.name for s in r.skills],
                "created_at": r.created_at,
            }
            for r in resumes
        ],
    }


@router.get("/{resume_id}")
def get_resume_by_id(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return a single saved resume belonging to the authenticated user."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    return {
        "id": resume.id,
        "filename": resume.filename,
        "file_hash": resume.file_hash,
        "ats_score": resume.ats_score,
        "extracted_text": resume.extracted_text,
        "profile": resume.profile,
        "skills": [s.name for s in resume.skills],
        "created_at": resume.created_at,
    }


@router.delete("/{resume_id}")
def delete_resume_by_id(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a saved resume belonging to the authenticated user."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found")

    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted successfully"}
