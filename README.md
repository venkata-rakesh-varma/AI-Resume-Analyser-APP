# AI Resume Analyzer & Intelligent Job Recommendation System

An end-to-end AI-powered Resume Analyzer, Semantic & Multi-Factor Job Recommendation Engine, Skill Gap Analyzer, Grounded RAG Learning Assistant, and Cross-Platform Flutter Application backed by FastAPI, PostgreSQL, Ollama, Sentence Transformers, and FAISS.

---

## Architecture Overview

```text
AI-Resume-Analyzer/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py           # Environment-driven Pydantic settings
│   │   │   ├── logging_config.py   # Structured logging configuration
│   │   │   ├── rate_limit.py       # Sliding-window per-IP rate limiting
│   │   │   └── security.py         # Bcrypt password hashing & JWT access/refresh auth
│   │   ├── database/
│   │   │   └── connection.py       # SQLAlchemy engine, pooling, and session dependency
│   │   ├── models/models.py        # User, RefreshToken, Job, Skill, Resume, Resource, SavedJob, LearningProgress
│   │   ├── schemas/                # Pydantic request/response contracts
│   │   ├── routes/
│   │   │   ├── auth.py             # /auth/*
│   │   │   ├── dashboard.py        # /dashboard/*
│   │   │   ├── jobs.py             # /jobs/*
│   │   │   ├── learning.py         # /learning/*
│   │   │   └── resume.py           # /resume/*
│   │   └── services/
│   │       ├── dashboard_service.py
│   │       ├── job_matcher.py      # Weighted multi-factor matching & explanations
│   │       ├── learning_recommender.py
│   │       ├── pdf_parser.py       # PyMuPDF & python-docx text extraction
│   │       ├── rag_service.py      # Chunking, FAISS IndexFlatIP, grounded Ollama chat & roadmaps
│   │       ├── resume_improver.py  # Deterministic ATS scoring & truthful Ollama rewriting
│   │       ├── semantic_matcher.py # Cached all-MiniLM-L6-v2 + Hungarian 1-to-1 matching
│   │       ├── skill_extractor.py  # Structured ResumeProfile extraction via Ollama
│   │       └── skill_gap.py        # Cross-job gap prioritization
│   ├── migrations/                 # Alembic database migrations
│   ├── tests/                      # Pytest unit & API integration tests
│   ├── Dockerfile
│   ├── .env.example
│   ├── init_db.py
│   ├── main.py
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── seed_jobs.py
│   └── seed_resources.py
├── datasets/
│   ├── jobs.csv
│   ├── resources.csv
│   └── learning_docs/              # Curated markdown technical guides for RAG
├── frontend/
│   ├── lib/
│   │   ├── core/                   # ApiConfig, AppTheme, SecureTokenStore
│   │   ├── models/                 # Dart data models
│   │   ├── providers/              # ChangeNotifier state providers
│   │   ├── services/               # ApiClient (with JWT auto-refresh) & feature services
│   │   ├── widgets/                # Reusable UI cards, skill chips, fl_chart visualizations
│   │   ├── screens/                # 14 screens (Splash, Auth, Dashboard, Resume, Jobs, Gaps, Learning, RAG Chat, History, Profile)
│   │   └── main.dart
│   ├── test/widget_test.dart
│   └── pubspec.yaml
├── ml/faiss_index/                 # Persisted FAISS index & chunk metadata
├── docker-compose.yml
├── PROJECT_PROGRESS.md
└── README.md
```

---

## Resource Optimization (16 GB RAM Friendly)

- Single cached `SentenceTransformer("all-MiniLM-L6-v2")` loaded with `local_files_only=True` first and reused across semantic job matching and FAISS RAG indexing.
- In-memory embedding cache (`_EMBEDDING_CACHE`) plus persisted FAISS index (`ml/faiss_index/`) with SHA-256 manifest checking.
- Configurable Ollama models (`OLLAMA_EXTRACT_MODEL=phi3:latest`, `OLLAMA_CHAT_MODEL=phi3:latest`, `OLLAMA_FAST_MODEL=qwen3:0.6b`) with bounded `OLLAMA_NUM_CTX=2048` and `OLLAMA_MAX_TOKENS=450`.
- Single-worker Uvicorn production setting to avoid duplicating ML models in memory.

---

## Backend Installation & Setup

### 1. Prerequisites
- Python 3.13+
- PostgreSQL 15+
- Ollama running locally with `phi3:latest` and `qwen3:0.6b`:
  ```powershell
  ollama pull phi3:latest
  ollama pull qwen3:0.6b
  ```

