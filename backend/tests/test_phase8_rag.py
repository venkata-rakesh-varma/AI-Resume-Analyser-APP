import os
from unittest.mock import patch

import requests
from fastapi.testclient import TestClient

from main import app
from app.database.connection import SessionLocal
from app.services.rag_service import chunk_text, retrieve_relevant_chunks


client = TestClient(app)


def test_chunk_text_splits_with_overlap():
    sample = " ".join(f"word{i}" for i in range(180))
    chunks = chunk_text(sample, chunk_size=120, overlap=25)
    assert len(chunks) > 1
    assert all(len(c) <= 120 for c in chunks)


def test_rag_reindex_and_faiss_persistence():
    resp = client.post("/learning/rag/reindex")
    assert resp.status_code == 200
    data = resp.json()
    assert data["documents_loaded"] >= 30
    assert data["chunks_indexed"] >= data["documents_loaded"]
    assert os.path.exists(os.path.join(data["index_dir"], "index.faiss"))
    assert os.path.exists(os.path.join(data["index_dir"], "chunks.json"))


def test_faiss_retrieval_covers_key_queries():
    db = SessionLocal()
    try:
        queries = [
            ("How do I learn AWS Glue?", "aws glue"),
            ("What should I study before learning Apache Spark?", "apache spark"),
            ("Create a 30-day Python learning roadmap.", "python"),
            ("Explain Docker with practical examples.", "docker"),
        ]
        for query, expected_skill in queries:
            chunks = retrieve_relevant_chunks(db, query, top_k=3)
            assert len(chunks) > 0, f"No chunks retrieved for: {query}"
            skills = [c["skill_name"].lower() for c in chunks]
            assert any(expected_skill in s for s in skills), (
                f"Expected '{expected_skill}' in {skills} for query '{query}'"
            )
    finally:
        db.close()


def test_rag_out_of_domain_query_does_not_hallucinate():
    with patch("app.services.rag_service._call_ollama_chat") as mock_llm:
        resp = client.post(
            "/learning/chat",
            json={"query": "How do I bake a French chocolate souffle at home?"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["grounded"] is False
        assert body["sources"] == []
        assert body["model_used"] == "retrieval-guard"
        mock_llm.assert_not_called()


def test_rag_ollama_unavailable_returns_503():
    with patch(
        "app.services.rag_service.requests.post",
        side_effect=requests.ConnectionError("connection refused"),
    ):
        resp = client.post(
            "/learning/chat",
            json={"query": "Explain Docker with practical examples."},
        )
        assert resp.status_code == 503


def test_rag_chat_and_roadmap_live_ollama():
    chat_resp = client.post(
        "/learning/chat",
        json={"query": "What should I study before learning Apache Spark?"},
    )
    assert chat_resp.status_code == 200
    chat_data = chat_resp.json()
    assert chat_data["grounded"] is True
    assert len(chat_data["sources"]) >= 1
    assert any(s.get("url") for s in chat_data["sources"])
    assert len(chat_data["answer"]) > 30

    roadmap_resp = client.get(
        "/learning/roadmap",
        params={"skill": "Python", "days": 30, "level": "beginner"},
    )
    assert roadmap_resp.status_code == 200
    roadmap_data = roadmap_resp.json()
    assert roadmap_data["grounded"] is True
    assert roadmap_data["days"] == 30
    assert len(roadmap_data["sources"]) >= 1
    assert len(roadmap_data["roadmap"]) > 50


def test_roadmap_unknown_skill_returns_grounded_false():
    resp = client.get(
        "/learning/roadmap",
        params={"skill": "Underwater Basket Weaving", "days": 14},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["grounded"] is False
    assert data["sources"] == []
