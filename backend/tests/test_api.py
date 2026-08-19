"""API-level tests using FastAPI's TestClient (dependencies mocked)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


def _client():
    from app.main import app

    return TestClient(app)


def test_health_endpoint():
    fake_store = MagicMock()
    fake_store.health.return_value = True
    with patch("app.api.routes.get_vector_store", return_value=fake_store):
        resp = _client().get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["qdrant"] == "up"
    assert "model" in body


def test_query_rejects_empty_question():
    resp = _client().post("/query", json={"question": "   "})
    # Pydantic min_length=1 blocks empty; whitespace is caught in-handler.
    assert resp.status_code in (400, 422)


def test_delete_unknown_document_returns_404():
    fake_service = MagicMock()
    fake_service.delete_document.return_value = False
    with patch("app.api.routes.get_ingestion_service", return_value=fake_service):
        resp = _client().delete("/documents/nonexistent")
    assert resp.status_code == 404