### 2. Virtual Environment & Dependencies
```powershell
cd e:\AI-Resume-Analyzer\backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `backend/.env.example` to `backend/.env` and set strong values for `DATABASE_URL` and `JWT_SECRET_KEY`.

### 4. Database Migrations & Seeding
```powershell
cd e:\AI-Resume-Analyzer\backend
.\venv\Scripts\alembic.exe upgrade head
.\venv\Scripts\python.exe seed_jobs.py
.\venv\Scripts\python.exe seed_resources.py
```

### 5. Run the Backend Server
```powershell
cd e:\AI-Resume-Analyzer\backend
.\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger UI is available at `http://localhost:8000/docs`.

---

## API Endpoints Summary

### System & Health
- `GET /` — API status message
- `GET /health` — Database connectivity health check
- `GET /ollama/status` — Ollama connectivity and available models

### Authentication (`/auth`)
- `POST /auth/register` — Register user, hash password (bcrypt), return access + refresh JWT tokens
- `POST /auth/login` — Authenticate and issue JWT tokens
- `POST /auth/refresh` — Rotate refresh token for a fresh token pair
- `POST /auth/logout` — Revoke active refresh token(s)
- `GET /auth/me` / `PUT /auth/me` — Read and update user profile preferences

### Resume (`/resume`)
- `POST /resume/upload` — Upload PDF/DOCX (magic-byte + 10 MB size checks, SHA-256 duplicate detection) and extract text
- `POST /resume/analyze` — Extract structured `ResumeProfile` via Ollama and persist to history when authenticated
- `POST /resume/analyze-async` & `GET /resume/tasks/{task_id}` — Background resume analysis task API
- `POST /resume/ats-score` — Deterministic ATS formatting, section, metric, and job keyword audit
- `POST /resume/improve` — Truthful AI-powered summary and bullet improvements via Ollama
- `GET /resume/history`, `GET /resume/{resume_id}`, `DELETE /resume/{resume_id}` — Manage saved resume history

### Jobs & Skill Gaps (`/jobs`)
- `GET /jobs/` & `GET /jobs/{job_id}` — Browse jobs
- `POST /jobs/recommend` — One-to-one skill + equivalent + semantic + description + experience + location weighted ranking with explanations
- `POST /jobs/skill-gap` — Cross-job prioritized skill gaps with deduplicated PostgreSQL learning resources
- `GET /jobs/saved`, `POST /jobs/saved`, `DELETE /jobs/saved/{job_id}` — User job bookmarks

### Learning, RAG & Progress (`/learning`)
- `GET /learning/resources` — List curated PostgreSQL learning resources (optional `?skill=`)
- `POST /learning/recommend` — Personalized, deduplicated learning recommendations
- `POST /learning/chat` — Retrieval-augmented (FAISS + Ollama) grounded technical Q&A with verified source URLs
- `GET /learning/roadmap` — Grounded study roadmap generator (`?skill=Python&days=30&level=beginner`)
- `POST /learning/rag/reindex` — Rebuild FAISS index from PostgreSQL and `datasets/learning_docs/`
- `GET /learning/progress`, `POST /learning/progress`, `DELETE /learning/progress/{progress_id}` — User learning progress tracker

### Dashboard (`/dashboard`)
- `GET /dashboard/analytics` — Aggregated user metrics: resume count, average job match, ATS score, top jobs, common missing skills, learning progress, and recent history

---

## Flutter Frontend Setup & Build

### 1. Run Locally
```powershell
cd e:\AI-Resume-Analyzer\frontend
flutter pub get
flutter run --dart-define=API_BASE_URL=http://127.0.0.1:8000
```
For Android Emulator against host backend:
```powershell
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

### 2. Android Release Build
```powershell
cd e:\AI-Resume-Analyzer\frontend
flutter build apk --release --dart-define=API_BASE_URL=https://your-api-domain.com
```

---

## Testing Instructions

### Backend Tests (`pytest`)
```powershell
cd e:\AI-Resume-Analyzer\backend
# Fast unit & API integration suite (excludes live Ollama generation test)
.\venv\Scripts\python.exe -m pytest -k "not live_ollama" -v

# Full suite including live Ollama RAG chat & roadmap generation
.\venv\Scripts\python.exe -m pytest -v
```

### Flutter Analysis & Widget Tests
```powershell
cd e:\AI-Resume-Analyzer\frontend
flutter analyze
flutter test
```

---

## Docker Deployment

```powershell
cd e:\AI-Resume-Analyzer
docker compose up -d --build
```
After containers are healthy, seed the initial jobs and learning resources inside the backend container:
```powershell
docker compose exec backend python seed_jobs.py
docker compose exec backend python seed_resources.py
```
