
from pydantic import BaseModel, Field
from typing import Optional


class ResumeProfile(BaseModel):

    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

    education: list[str] = Field(default_factory=list)

    technical_skills: list[str] = Field(default_factory=list)

    programming_languages: list[str] = Field(default_factory=list)

    frameworks: list[str] = Field(default_factory=list)

    databases: list[str] = Field(default_factory=list)

    cloud_technologies: list[str] = Field(default_factory=list)

    tools: list[str] = Field(default_factory=list)

    soft_skills: list[str] = Field(default_factory=list)

    certifications: list[str] = Field(default_factory=list)

    projects: list[str] = Field(default_factory=list)

    experience: list[str] = Field(default_factory=list)
