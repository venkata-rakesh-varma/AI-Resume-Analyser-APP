from functools import lru_cache
import threading
from typing import Optional

import numpy as np
from scipy.optimize import linear_sum_assignment
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings


_CACHE_LOCK = threading.Lock()
_EMBEDDING_CACHE: dict[str, np.ndarray] = {}

EQUIVALENT_SKILL_GROUPS: list[set[str]] = [
    {"python", "py", "python3"},
    {"postgresql", "postgres", "psql"},
    {"javascript", "js", "ecmascript"},
    {"typescript", "ts"},
    {"kubernetes", "k8s"},
    {"scikit-learn", "sklearn"},
    {"apache spark", "spark", "pyspark"},
    {"apache airflow", "airflow"},
    {"node.js", "nodejs", "node"},
    {"react", "reactjs", "react.js"},
    {"express", "expressjs", "express.js"},
    {"amazon s3", "s3", "aws s3"},
    {"amazon redshift", "redshift", "aws redshift"},
    {"aws glue", "glue"},
    {"machine learning", "ml"},
    {"nlp", "natural language processing"},
    {"sql", "structured query language"},
    {"git", "github", "gitlab"},
    {"docker", "docker containers"},
]

_EQUIVALENT_LOOKUP: dict[str, str] = {}
for group in EQUIVALENT_SKILL_GROUPS:
    canonical = sorted(group, key=lambda x: (-len(x), x))[0]
    for alias in group:
        _EQUIVALENT_LOOKUP[alias] = canonical


def canonicalize_skill(skill: str) -> str:
    """Normalize a skill string and map known synonyms to a canonical token."""
    cleaned = " ".join(skill.strip().lower().split())
    return _EQUIVALENT_LOOKUP.get(cleaned, cleaned)


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load and cache the SentenceTransformer model once, preferring local cache."""
    model_name = get_settings().embedding_model
    try:
        return SentenceTransformer(model_name, local_files_only=True)
    except Exception:
        return SentenceTransformer(model_name)


def encode_texts_cached(texts: list[str]) -> np.ndarray:
    """Encode strings into L2-normalized numpy embeddings with an in-memory cache."""
    if not texts:
        return np.empty((0, 0), dtype="float32")

    missing = [t for t in dict.fromkeys(texts) if t not in _EMBEDDING_CACHE]
    if missing:
        model = get_embedding_model()
        vectors = model.encode(
            missing,
            convert_to_numpy=True,
            normalize_embeddings=True,
        ).astype("float32")
        with _CACHE_LOCK:
            for txt, vec in zip(missing, vectors):
                _EMBEDDING_CACHE[txt] = vec

    return np.vstack([_EMBEDDING_CACHE[t] for t in texts])


def text_similarity(text_a: str, text_b: str) -> float:
    """Compute cosine similarity (0..1) between two text passages using cached embeddings."""
    a = text_a.strip()
    b = text_b.strip()
    if not a or not b:
        return 0.0
    vecs = encode_texts_cached([a, b])
    sim = float(np.dot(vecs[0], vecs[1]))
    return max(0.0, min(1.0, sim))


def semantic_similarity(
    resume_skills: list[str],
    required_skills: list[str],
    threshold: Optional[float] = None,
) -> list[dict]:
    """Perform one-to-one skill matching combining exact, equivalent, and semantic similarity.

    Uses optimal bipartite assignment (linear_sum_assignment) so each resume skill
    can satisfy at most one required job skill.
    """
    if not required_skills:
        return []

    unique_resume = [s.strip() for s in dict.fromkeys(resume_skills) if s and s.strip()]
    unique_required = [s.strip() for s in dict.fromkeys(required_skills) if s and s.strip()]

    if not unique_resume:
        return [
            {
                "required_skill": req,
                "resume_skill": None,
                "similarity": 0.0,
                "matched": False,
                "match_type": "none",
            }
            for req in unique_required
        ]

    thresh = get_settings().semantic_threshold if threshold is None else threshold

    req_vecs = encode_texts_cached([r.lower() for r in unique_required])
    res_vecs = encode_texts_cached([r.lower() for r in unique_resume])
    cosine_matrix = np.matmul(req_vecs, res_vecs.T)

    n_req = len(unique_required)
    n_res = len(unique_resume)
    score_matrix = np.zeros((n_req, n_res), dtype="float32")
    type_matrix: list[list[str]] = [["semantic" for _ in range(n_res)] for _ in range(n_req)]

    for i, req in enumerate(unique_required):
        req_low = req.lower()
        req_canon = canonicalize_skill(req_low)
        for j, res in enumerate(unique_resume):
            res_low = res.lower()
            res_canon = canonicalize_skill(res_low)
            if req_low == res_low:
                score_matrix[i, j] = 1.0
                type_matrix[i][j] = "exact"
            elif req_canon == res_canon:
                score_matrix[i, j] = 0.95
                type_matrix[i][j] = "equivalent"
            else:
                cos_val = max(0.0, min(1.0, float(cosine_matrix[i, j])))
                score_matrix[i, j] = cos_val
                type_matrix[i][j] = "semantic"

    # Hungarian algorithm maximizes total assignment score (one-to-one matching)
    row_ind, col_ind = linear_sum_assignment(-score_matrix)
    assigned: dict[int, int] = {int(r): int(c) for r, c in zip(row_ind, col_ind)}

    results: list[dict] = []
    for i, req in enumerate(unique_required):
        if i in assigned:
            j = assigned[i]
            sim = float(score_matrix[i, j])
            is_matched = sim >= thresh
            m_type = type_matrix[i][j] if is_matched else "none"
            results.append(
                {
                    "required_skill": req,
                    "resume_skill": unique_resume[j],
                    "similarity": round(sim, 3),
                    "matched": is_matched,
                    "match_type": m_type,
                }
            )
        else:
            results.append(
                {
                    "required_skill": req,
                    "resume_skill": None,
                    "similarity": 0.0,
                    "matched": False,
                    "match_type": "none",
                }
            )

    return results
