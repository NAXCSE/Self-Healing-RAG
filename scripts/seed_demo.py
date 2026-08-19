"""Seed the demo documents into Qdrant.

Usage (from the backend directory, with .env configured and Qdrant running):

    python ../scripts/seed_demo.py
    # or, inside the backend container:
    python scripts/seed_demo.py

It reads every file in data/demo/ and runs it through the ingestion pipeline.
Safe to run repeatedly: re-ingesting the same content overwrites existing
vectors (deterministic point IDs) rather than duplicating them, though each run
creates a new document_id, so delete old demo docs first if you want a clean
slate.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make the backend package importable whether run from repo root or backend/.
_THIS = Path(__file__).resolve()
_ROOT = _THIS.parent.parent
_BACKEND = _ROOT / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.ingestion.service import get_ingestion_service  # noqa: E402

DEMO_DIR = _ROOT / "data" / "demo"


def main() -> None:
    if not DEMO_DIR.exists():
        print(f"Demo directory not found: {DEMO_DIR}")
        raise SystemExit(1)

    service = get_ingestion_service()
    files = sorted(p for p in DEMO_DIR.iterdir() if p.suffix.lower() in {".md", ".txt", ".pdf"})
    if not files:
        print(f"No demo files found in {DEMO_DIR}")
        raise SystemExit(1)

    print(f"Seeding {len(files)} demo document(s) into Qdrant...\n")
    for path in files:
        data = path.read_bytes()
        try:
            result = service.ingest(data=data, filename=path.name)
            print(
                f"  indexed  {result.filename:<28} "
                f"{result.chunks_created:>3} chunks  (id={result.document_id[:8]})"
            )
        except Exception as exc:  # noqa: BLE001
            print(f"  FAILED   {path.name}: {exc}")

    print("\nDone. Try a question like:")
    print('  "What is the refund period for damaged products?"')
    print('  "How long is the standard hardware warranty?"')
    print('  "What is the CEO\'s home address?"  (expect a graceful refusal)')


if __name__ == "__main__":
    main()
