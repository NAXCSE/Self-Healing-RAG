"""End-to-end graph tests with mocked retrieval and LLM nodes.

We patch the node-level helpers so no network, no Qdrant, and no API key are
needed. This exercises the real LangGraph wiring: node order, the conditional
edge, the rewrite->retrieve cycle, the retry ceiling, and refusal.
"""

from __future__ import annotations

from unittest.mock import patch

from app.models.schemas import CritiqueResult, RetrievedSource

SOURCES = [
    RetrievedSource(
        document_id="d1",
        filename="policy.md",
        file_type="md",
        page=None,
        chunk_id="d1:0",
        text="Refunds within 14 days; damaged products within 30 days.",
        score=0.8,
    )
]


def _pass_critique():
    return CritiqueResult(
        grounded=True,
        retrieval_relevant=True,
        sufficient_evidence=True,
        confidence=0.95,
        action="PASS",
    )


def _fail_critique(action="RETRY"):
    return CritiqueResult(
        grounded=False,
        retrieval_relevant=True,
        sufficient_evidence=False,
        confidence=0.3,
        missing_information=["damaged product refund period"],
        reason="incomplete",
        action=action,
    )


def _run():
    from app.graph.workflow import build_graph

    graph = build_graph()  # fresh (uncached) graph
    return graph


def test_success_path_first_try():
    with patch("app.graph.nodes.get_retriever") as gr, patch(
        "app.graph.nodes.generate_answer", return_value="Refunds within 14 days."
    ), patch("app.graph.nodes.run_critique", return_value=_pass_critique()):
        gr.return_value.retrieve.return_value = SOURCES
        final = _run().invoke(
            {"question": "refund period?", "max_retries": 2, "retry_count": 0, "trace": []}
        )
    assert final["status"] == "answered"
    assert final["grounded"] is True
    assert final["retry_count"] == 0
    steps = [t["step"] for t in final["trace"]]
    assert "final_answer" in steps
    assert "refusal" not in steps


def test_self_heal_retry_then_pass():
    # First critique fails, second passes -> one rewrite cycle.
    critiques = [_fail_critique(), _pass_critique()]

    def critique_side_effect(*_args, **_kwargs):
        return critiques.pop(0)

    with patch("app.graph.nodes.get_retriever") as gr, patch(
        "app.graph.nodes.generate_answer", return_value="answer"
    ), patch("app.graph.nodes.run_critique", side_effect=critique_side_effect), patch(
        "app.graph.nodes.rewrite_query", return_value="damaged product refund 30 days"
    ):
        gr.return_value.retrieve.return_value = SOURCES
        final = _run().invoke(
            {"question": "damaged refund?", "max_retries": 2, "retry_count": 0, "trace": []}
        )
    assert final["status"] == "answered"
    assert final["retry_count"] == 1
    steps = [t["step"] for t in final["trace"]]
    assert "query_rewrite" in steps
    assert steps.count("retrieval") == 2  # retried retrieval
    assert steps[-1] == "final_answer"


def test_retry_limit_then_refuse():
    # Always fails -> exhaust retries -> graceful refusal.
    with patch("app.graph.nodes.get_retriever") as gr, patch(
        "app.graph.nodes.generate_answer", return_value="answer"
    ), patch("app.graph.nodes.run_critique", return_value=_fail_critique()), patch(
        "app.graph.nodes.rewrite_query", return_value="rewritten"
    ):
        gr.return_value.retrieve.return_value = SOURCES
        final = _run().invoke(
            {"question": "unanswerable?", "max_retries": 2, "retry_count": 0, "trace": []}
        )
    assert final["status"] == "insufficient_evidence"
    assert final["grounded"] is False
    assert final["retry_count"] == 2  # hit the ceiling
    steps = [t["step"] for t in final["trace"]]
    assert "refusal" in steps
    assert "insufficient information" in final["answer"].lower() or "could not find" in final["answer"].lower()


def test_immediate_refuse_from_critic():
    with patch("app.graph.nodes.get_retriever") as gr, patch(
        "app.graph.nodes.generate_answer", return_value="answer"
    ), patch("app.graph.nodes.run_critique", return_value=_fail_critique(action="REFUSE")):
        gr.return_value.retrieve.return_value = []
        final = _run().invoke(
            {"question": "not in docs?", "max_retries": 2, "retry_count": 0, "trace": []}
        )
    assert final["status"] == "insufficient_evidence"
    assert final["retry_count"] == 0  # refused without spending retries
