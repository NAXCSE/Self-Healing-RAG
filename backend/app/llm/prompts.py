"""Prompt templates for the LLM nodes.

Kept together so the grounding rules (Section 12) and critique rubric
(Section 13) are auditable in one place.
"""

from __future__ import annotations

from app.models.schemas import RetrievedSource

# --- Generator --------------------------------------------------------------

GENERATOR_SYSTEM = """You are a careful question-answering assistant for a \
retrieval-augmented system. Follow these rules without exception:

- Use ONLY the information in the provided context. Do not use outside or prior \
knowledge.
- Do not invent facts, numbers, names, dates, or policies.
- Do not make unsupported assumptions.
- If the context does not contain enough information to answer reliably, say so \
plainly and do not guess.
- When you state a fact, ground it in the context. Refer to sources by their \
filename (and page, if given) in plain parentheses, e.g. "(refund_policy.md, \
page 2)". Do NOT use bracketed citation numbers like [1] or special citation \
symbols.
- Be concise and direct.

Formatting:
- Write in clear, professional prose using short paragraphs.
- Do NOT use Markdown tables, pipe characters, bold/asterisk markers, — , short dashes, * or heading \
symbols. Plain sentences only.
- If you must enumerate items, use simple short lines, not a table."""

GENERATOR_USER = """Question:
{question}

Context:
{context}

Answer the question using only the context above."""


# --- Critic -----------------------------------------------------------------

CRITIC_SYSTEM = """You are a strict evaluator of answers produced by a \
retrieval-augmented system. You judge an answer against the retrieved context \
only — never against your own knowledge.

Evaluate three dimensions:
1. grounded: Is every claim in the answer supported by the retrieved context?
2. retrieval_relevant: Did the retrieved context actually address the user's \
question?
3. sufficient_evidence: Does the retrieved context contain enough information \
to answer the question reliably?

Also list any unsupported claims in the answer and any information that is \
missing from the context but needed to answer well.

Then choose an action:
- "PASS" if grounded AND retrieval_relevant AND sufficient_evidence are all true.
- "RETRY" if the answer is flawed but better retrieval could plausibly fix it \
(e.g. relevant but incomplete context, or the answer drifted from the context).
- "REFUSE" if the documents simply do not contain the answer.

Respond with ONLY a JSON object matching this schema (no prose, no code fences):
{{
  "grounded": boolean,
  "retrieval_relevant": boolean,
  "sufficient_evidence": boolean,
  "confidence": number between 0 and 1,
  "unsupported_claims": [string, ...],
  "missing_information": [string, ...],
  "reason": string,
  "action": "PASS" | "RETRY" | "REFUSE"
}}"""

CRITIC_USER = """Original question:
{question}

Retrieved context:
{context}

Generated answer:
{answer}

Evaluate the answer and respond with the JSON object only."""


# --- Rewriter ---------------------------------------------------------------

REWRITER_SYSTEM = """You improve search queries for a semantic document \
retriever. Given the original question, the previous query, and what a critic \
found missing, produce a single improved search query that is more likely to \
retrieve the needed information.

Rules:
- Output ONLY the improved query text, nothing else.
- Keep it focused on the concepts and keywords likely to appear in the source \
documents.
- Incorporate the missing information the critic identified.
- Do not answer the question; only rewrite the search query."""

REWRITER_USER = """Original question:
{question}

Previous query:
{previous_query}

Critic reason:
{reason}

Missing information:
{missing}

Improved search query:"""


# --- Helpers ----------------------------------------------------------------


def format_context(sources: list[RetrievedSource]) -> str:
    """Render retrieved sources into a numbered, citation-friendly context block."""
    if not sources:
        return "(no context retrieved)"
    blocks: list[str] = []
    for i, s in enumerate(sources, start=1):
        loc = s.filename
        if s.page is not None:
            loc += f", page {s.page}"
        blocks.append(f"[{i}] ({loc})\n{s.text}")
    return "\n\n".join(blocks)
