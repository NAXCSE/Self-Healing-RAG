"""Answer generator.

Produces an answer grounded strictly in the retrieved context, per the rules in
GENERATOR_SYSTEM. Provider-agnostic: it uses whatever chat model
``get_llm()`` returns.
"""

from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm.prompts import GENERATOR_SYSTEM, GENERATOR_USER, format_context
from app.llm.provider import get_llm
from app.models.schemas import RetrievedSource


def generate_answer(question: str, sources: list[RetrievedSource]) -> str:
    """Generate a grounded answer for ``question`` from ``sources``."""
    context = format_context(sources)
    llm = get_llm()
    messages = [
        SystemMessage(content=GENERATOR_SYSTEM),
        HumanMessage(content=GENERATOR_USER.format(question=question, context=context)),
    ]
    response = llm.invoke(messages)
    return (response.content or "").strip()
