"""Query rewriter.

When the critic returns RETRY, this node produces an improved search query
using the original question, the previous query, and what the critic found
missing — driving the self-healing retrieval loop.
"""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.prompts import REWRITER_SYSTEM, REWRITER_USER
from app.llm.provider import get_llm


def rewrite_query(
    question: str,
    previous_query: str,
    reason: str,
    missing_information: list[str],
) -> str:
    """Return an improved retrieval query. Falls back to the question on failure."""
    missing = "; ".join(missing_information) if missing_information else "(none stated)"
    llm = get_llm()
    messages = [
        SystemMessage(content=REWRITER_SYSTEM),
        HumanMessage(
            content=REWRITER_USER.format(
                question=question,
                previous_query=previous_query,
                reason=reason or "(none)",
                missing=missing,
            )
        ),
    ]
    improved = (llm.invoke(messages).content or "").strip()
    # Guard against an empty or degenerate rewrite.
    return improved if improved else question
