from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.resume_schema import ResumeProfile


class LearningResourceOut(BaseModel):
    """Serialized learning resource from PostgreSQL."""

    id: int
    title: str
    skill_name: str
    url: Optional[str] = None
    description: Optional[str] = None


class DeduplicatedResourceOut(LearningResourceOut):
    """Learning resource deduplicated across multiple requested/missing skills."""

    covers_skills: list[str] = Field(default_factory=list)
    priority_score: float = 0.0


class JobSkillGapItem(BaseModel):
    """Skill gap breakdown for a single recommended job."""

    job_id: int
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    experience_level: Optional[str] = None
    match_percentage: float
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)


class PrioritizedSkillGap(BaseModel):
    """Aggregated missing skill with cross-job frequency, priority, and resources."""

    skill: str
    frequency: int
    job_ids: list[int] = Field(default_factory=list)
    job_titles: list[str] = Field(default_factory=list)
    priority_score: float
    priority_level: str
    has_resources: bool
    resources: list[LearningResourceOut] = Field(default_factory=list)
    note: Optional[str] = None


class SkillGapSummary(BaseModel):
    """High-level summary counts for skill gap analysis."""

    total_jobs_analyzed: int
    total_unique_missing_skills: int
    high_priority_count: int
    medium_priority_count: int
    low_priority_count: int
    resources_found_count: int
    skills_without_resources_count: int


class SkillGapRequest(BaseModel):
    """Request payload for skill gap analysis across recommended or selected jobs."""

    profile: ResumeProfile
    job_ids: Optional[list[int]] = None
    top_n: int = Field(default=5, ge=1, le=50)


class SkillGapResponse(BaseModel):
    """Complete skill gap and learning resource recommendation response."""

    per_job_gaps: list[JobSkillGapItem]
    prioritized_missing_skills: list[PrioritizedSkillGap]
    recommended_resources: list[DeduplicatedResourceOut]
    skills_without_resources: list[str]
    summary: SkillGapSummary


class LearningRecommendRequest(BaseModel):
    """Request payload for personalized learning recommendations."""

    skills: list[str] = Field(default_factory=list)
    profile: Optional[ResumeProfile] = None
    job_ids: Optional[list[int]] = None
    top_n: int = Field(default=5, ge=1, le=50)


class LearningSkillGroup(BaseModel):
    """Resources grouped under a single requested/missing skill."""

    skill: str
    priority_score: float = 0.0
    priority_level: str = "medium"
    has_resources: bool
    resources: list[LearningResourceOut] = Field(default_factory=list)
    note: Optional[str] = None


class LearningRecommendResponse(BaseModel):
    """Personalized learning recommendations response with deduplication."""

    requested_skills: list[str]
    skill_recommendations: list[LearningSkillGroup]
    recommended_resources: list[DeduplicatedResourceOut]
    skills_without_resources: list[str]
    total_unique_resources: int
