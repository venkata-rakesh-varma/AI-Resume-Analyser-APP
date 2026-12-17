import os
from functools import lru_cache
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


def _default_base_dir() -> str:
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    app_name: str = os.getenv("APP_NAME", "AI Resume Analyzer")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:root@localhost:5432/resume_analyzer",
    )
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_extract_model: str = os.getenv("OLLAMA_EXTRACT_MODEL", "phi3:latest")
    ollama_chat_model: str = os.getenv("OLLAMA_CHAT_MODEL", "phi3:latest")
    ollama_fast_model: str = os.getenv("OLLAMA_FAST_MODEL", "qwen3:0.6b")
    ollama_num_ctx: int = int(os.getenv("OLLAMA_NUM_CTX", "2048"))
    ollama_max_tokens: int = int(os.getenv("OLLAMA_MAX_TOKENS", "450"))
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    semantic_threshold: float = float(os.getenv("SEMANTIC_THRESHOLD", "0.70"))
    match_weight_skill: float = float(os.getenv("MATCH_WEIGHT_SKILL", "0.50"))
    match_weight_semantic: float = float(os.getenv("MATCH_WEIGHT_SEMANTIC", "0.20"))
    match_weight_description: float = float(os.getenv("MATCH_WEIGHT_DESCRIPTION", "0.15"))
    match_weight_experience: float = float(os.getenv("MATCH_WEIGHT_EXPERIENCE", "0.10"))
    match_weight_location: float = float(os.getenv("MATCH_WEIGHT_LOCATION", "0.05"))
    rag_min_score: float = float(os.getenv("RAG_MIN_SCORE", "0.30"))
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "4"))
    rag_chunk_size: int = int(os.getenv("RAG_CHUNK_SIZE", "500"))
    rag_chunk_overlap: int = int(os.getenv("RAG_CHUNK_OVERLAP", "80"))
    docs_dir: str = os.getenv(
        "LEARNING_DOCS_DIR",
        os.path.join(_default_base_dir(), "datasets", "learning_docs"),
    )
    faiss_index_dir: str = os.getenv(
        "FAISS_INDEX_DIR",
        os.path.join(_default_base_dir(), "ml", "faiss_index"),
    )
    upload_dir: str = os.getenv("UPLOAD_DIR", "uploads")
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")
    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY",
        "dev-only-change-this-secret-key-before-production-32bytes",
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    refresh_token_expire_days: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    rate_limit_enabled: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
