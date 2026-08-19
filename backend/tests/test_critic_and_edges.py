"""Critic schema validation and edge routing tests (mocked LLM)."""

from __future__ import annotations

from unittest.mock import patch

from app.graph.edges import route_after_critic
from app.models.schemas import CritiqueResult


class _FakeMsg:
    def __init__(self, content: str):
        self.content = content


class _FakeLLM:
    def __init__(self, content: str):
        self._content = content

    def invoke(self, _messages):
        return _FakeMsg(self._content)


def test_critic_parses_clean_json(sample_sources):
    payload = (
        '{"grounded": true, "retrieval_relevant": true, '
        '"sufficient_evidence": true, "confidence": 0.9, '
        '"unsupported_claims": [], "missing_information": [], '
        '"reason": "ok", "action": "PASS"}'
    )
    with patch("app.llm.critic.get_llm", return_value=_FakeLLM(payload)):
        from app.llm.critic import critique

        result = critique("q", "a", sample_sources)
    assert isinstance(result, CritiqueResult)
    assert result.grounded and result.action == "PASS"


def test_critic_parses_fenced_json(sample_sources):
    payload = (
        "```json\n"
        '{"grounded": false, "retrieval_relevant": true, '
        '"sufficient_evidence": false, "confidence": 0.4, '
        '"unsupported_claims": ["x"], "missing_information": ["y"], '
        '"reason": "incomplete", "action": "RETRY"}\n```'
    )
    with patch("app.llm.critic.get_llm", return_value=_FakeLLM(payload)):
        from app.llm.critic import critique

        result = critique("q", "a", sample_sources)
    assert not result.grounded
    assert result.action == "RETRY"


def test_critic_unparseable_falls_back_to_retry(sample_sources):
    with patch("app.llm.critic.get_llm", return_value=_FakeLLM("not json at all")):
        from app.llm.critic import critique

        result = critique("q", "a", sample_sources)
    assert result.action == "RETRY"
    assert result.grounded is False


def test_route_pass():
    state = {
        "grounded": True,
        "retrieval_relevant": True,
        "sufficient_evidence": True,
        "retry_count": 0,
        "max_retries": 2,
    }
    assert route_after_critic(state) == "finalize"


def test_route_retry_when_budget_remains():
    state = {
        "grounded": False,
        "retrieval_relevant": True,
        "sufficient_evidence": False,
        "retry_count": 0,
        "max_retries": 2,
        "critique": CritiqueResult(
            grounded=False,
            retrieval_relevant=True,
            sufficient_evidence=False,
            confidence=0.3,
            action="RETRY",
        ),
    }
    assert route_after_critic(state) == "rewrite"


def test_route_refuse_when_budget_exhausted():
    state = {
        "grounded": False,
        "retrieval_relevant": True,
        "sufficient_evidence": False,
        "retry_count": 2,
        "max_retries": 2,
        "critique": CritiqueResult(
            grounded=False,
            retrieval_relevant=True,
            sufficient_evidence=False,
            confidence=0.3,
            action="RETRY",
        ),
    }
    assert route_after_critic(state) == "refuse"


def test_route_refuse_when_critic_says_refuse():
    state = {
        "grounded": False,
        "retrieval_relevant": False,
        "sufficient_evidence": False,
        "retry_count": 0,
        "max_retries": 2,
        "critique": CritiqueResult(
            grounded=False,
            retrieval_relevant=False,
            sufficient_evidence=False,
            confidence=0.1,
            action="REFUSE",
        ),
    }
    assert route_after_critic(state) == "refuse"
