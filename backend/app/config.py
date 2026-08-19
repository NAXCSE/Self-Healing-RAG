"""Central application configuration.

Every configurable value in the system is defined here and sourced from the
environment (typically a ``.env`` file). No other module should read
``os.environ`` directly — import ``settings`` from here instead. This keeps
configuration in one typed, validated place and makes the app easy to reason
about and to reconfigure for a different LLM provider/model, embedding model,
or vector store without touching business logic.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env explicitly so that code paths which do NOT go through the FastAPI
# app (e.g. scripts/seed_demo.py, standalone tests, one-off CLI usage) still
# get the same environment as the running server. pydantic-settings also reads
# the .env file below; calling load_dotenv() here is belt-and-suspenders and
# harmless if the file is absent.
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_PROJECT_ROOT = _BACKEND_DIR.parent
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_BACKEND_DIR / ".env")  # also honour a backend-local .env if present


class Settings(BaseSettings):
    """Strongly-typed application settings.

    Values are read from environment variables / .env. Field names are
    case-insensitive against env keys (e.g. ``GROQ_API_KEY`` -> ``groq_api_key``).
    """

    model_config = SettingsConfigDict(
        env_file=(".env",),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- LLM (provider + model are config, not code) ---------------------
    # Provider is abstracted so another backend can be added later without
    # rewriting the RAG graph. For V1 only "groq" is wired up.
    llm_provider: str = Field(default="groq")
    groq_api_key: str = Field(default="")
    # NOTE: The spec's original default (llama-3.3-70b-versatile) has been
    # retired from GroqCloud. The current production text model is
    # openai/gpt-oss-120b (a reasoning-capable open-weight model served on
    # Groq). See README "Model note" for details and alternatives.
    groq_model: str = Field(default="openai/gpt-oss-120b")
    # Sampling: kept low for grounded, deterministic-ish RAG answers.
    llm_temperature: float = Field(default=0.1)
    llm_max_tokens: int = Field(default=1024)

    # --- Embeddings (API-based, OpenAI-compatible; NVIDIA NIM by default) ---
    # Provider/model/dimension are config. The dimension MUST match the model
    # (nv-embedqa-e5-v5 -> 1024). Changing the model means changing dimension
    # and re-embedding all documents.
    embedding_provider: str = Field(default="nvidia")
    embedding_api_key: str = Field(default="")
    embedding_base_url: str = Field(default="https://integrate.api.nvidia.com/v1")
    embedding_model: str = Field(default="nvidia/nv-embedqa-e5-v5")
    embedding_dimension: int = Field(default=1024)

    # --- Qdrant ---------------------------------------------------------
    qdrant_url: str = Field(default="http://localhost:6333")
    qdrant_api_key: str = Field(default="")  # required for Qdrant Cloud
    qdrant_collection: str = Field(default="self_healing_rag")

    # --- RAG parameters -------------------------------------------------
    chunk_size: int = Field(default=1000)
    chunk_overlap: int = Field(default=150)
    top_k: int = Field(default=5)
    similarity_threshold: float = Field(default=0.35)
    max_retries: int = Field(default=2)

    # --- Storage --------------------------------------------------------
    # "local" persists originals to disk (dev); "noop" skips persistence
    # (lean production on ephemeral hosts — RAG never re-reads originals).
    storage_backend: str = Field(default="local")
    upload_dir: str = Field(default="./data/uploads")
    # Hard cap on upload size (bytes). Default 25 MB.
    max_upload_bytes: int = Field(default=25 * 1024 * 1024)

    # --- Optional LangSmith tracing ------------------------------------
    langchain_tracing_v2: bool = Field(default=False)
    langchain_api_key: str = Field(default="")
    langchain_project: str = Field(default="self-healing-rag")

    # --- CORS (frontend origin[s]) -------------------------------------
    # Comma-separated list of allowed origins for the browser frontend.
    cors_origins: str = Field(default="http://localhost:5173,http://localhost:3000")

    @property
    def allowed_extensions(self) -> set[str]:
        """File extensions the ingestion pipeline accepts."""
        return {".pdf", ".txt", ".md"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (read env once per process)."""
    return Settings()


# Convenience singleton for imports: ``from app.config import settings``
settings = get_settings()
