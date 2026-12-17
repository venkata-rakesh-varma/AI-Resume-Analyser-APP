from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.resume_schema import ResumeProfile


class AtsScoreRequest(BaseModel):
    """Request payload for ATS compatibility and keyword analysis."""

    resume_text: str = Field(min_length=50, max_length=50000)
    profile: Optional[ResumeProfile] = None
    job_id: Optional[int] = None
    job_description: Optional[str] = Field(default=None, max_length=20000)


class AtsSubScores(BaseModel):
    """Detailed ATS scoring breakdown."""

    section_completeness: float
    contact_info: float
    formatting: float
    impact_metrics: float
    keyword_alignment: float


class WeakDescriptionItem(BaseModel):
    """Identified weak project or experience bullet with improvement guidance."""

    section: str
    original: str
    issue: str
    suggestion: str


class AtsScoreResponse(BaseModel):
    """ATS evaluation report for a resume."""

    ats_score: float
    quality_rating: str
    sub_scores: AtsSubScores
    detected_sections: list[str] = Field(default_factory=list)
    missing_sections: list[str] = Field(default_factory=list)
    formatting_issues: list[str] = Field(default_factory=list)
    missing_technical_skills: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)
    recommended_keywords: list[str] = Field(default_factory=list)
    weak_descriptions: list[WeakDescriptionItem] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)


class ResumeImproveRequest(BaseModel):
    """Request payload for AI-powered resume improvement."""

    resume_text: str = Field(min_length=50, max_length=50000)
    profile: Optional[ResumeProfile] = None
    job_id: Optional[int] = None
    job_description: Optional[str] = Field(default=None, max_length=20000)


class RewrittenItem(BaseModel):
    """Original vs improved project or experience entry."""

    original: str
    improved: str
    rationale: str


class ResumeImproveAIOutput(BaseModel):
    """Structured JSON schema expected from Ollama for truthful resume rewriting."""

    professional_summary: str
    improved_projects: list[RewrittenItem] = Field(default_factory=list)
    improved_experience: list[RewrittenItem] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)


class ResumeImproveResponse(BaseModel):
    """Complete resume quality, ATS, and AI rewrite report."""

    overall_quality_score: float
    ats_report: AtsScoreResponse
    professional_summary: str
    improved_projects: list[RewrittenItem] = Field(default_factory=list)
    improved_experience: list[RewrittenItem] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    grounding_notice: str
    model_used: str
