from sqlalchemy.orm import Session

from app.models.models import Job, LearningProgress, Resume, SavedJob, User
from app.schemas.dashboard_schema import (
    BestMatchingJobItem,
    CommonMissingSkillItem,
    DashboardAnalyticsResponse,
    RecentResumeHistoryItem,
)
from app.services.job_matcher import recommend_jobs
from app.services.skill_gap import analyze_skill_gaps


def compute_dashboard_analytics(db: Session, user: User) -> DashboardAnalyticsResponse:
    """Aggregate resume history, job matches, skill gaps, ATS score, and learning progress."""
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == user.id)
        .order_by(Resume.id.desc())
        .all()
    )
    saved_jobs_count = db.query(SavedJob).filter(SavedJob.user_id == user.id).count()
    progress_rows = (
        db.query(LearningProgress).filter(LearningProgress.user_id == user.id).all()
    )

    total_resumes = len(resumes)
    latest_ats = float(resumes[0].ats_score) if resumes and resumes[0].ats_score is not None else 0.0

    best_jobs: list[BestMatchingJobItem] = []
    common_missing: list[CommonMissingSkillItem] = []
    avg_match = 0.0

    if resumes and resumes[0].profile:
        jobs = db.query(Job).all()
        recs = recommend_jobs(
            profile=resumes[0].profile,
            jobs=jobs,
            resume_text=resumes[0].extracted_text,
            preferred_location=user.preferred_location,
            preferred_experience_level=user.experience_level,
            years_of_experience=user.years_of_experience,
        )
        if recs:
            avg_match = round(
                sum(r["match_percentage"] for r in recs) / len(recs), 2
            )
            best_jobs = [
                BestMatchingJobItem(
                    job_id=r["job_id"],
                    title=r["title"],
                    company=r.get("company"),
                    match_percentage=r["match_percentage"],
                )
                for r in recs[:5]
            ]

        gap_report = analyze_skill_gaps(
            db=db,
            profile=resumes[0].profile,
            jobs=jobs,
            top_n=5,
        )
        common_missing = [
            CommonMissingSkillItem(
                skill=item.skill,
                frequency=item.frequency,
                priority_level=item.priority_level,
            )
            for item in gap_report.prioritized_missing_skills[:6]
        ]

    status_breakdown = {"not_started": 0, "in_progress": 0, "completed": 0}
    for row in progress_rows:
        status_breakdown[row.status] = status_breakdown.get(row.status, 0) + 1

    avg_learning = (
        round(sum(r.progress_percent for r in progress_rows) / len(progress_rows), 2)
        if progress_rows
        else 0.0
    )

    recent_history = [
        RecentResumeHistoryItem(
            id=r.id,
            filename=r.filename,
            ats_score=r.ats_score,
            skills_count=len(r.skills),
            created_at=r.created_at.isoformat() if r.created_at else None,
        )
        for r in resumes[:5]
    ]

    return DashboardAnalyticsResponse(
        total_resumes_analyzed=total_resumes,
        average_job_match_percentage=avg_match,
        latest_ats_score=round(latest_ats, 2),
        resume_improvement_score=round(latest_ats, 2),
        average_learning_progress=avg_learning,
        saved_jobs_count=saved_jobs_count,
        best_matching_jobs=best_jobs,
        most_common_missing_skills=common_missing,
        recent_analysis_history=recent_history,
        learning_status_breakdown=status_breakdown,
    )
