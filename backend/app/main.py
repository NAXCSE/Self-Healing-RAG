"""FastAPI application entrypoint.

Creates the app, configures CORS for the frontend, ensures the upload directory
exists, mounts the API router, and registers global exception handlers so that
service-layer errors become clean HTTP responses (never raw stack traces to the
client — Section 33/34).
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config import settings
from app.llm.provider import MissingAPIKeyError, UnknownProviderError
from app.retrieval.qdrant import QdrantUnavailableError

logger = logging.getLogger("self_healing_rag")
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: run startup work, then yield control.

    Startup: ensure the upload directory exists. (Anything needing teardown
    would go after the ``yield``.)
    """
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    logger.info("Upload directory ready at %s", settings.upload_path)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Self-Healing RAG",
        version="1.0.0",
        description=(
            "A retrieval-augmented generation system that critiques its own "
            "answers and self-heals via query reformulation."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Global exception handlers -----------------------------------------

    @app.exception_handler(MissingAPIKeyError)
    async def _missing_key(_: Request, exc: MissingAPIKeyError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "LLM is not configured (missing API key)."},
        )

    @app.exception_handler(UnknownProviderError)
    async def _bad_provider(_: Request, exc: UnknownProviderError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "LLM provider is misconfigured."},
        )

    @app.exception_handler(QdrantUnavailableError)
    async def _qdrant_down(_: Request, exc: QdrantUnavailableError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "Vector database is unavailable."},
        )

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        # Log the full error server-side; never expose internals to the client.
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal error occurred."},
        )

    app.include_router(router)
    return app


app = create_app()
