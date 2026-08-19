"""Critique Agent.

A dedicated LLM node that evaluates a generated answer on groundedness,
retrieval relevance, and evidence sufficiency, returning a *validated*
structured :class:`CritiqueResult`.

Robustness: reasoning models can wrap JSON in prose or code fences. We extract
the first JSON object, validate it with Pydantic, and derive a consistent
``action``. If the model returns something unparseable, we fall back to a safe
RETRY verdict rather than crashing (Section 33: invalid structured response).
"""

from __future__ import annotations

import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.prompts import CRITIC_SYSTEM, CRITIC_USER, format_context
from app.llm.provider import get_llm
from app.models.schemas import CritiqueResult, RetrievedSource

_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


def _match_text(text: str) -> str | None:
    """Return the first embedded JSON-object substring, if any."""
    m = _JSON_OBJECT.search(text)
    return m.group(0) if m else None


def _derive_action(result_fields: dict) -> str:
    """Coerce/validate the action, deriving it from flags if absent/invalid."""
    action = str(result_fields.get("action", "")).upper()
    if action in {"PASS", "RETRY", "REFUSE"}:
        return action
    # Derive from the boolean flags if the model omitted a valid action.
    if (
        result_fields.get("grounded")
        and result_fields.get("retrieval_relevant")
        and result_fields.get("sufficient_evidence")
    ):
        return "PASS"
    return "RETRY"


def critique(
    question: str, answer: str, sources: list[RetrievedSource]
) -> CritiqueResult:
    """Evaluate ``answer`` against ``sources`` and return a validated result."""
    context = format_context(sources)
    llm = get_llm()
    messages = [
        SystemMessage(content=CRITIC_SYSTEM),
        HumanMessage(
            content=CRITIC_USER.format(
                question=question, context=context, answer=answer
            )
        ),
    ]
    raw = (llm.invoke(messages).content or "").strip()

    # Extract JSON (direct, fenced, or embedded).
    data: dict | None = None
    stripped = raw
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[a-zA-Z]*\n?", "", stripped)
        stripped = re.sub(r"\n?```$", "", stripped).strip()
    try:
        parsed = json.loads(stripped)
        data = parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        embedded = _match_text(stripped)
        if embedded:
            try:
                parsed = json.loads(embedded)
                data = parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                data = None

    if data is None:
        # Unparseable critic output -> safe fallback: allow a retry.
        return CritiqueResult(
            grounded=False,
            retrieval_relevant=False,
            sufficient_evidence=False,
            confidence=0.0,
            unsupported_claims=[],
            missing_information=[],
            reason="Critic returned an unparseable response.",
            action="RETRY",
        )

    data["action"] = _derive_action(data)
    try:
        return CritiqueResult.model_validate(data)
    except Exception:
        # Schema mismatch -> coerce a conservative result from what we have.
        return CritiqueResult(
            grounded=bool(data.get("grounded", False)),
            retrieval_relevant=bool(data.get("retrieval_relevant", False)),
            sufficient_evidence=bool(data.get("sufficient_evidence", False)),
            confidence=float(data.get("confidence", 0.0) or 0.0),
            unsupported_claims=list(data.get("unsupported_claims", []) or []),
            missing_information=list(data.get("missing_information", []) or []),
            reason=str(data.get("reason", "") or ""),
            action=data.get("action", "RETRY"),
        )
