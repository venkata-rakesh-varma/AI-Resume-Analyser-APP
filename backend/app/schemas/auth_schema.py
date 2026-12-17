from datetime import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class UserRegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    preferred_location: Optional[str] = Field(default=None, max_length=100)
    experience_level: Optional[str] = Field(default=None, max_length=50)
    years_of_experience: Optional[float] = Field(default=None, ge=0.0, le=50.0)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError("Invalid email address format")
        return cleaned


class UserLoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class UserProfileOut(BaseModel):
    id: int
    email: str
    full_name: str
    preferred_location: Optional[str] = None
    experience_level: Optional[str] = None
    years_of_experience: Optional[float] = None
    is_active: bool
    created_at: datetime


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_location: Optional[str] = Field(default=None, max_length=100)
    experience_level: Optional[str] = Field(default=None, max_length=50)
    years_of_experience: Optional[float] = Field(default=None, ge=0.0, le=50.0)


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfileOut


class SavedJobCreate(BaseModel):
    job_id: int
    notes: Optional[str] = Field(default=None, max_length=1000)


class SavedJobOut(BaseModel):
    id: int
    job_id: int
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    experience_level: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    notes: Optional[str] = None
    saved_at: datetime


class LearningProgressUpsert(BaseModel):
    skill_name: str = Field(min_length=1, max_length=100)
    resource_id: Optional[int] = None
    status: Literal["not_started", "in_progress", "completed"] = "in_progress"
    progress_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    notes: Optional[str] = Field(default=None, max_length=1000)


class LearningProgressOut(BaseModel):
    id: int
    skill_name: str
    resource_id: Optional[int] = None
    resource_title: Optional[str] = None
    resource_url: Optional[str] = None
    status: str
    progress_percent: float
    notes: Optional[str] = None
    updated_at: datetime
