from typing import Optional
from pydantic import BaseModel, Field

from app.schemas.resume_schema import ResumeProfile


class MatchingWeights(BaseModel):
    """Configurable weights for multi-factor job matching."""

    skill: float = Field(default=0.50, ge=0.0, le=1.0)
    semantic: float = Field(default=0.20, ge=0.0, le=1.0)
    description: float = Field(default=0.15, ge=0.0, le=1.0)
    experience: float = Field(default=0.10, ge=0.0, le=1.0)
    location: float = Field(default=0.05, ge=0.0, le=1.0)


class JobRecommendRequest(BaseModel):
    """Advanced job recommendation request with preferences and configurable weights."""

    profile: ResumeProfile
    resume_text: Optional[str] = Field(default=None, max_length=50000)
    preferred_location: Optional[str] = Field(default=None, max_length=100)
    preferred_experience_level: Optional[str] = Field(default=None, max_length=50)
    years_of_experience: Optional[float] = Field(default=None, ge=0.0, le=50.0)
    weights: Optional[MatchingWeights] = None
    top_n: Optional[int] = Field(default=None, ge=1, le=100)
