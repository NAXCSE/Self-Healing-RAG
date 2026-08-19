"""Shared test fixtures.

Tests avoid real external services: the LLM and Qdrant are mocked. No real
GROQ_API_KEY is required unless explicitly running an integration test.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Ensure the backend package is importable when running pytest from anywhere.
_BACKEND = Path(__file__).resolve().parent.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.models.schemas import RetrievedSource  # noqa: E402


@pytest.fixture
def sample_sources() -> list[RetrievedSource]:
    return [
        RetrievedSource(
            document_id="doc1",
            filename="refund_policy.md",
            file_type="md",
            page=None,
            chunk_id="doc1:0",
            text="Damaged products are eligible for a refund within 30 days.",
            score=0.82,
        )
    ]
