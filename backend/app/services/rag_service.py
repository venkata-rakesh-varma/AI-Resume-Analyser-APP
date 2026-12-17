import glob
import hashlib
import json
import os
import threading
from typing import Optional

import faiss
import numpy as np
import requests
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import Resource
from app.schemas.rag_schema import (
    ChatTurn,
    LearningChatResponse,
    RagReindexResponse,
    RoadmapResponse,
    SourceReference,
)
from app.services.learning_recommender import normalize_skill_for_lookup
from app.services.semantic_matcher import get_embedding_model


class OllamaUnavailableError(RuntimeError):
    """Raised when the local Ollama server cannot be reached or fails."""


_INDEX_LOCK = threading.Lock()
_CACHED_INDEX: Optional[faiss.Index] = None
_CACHED_CHUNKS: list[dict] = []
_CACHED_MANIFEST: Optional[str] = None


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    """Split text into overlapping chunks without breaking mid-word when avoidable."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    step_min = max(1, chunk_size - overlap)
    length = len(cleaned)

    while start < length:
        end = min(length, start + chunk_size)
        if end < length:
            split_at = cleaned.rfind(" ", start + step_min // 2, end)
            if split_at > start:
                end = split_at
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= length:
            break
        start = max(start + 1, end - overlap)

    return chunks


def _parse_markdown_doc(path: str) -> Optional[dict]:
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read().strip()
    if not raw:
        return None

    lines = raw.splitlines()
    title = os.path.splitext(os.path.basename(path))[0]
    skill_name = "General"
    url = None
    body_start = 0

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            body_start = idx + 1
            break
        lower = stripped.lower()
        if lower.startswith("title:"):
            title = stripped.split(":", 1)[1].strip()
        elif lower.startswith("skill:"):
            skill_name = stripped.split(":", 1)[1].strip()
        elif lower.startswith("url:"):
            url = stripped.split(":", 1)[1].strip()
        else:
            body_start = idx
            break

    body = "\n".join(lines[body_start:]).strip()
    if not body:
        body = raw

    return {
        "title": title,
        "skill_name": skill_name,
        "url": url,
        "text": f"{title} ({skill_name})\n{body}",
        "source_type": "documentation",
    }


def load_knowledge_documents(db: Session) -> list[dict]:
    """Load curated learning resources from PostgreSQL and markdown technical guides."""
    settings = get_settings()
    docs: list[dict] = []

    db_resources = db.query(Resource).order_by(Resource.id.asc()).all()
    for res in db_resources:
        desc = (res.description or "").strip()
        content = f"{res.title} for {res.skill_name}. {desc}".strip()
        docs.append(
            {
                "title": res.title,
                "skill_name": res.skill_name,
                "url": res.url,
                "text": content,
                "source_type": "database_resource",
            }
        )

    docs_pattern = os.path.join(settings.docs_dir, "*.md")
    for path in sorted(glob.glob(docs_pattern)):
        parsed = _parse_markdown_doc(path)
        if parsed is not None:
            docs.append(parsed)

    return docs


def _compute_manifest(docs: list[dict], chunk_size: int, overlap: int, model_name: str) -> str:
    payload = {
        "model": model_name,
        "chunk_size": chunk_size,
        "overlap": overlap,
        "docs": docs,
    }
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def build_or_load_index(db: Session, force_rebuild: bool = False) -> tuple[faiss.Index, list[dict], int]:
    """Build or load the persisted FAISS index and chunk metadata."""
    global _CACHED_INDEX, _CACHED_CHUNKS, _CACHED_MANIFEST

    settings = get_settings()
    docs = load_knowledge_documents(db)
    manifest = _compute_manifest(
        docs,
        settings.rag_chunk_size,
        settings.rag_chunk_overlap,
        settings.embedding_model,
    )

    with _INDEX_LOCK:
        if (
            not force_rebuild
            and _CACHED_INDEX is not None
            and _CACHED_MANIFEST == manifest
        ):
            return _CACHED_INDEX, _CACHED_CHUNKS, len(docs)

        os.makedirs(settings.faiss_index_dir, exist_ok=True)
        index_path = os.path.join(settings.faiss_index_dir, "index.faiss")
        chunks_path = os.path.join(settings.faiss_index_dir, "chunks.json")
        manifest_path = os.path.join(settings.faiss_index_dir, "manifest.json")

        if (
            not force_rebuild
            and os.path.exists(index_path)
            and os.path.exists(chunks_path)
            and os.path.exists(manifest_path)
        ):
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    disk_manifest = json.load(f).get("manifest")
                if disk_manifest == manifest:
                    disk_index = faiss.read_index(index_path)
                    with open(chunks_path, "r", encoding="utf-8") as f:
                        disk_chunks = json.load(f)
                    _CACHED_INDEX = disk_index
                    _CACHED_CHUNKS = disk_chunks
                    _CACHED_MANIFEST = manifest
                    return disk_index, disk_chunks, len(docs)
            except Exception:
                pass

        chunks: list[dict] = []
        for doc in docs:
            pieces = chunk_text(
                doc["text"],
                chunk_size=settings.rag_chunk_size,
                overlap=settings.rag_chunk_overlap,
            )
            for idx, piece in enumerate(pieces):
                chunks.append(
                    {
                        "title": doc["title"],
                        "skill_name": doc["skill_name"],
                        "url": doc["url"],
                        "source_type": doc["source_type"],
                        "chunk_index": idx,
                        "text": piece,
                    }
                )

        model = get_embedding_model()
        dim = (
            model.get_embedding_dimension()
            if hasattr(model, "get_embedding_dimension")
            else model.get_sentence_embedding_dimension()
        )
        index = faiss.IndexFlatIP(dim)

        if chunks:
            embeddings = model.encode(
                [c["text"] for c in chunks],
                convert_to_numpy=True,
                normalize_embeddings=True,
            ).astype("float32")
            index.add(embeddings)

        faiss.write_index(index, index_path)
        with open(chunks_path, "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False, indent=2)
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(
                {"manifest": manifest, "documents": len(docs), "chunks": len(chunks)},
                f,
                indent=2,
            )

        _CACHED_INDEX = index
        _CACHED_CHUNKS = chunks
        _CACHED_MANIFEST = manifest
        return index, chunks, len(docs)


def reindex_knowledge_base(db: Session) -> RagReindexResponse:
    """Force rebuild of the FAISS vector store from current DB resources and markdown docs."""
    settings = get_settings()
    _, chunks, docs_count = build_or_load_index(db, force_rebuild=True)
    return RagReindexResponse(
        documents_loaded=docs_count,
        chunks_indexed=len(chunks),
        index_dir=settings.faiss_index_dir,
    )


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    top_k: Optional[int] = None,
    skill_filter: Optional[str] = None,
    min_score: Optional[float] = None,
) -> list[dict]:
    """Search FAISS for chunks matching the query above the minimum similarity score."""
    settings = get_settings()
    k = top_k or settings.rag_top_k
    threshold = settings.rag_min_score if min_score is None else min_score

    index, chunks, _ = build_or_load_index(db)
    if not chunks or index.ntotal == 0:
        return []

    model = get_embedding_model()
    query_vec = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
    ).astype("float32")

    search_k = min(len(chunks), max(k * 4, k) if skill_filter else k)
    scores, indices = index.search(query_vec, search_k)

    normalized_filter = (
        normalize_skill_for_lookup(skill_filter) if skill_filter and skill_filter.strip() else None
    )

    results: list[dict] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(chunks):
            continue
        score_val = float(score)
        if score_val < threshold:
            continue

        chunk = chunks[idx]
        if normalized_filter:
            chunk_skill = normalize_skill_for_lookup(chunk["skill_name"])
            if normalized_filter not in chunk_skill and normalized_filter not in chunk["text"].lower():
                continue

        results.append({**chunk, "score": round(score_val, 4)})
        if len(results) >= k:
            break

    return results


def _call_ollama_chat(messages: list[dict], model_name: str) -> str:
    settings = get_settings()
    try:
        response = requests.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": model_name,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_ctx": settings.ollama_num_ctx,
                    "num_predict": settings.ollama_max_tokens,
                },
            },
            timeout=180,
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"].strip()
    except requests.RequestException as exc:
        raise OllamaUnavailableError(f"Ollama service is unavailable: {exc}") from exc


def _build_sources(chunks: list[dict]) -> list[SourceReference]:
    seen: set[tuple[str, str]] = set()
    sources: list[SourceReference] = []
    for chunk in chunks:
        key = (chunk["title"].strip().lower(), (chunk.get("url") or "").strip().lower())
        if key in seen:
            continue
        seen.add(key)
        excerpt = chunk["text"][:220].strip()
        if len(chunk["text"]) > 220:
            excerpt += "..."
        sources.append(
            SourceReference(
                title=chunk["title"],
                skill_name=chunk["skill_name"],
                url=chunk.get("url"),
                excerpt=excerpt,
                score=chunk["score"],
            )
        )
    return sources


def answer_learning_query(
    db: Session,
    query: str,
    history: Optional[list[ChatTurn]] = None,
    top_k: Optional[int] = None,
    skill_filter: Optional[str] = None,
) -> LearningChatResponse:
    """Answer a user learning question strictly grounded in FAISS-retrieved chunks."""
    settings = get_settings()
    model_name = settings.ollama_chat_model

    chunks = retrieve_relevant_chunks(
        db=db,
        query=query,
        top_k=top_k,
        skill_filter=skill_filter,
    )

    if not chunks:
        return LearningChatResponse(
            query=query,
            answer=(
                "I could not find relevant learning resources or documentation in the knowledge base "
                "for this question. Try asking about topics in our technical catalog (such as Python, "
                "FastAPI, SQL, PostgreSQL, AWS Glue, Apache Spark, Apache Airflow, Docker, Kubernetes, "
                "Machine Learning, React, or Java) so I can provide verified guidance and links."
            ),
            grounded=False,
            sources=[],
            model_used="retrieval-guard",
        )

    context_blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        url_text = chunk.get("url") or "N/A"
        context_blocks.append(
            f"[Source {idx}] Title: {chunk['title']} | Skill: {chunk['skill_name']} | URL: {url_text}\n"
            f"Content: {chunk['text']}"
        )
    context_text = "\n\n".join(context_blocks)

    system_prompt = (
        "You are a grounded technical learning assistant.\n"
        "Strict rules:\n"
        "1. Answer ONLY using facts supported by the RETRIEVED CONTEXT below.\n"
        "2. Do NOT invent or guess URLs, books, courses, tools, or documentation links.\n"
        "3. When referencing a resource, cite only the exact Title and URL from the RETRIEVED CONTEXT.\n"
        "4. If the retrieved context only partially covers the question, clearly state what is covered "
        "and what is not in the provided context."
    )

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if history:
        for turn in history[-4:]:
            messages.append({"role": turn.role, "content": turn.content})

    user_prompt = (
        f"RETRIEVED CONTEXT:\n{context_text}\n\n"
        f"USER QUESTION: {query}\n\n"
        "Provide a clear, practical, structured answer grounded strictly in the retrieved context above."
    )
    messages.append({"role": "user", "content": user_prompt})

    answer = _call_ollama_chat(messages=messages, model_name=model_name)
    sources = _build_sources(chunks)

    return LearningChatResponse(
        query=query,
        answer=answer,
        grounded=True,
        sources=sources,
        model_used=model_name,
    )


def generate_learning_roadmap(
    db: Session,
    skill: str,
    days: int = 30,
    level: str = "beginner",
) -> RoadmapResponse:
    """Generate a personalized multi-day learning roadmap grounded in retrieved resources."""
    settings = get_settings()
    model_name = settings.ollama_chat_model

    query = f"{days}-day {level} learning roadmap prerequisites core topics and practice for {skill}"
    chunks = retrieve_relevant_chunks(
        db=db,
        query=query,
        top_k=max(4, settings.rag_top_k),
        skill_filter=skill,
        min_score=min(0.25, settings.rag_min_score),
    )

    if not chunks:
        chunks = retrieve_relevant_chunks(
            db=db,
            query=query,
            top_k=max(4, settings.rag_top_k),
            skill_filter=None,
            min_score=settings.rag_min_score,
        )
        # Ensure the retrieved chunks actually pertain to the requested skill
        normalized = normalize_skill_for_lookup(skill)
        chunks = [
            c
            for c in chunks
            if normalized in normalize_skill_for_lookup(c["skill_name"])
            or normalized in c["text"].lower()
        ]

    if not chunks:
        return RoadmapResponse(
            skill=skill,
            days=days,
            level=level,
            roadmap=(
                f"No curated learning resources or documentation were found in the knowledge base "
                f"for '{skill}'. Add resources for '{skill}' before generating a grounded roadmap."
            ),
            grounded=False,
            sources=[],
            model_used="retrieval-guard",
        )

    context_blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        url_text = chunk.get("url") or "N/A"
        context_blocks.append(
            f"[Source {idx}] Title: {chunk['title']} | Skill: {chunk['skill_name']} | URL: {url_text}\n"
            f"Content: {chunk['text']}"
        )
    context_text = "\n\n".join(context_blocks)

    messages = [
        {
            "role": "system",
            "content": (
                "You create practical study roadmaps grounded strictly in the RETRIEVED CONTEXT.\n"
                "Do NOT invent external courses, books, or URLs. Cite only exact Titles and URLs "
                "from the RETRIEVED CONTEXT."
            ),
        },
        {
            "role": "user",
            "content": (
                f"RETRIEVED CONTEXT:\n{context_text}\n\n"
                f"Create a structured {days}-day {level} learning roadmap for '{skill}' divided into clear "
                f"day ranges, topics, practice exercises, and reference links from the context."
            ),
        },
    ]

    roadmap_text = _call_ollama_chat(messages=messages, model_name=model_name)
    sources = _build_sources(chunks)

    return RoadmapResponse(
        skill=skill,
        days=days,
        level=level,
        roadmap=roadmap_text,
        grounded=True,
        sources=sources,
        model_used=model_name,
    )
