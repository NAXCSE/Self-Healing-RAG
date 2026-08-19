"""FastAPI route definitions.

Endpoints (Section 19):
    GET    /health                  application + dependency health
    POST   /documents               upload -> ingest (PDF/TXT/MD)
    GET    /documents               list indexed documents
    DELETE /documents/{document_id} remove vectors + local file
    POST   /query                   run the self-healing RAG workflow

Routes stay thin: validation and orchestration live in the services. Errors
raised by services are translated to clean HTTP responses by the exception
handlers registered in main.py.
"""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import settings
from app.graph.workflow import run_workflow
from app.ingestion.loader import (
    CorruptedFileError,
    EmptyDocumentError,
    UnsupportedFileTypeError,
)
from app.ingestion.security import FileValidationError
from app.ingestion.service import get_ingestion_service
from app.models.schemas import (
    DocumentInfo,
    IngestResult,
    QueryRequest,
    QueryResponse,
)
from app.retrieval.qdrant import QdrantUnavailableError, get_vector_store

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Report application health and key dependency status."""
    qdrant_ok = False
    try:
        qdrant_ok = get_vector_store().health()
    except QdrantUnavailableError:
        qdrant_ok = False

    return {
        "status": "ok",
        "qdrant": "up" if qdrant_ok else "down",
        "llm_provider": settings.llm_provider,
        "model": settings.groq_model,
        "groq_api_key_set": bool(settings.groq_api_key),
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model,
        "embedding_dimension": settings.embedding_dimension,
        "embedding_api_key_set": bool(settings.embedding_api_key),
    }


@router.post(
    "/documents",
    response_model=IngestResult,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(file: UploadFile = File(...)) -> IngestResult:
    """Accept a PDF/TXT/MD upload and run the full ingestion pipeline."""
    filename = file.filename or "upload"
    data = await file.read()

    service = get_ingestion_service()
    try:
        return service.ingest(data=data, filename=filename)
    except FileValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except UnsupportedFileTypeError as exc:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)
        ) from exc
    except (EmptyDocumentError, CorruptedFileError) as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except QdrantUnavailableError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector database is unavailable. Please try again shortly.",
        ) from exc


@router.get("/documents", response_model=list[DocumentInfo])
def list_documents() -> list[DocumentInfo]:
    """Return the set of indexed documents."""
    try:
        return get_ingestion_service().list_documents()
    except QdrantUnavailableError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector database is unavailable.",
        ) from exc


@router.delete("/documents/{document_id}")
def delete_document(document_id: str) -> dict:
    """Delete a document's vectors from Qdrant and its stored file."""
    try:
        removed = get_ingestion_service().delete_document(document_id)
    except QdrantUnavailableError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector database is unavailable.",
        ) from exc
    if not removed:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail="Document not found."
        )
    return {"document_id": document_id, "status": "deleted"}


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    """Run the self-healing RAG workflow for a natural-language question."""
    question = request.question.strip()
    if not question:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Question must not be empty."
        )
    try:
        return run_workflow(question)
    except QdrantUnavailableError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector database is unavailable.",
        ) from exc
