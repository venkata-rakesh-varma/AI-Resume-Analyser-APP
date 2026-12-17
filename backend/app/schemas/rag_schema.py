from typing import Literal, Optional
from pydantic import BaseModel, Field


class ChatTurn(BaseModel):
    """Single conversational message in chat history."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class LearningChatRequest(BaseModel):
    """Request body for the RAG-based learning assistant."""

    query: str = Field(min_length=2, max_length=2000)
    history: list[ChatTurn] = Field(default_factory=list)
    top_k: Optional[int] = Field(default=None, ge=1, le=10)
    skill_filter: Optional[str] = None


class SourceReference(BaseModel):
    """Verified source chunk retrieved from FAISS."""

    title: str
    skill_name: str
    url: Optional[str] = None
    excerpt: str
    score: float


class LearningChatResponse(BaseModel):
    """Grounded response returned by the RAG learning assistant."""

    query: str
    answer: str
    grounded: bool
    sources: list[SourceReference] = Field(default_factory=list)
    model_used: str


class RoadmapResponse(BaseModel):
    """Personalized learning roadmap grounded in retrieved documentation."""

    skill: str
    days: int
    level: str
    roadmap: str
    grounded: bool
    sources: list[SourceReference] = Field(default_factory=list)
    model_used: str


class RagReindexResponse(BaseModel):
    """Summary of FAISS RAG index build."""

    documents_loaded: int
    chunks_indexed: int
    index_dir: str
