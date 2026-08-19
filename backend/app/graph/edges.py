"""Conditional edge logic (Section 15).

After the critic runs, decide where to go:

    PASS   -> finalize (all three dimensions true)
    RETRY  -> rewrite the query and loop, IF retries remain
    REFUSE -> graceful refusal (critic says the info isn't there, OR retries
              are exhausted)

This is the guard that prevents infinite loops.
"""

from __future__ import annotations

from app.config import settings
from app.graph.state import RAGState


def route_after_critic(state: RAGState) -> str:
    """Return the next node name: 'finalize' | 'rewrite' | 'refuse'."""
    critique_result = state.get("critique")

    passed = bool(
        state.get("grounded")
        and state.get("retrieval_relevant")
        and state.get("sufficient_evidence")
    )
    if passed:
        return "finalize"

    # Not passing. Respect the critic's explicit REFUSE, and always respect the
    # retry ceiling.
    max_retries = state.get("max_retries", settings.max_retries)
    retry_count = state.get("retry_count", 0)

    critic_says_refuse = bool(critique_result and critique_result.action == "REFUSE")
    if critic_says_refuse or retry_count >= max_retries:
        return "refuse"

    return "rewrite"
