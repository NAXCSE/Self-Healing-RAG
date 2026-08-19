"""LLM provider abstraction.

The RAG graph never imports a concrete provider. It calls :func:`get_llm`,
which returns a LangChain chat model selected by ``LLM_PROVIDER`` in ``.env``.
Adding a new provider later (or a multi-model gateway) means extending this one
function — the generator, critic, and rewriter stay unchanged.

V1 wires up Groq only. Note (see README): the spec's original default model
``llama-3.3-70b-versatile`` has been retired from GroqCloud; the current
production model is ``openai/gpt-oss-120b``, set via ``GROQ_MODEL``.
"""

from __future__ import annotations

from functools import lru_cache

from langchain_core.language_models.chat_models import BaseChatModel

from app.config import settings


class MissingAPIKeyError(RuntimeError):
    """Raised when the configured provider has no API key."""


class UnknownProviderError(RuntimeError):
    """Raised when LLM_PROVIDER is not recognised."""


def _build_groq() -> BaseChatModel:
    if not settings.groq_api_key:
        raise MissingAPIKeyError(
            "GROQ_API_KEY is not set. Add it to your .env file."
        )
    # Imported lazily so the package is only required for the active provider.
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )


# Registry maps a provider name to its builder. Extend here to add providers.
_BUILDERS = {
    "groq": _build_groq,
}


@lru_cache
def get_llm() -> BaseChatModel:
    """Return the cached chat model for the configured provider."""
    provider = settings.llm_provider.lower().strip()
    builder = _BUILDERS.get(provider)
    if builder is None:
        known = ", ".join(sorted(_BUILDERS))
        raise UnknownProviderError(
            f"Unknown LLM_PROVIDER {provider!r}. Known providers: {known}"
        )
    return builder()
