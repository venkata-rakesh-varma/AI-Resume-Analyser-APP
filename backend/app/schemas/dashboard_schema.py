from typing import Optional
from pydantic import BaseModel, Field


class BestMatchingJobItem(BaseModel):
    job_id: int
    title: str
    company: Optional[str] = None
    match_percentage: float


class CommonMissingSkillItem(BaseModel):
    skill: str
    frequency: int
    priority_level: str


class RecentResumeHistoryItem(BaseModel):
    id: int
    filename: Optional[str] = None
    ats_score: Optional[float] = None
    skills_count: int
    created_at: Optional[str] = None


class DashboardAnalyticsResponse(BaseModel):
    total_resumes_analyzed: int
    average_job_match_percentage: float
    latest_ats_score: float
    resume_improvement_score: float
    average_learning_progress: float
    saved_jobs_count: int
    best_matching_jobs: list[BestMatchingJobItem] = Field(default_factory=list)
    most_common_missing_skills: list[CommonMissingSkillItem] = Field(default_factory=list)
    recent_analysis_history: list[RecentResumeHistoryItem] = Field(default_factory=list)
    learning_status_breakdown: dict[str, int] = Field(default_factory=dict)
