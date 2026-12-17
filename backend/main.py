import logging
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import requests
from sqlalchemy import text

from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.core.rate_limit import RateLimitMiddleware
from app.database.connection import engine
from app.routes.auth import router as auth_router
from app.routes.dashboard import router as dashboard_router
from app.routes.jobs import router as jobs_router
from app.routes.learning import router as learning_router
from app.routes.resume import router as resume_router

settings = get_settings()
setup_logging(settings.log_level)
logger = logging.getLogger("ai_resume_analyzer")

app = FastAPI(
    title=settings.app_name,
    description="AI-powered resume analysis and job recommendation API",
    version=settings.app_version,
)

raw_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=raw_origins or ["*"],
    allow_credentials="*" not in (raw_origins or ["*"]),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s -> %s (%.1f ms)",
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred."},
    )


app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])
app.include_router(resume_router, prefix="/resume", tags=["Resume"])
app.include_router(jobs_router, prefix="/jobs", tags=["Jobs"])
app.include_router(learning_router, prefix="/learning", tags=["Learning"])

OLLAMA_URL = settings.ollama_url
MODEL = settings.ollama_extract_model


class ChatRequest(BaseModel):
    prompt: str


@app.get("/")
def home():
    return {"message": "AI Resume Analyzer API is running"}


@app.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception:
        logger.exception("Database health check failed")
        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable",
        )


@app.get("/ollama/status")
def ollama_status():
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        response.raise_for_status()
        return {
            "status": "connected",
            "models": [model["name"] for model in response.json()["models"]],
        }
    except requests.RequestException:
        raise HTTPException(status_code=503, detail="Ollama is not available")


@app.post("/ollama/test")
def test_ollama(data: ChatRequest):
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": MODEL,
                "messages": [{"role": "user", "content": data.prompt}],
                "stream": False,
            },
            timeout=180,
        )
        response.raise_for_status()
        result = response.json()
        return {
            "model": MODEL,
            "response": result["message"]["content"],
        }
    except requests.RequestException as e:
        raise HTTPException(status_code=500, detail=str(e))
