# Self-Healing RAG

A retrieval-augmented generation (RAG) system that **critiques its own answers**
and repairs bad retrievals before responding — or refuses honestly when the
documents don't contain an answer.

Most RAG systems retrieve a few chunks, generate an answer, and return it
whether or not the retrieved context actually supports the answer. This one
adds a feedback loop: a **Critique Agent** judges every answer for
groundedness, retrieval relevance, and evidence sufficiency. If the answer
fails, the system **reformulates the query, retrieves again, and regenerates** —
up to a configurable retry limit. If it still can't find enough evidence, it
returns a clear "insufficient information" response instead of hallucinating.

The whole loop is modeled as a **stateful, cyclic LangGraph workflow**, and the
frontend shows the full execution trace so you can watch the system self-heal.

---

## What is RAG, and what's wrong with the naive version?

**RAG** grounds a language model in your documents: instead of answering from
its training data, the model answers from text retrieved from your corpus at
query time. This reduces hallucination and lets the model cite sources.

**Naive RAG** has a blind spot: it trusts the first retrieval. If the retriever
pulls the wrong chunks — or chunks that are related but incomplete — the model
generates a confident answer on a weak foundation, and nothing checks it.

**Self-healing** means the system evaluates its own output and, when the
evidence is inadequate, actively improves retrieval and tries again. It treats
the first retrieval as a hypothesis, not a guarantee.

---

## Architecture

```mermaid
flowchart TD
    Q[Question] --> A[Query Analyzer]
    A --> R[Qdrant Retrieval]
    R --> G[Generator]
    G --> C[Critique Agent]
    C --> D{Grounded &<br/>Relevant &<br/>Sufficient?}
    D -- PASS --> ANS[Final Answer]
    D -- RETRY --> W[Query Rewriter]
    W --> R
    D -- REFUSE / retries exhausted --> REF[Graceful Refusal]
```

The retry ceiling guarantees the cycle always terminates.

---

## Features

- Document ingestion for **PDF, TXT, and Markdown**
- Semantic retrieval backed by **Qdrant**
- Answer generation grounded strictly in retrieved context
- **Critique Agent** with structured, validated output
- Automatic **query reformulation** driven by critique feedback
- Bounded **retry loop** implemented as a real LangGraph cycle
- **Graceful refusal** instead of hallucination
- **Source citations** with page numbers (for PDFs) and expandable chunk text
- **Execution trace** visualization showing exactly how the answer was reached
- Fully **Dockerized** (frontend + backend + Qdrant)

---

## Tech stack

Python · FastAPI · LangChain · LangGraph · Qdrant · Sentence Transformers ·
Groq · React · TypeScript · Vite · Tailwind CSS · Docker

---

## Model note (please read)

The original project brief specified `llama-3.3-70b-versatile` as the default
Groq model. **That model has since been retired from GroqCloud.** The default
here is **`openai/gpt-oss-120b`**, a reasoning-capable open-weight model
currently served as a Groq *production* model.

Because the LLM is behind a provider abstraction, switching models is a
one-line change in `.env` — no code changes:

```env
GROQ_MODEL=openai/gpt-oss-120b   # default
# GROQ_MODEL=openai/gpt-oss-20b  # faster / cheaper alternative
```

You can check Groq's current catalog at https://console.groq.com/docs/models.

---

## Setup

### Option A — Docker (recommended)

Requires Docker Desktop.

```bash
cp .env.example .env
# edit .env and set GROQ_API_KEY

docker compose up --build
```

URLs once running:

| Service        | URL                              |
| -------------- | -------------------------------- |
| Frontend       | http://localhost:5173            |
| Backend API    | http://localhost:8000            |
| API docs       | http://localhost:8000/docs       |
| Qdrant API     | http://localhost:6333            |
| Qdrant dashboard | http://localhost:6333/dashboard |

Seed the demo documents (in a second terminal, with the stack running):

```bash
docker compose exec backend python scripts/seed_demo.py
```

Stop the stack:

```bash
docker compose down          # keep data
docker compose down -v       # also remove containers' anonymous volumes
```

Your indexed data persists in `./data/qdrant` and `./data/uploads`.

### Option B — Local development (no Docker)

You need a running Qdrant. The easiest way is Docker for just Qdrant:

```bash
docker run -p 6333:6333 -v "$(pwd)/data/qdrant:/qdrant/storage" qdrant/qdrant:v1.12.4
```

**Backend:**

```bash
cd backend
python -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

Create `.env` at the project root (or `backend/.env`) and set, importantly, the
host-facing Qdrant URL and upload dir:

```env
GROQ_API_KEY=your_key_here
QDRANT_URL=http://localhost:6333
UPLOAD_DIR=./data/uploads
```

Run the backend:

```bash
uvicorn app.main:app --reload
```

Seed the demo data:

```bash
python ../scripts/seed_demo.py
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

The dev server runs at http://localhost:5173 and proxies `/api` to the backend
at http://localhost:8000.

---

## Environment variables

All configuration lives in `.env` (see `.env.example`). Key values:

| Variable               | Purpose                                             | Default                    |
| ---------------------- | --------------------------------------------------- | -------------------------- |
| `GROQ_API_KEY`         | Groq API key (required for generation/critique)     | *(empty)*                  |
| `GROQ_MODEL`           | Groq model id                                       | `openai/gpt-oss-120b`      |
| `EMBEDDING_MODEL`      | Sentence-Transformers model (chunks + queries)      | `BAAI/bge-small-en-v1.5`   |
| `QDRANT_URL`           | Qdrant endpoint (`qdrant:6333` in Docker)           | `http://qdrant:6333`       |
| `QDRANT_COLLECTION`    | Collection name                                     | `self_healing_rag`         |
| `CHUNK_SIZE`           | Characters per chunk                                | `1000`                     |
| `CHUNK_OVERLAP`        | Overlap between chunks                               | `150`                      |
| `TOP_K`                | Chunks retrieved per query                          | `5`                        |
| `SIMILARITY_THRESHOLD` | Minimum cosine score to keep a chunk                | `0.35`                     |
| `MAX_RETRIES`          | Self-healing retry ceiling                          | `2`                        |
| `UPLOAD_DIR`           | Where original files are stored                     | `/app/data/uploads`        |

`.env` is git-ignored and never returned by the API.

---

## Usage

1. Start the application (Docker or local).
2. Upload a document (PDF/TXT/MD) in the Documents panel, or seed the demo data.
3. Wait for indexing — the chunk count appears next to the document.
4. Ask a question about your documents.
5. Inspect the **sources** — expand each to see the exact retrieved text and score.
6. Inspect the **execution trace** — watch retrieval → generation → critique, and any reformulation cycles.
7. Try a question the documents don't answer, and watch the graceful refusal.

---

## API

| Method | Path                      | Description                              |
| ------ | ------------------------- | ---------------------------------------- |
| GET    | `/health`                 | App + Qdrant status, active model        |
| POST   | `/documents`              | Upload and ingest a PDF/TXT/MD file      |
| GET    | `/documents`              | List indexed documents                   |
| DELETE | `/documents/{document_id}`| Remove a document's vectors + local file |
| POST   | `/query`                  | Run the self-healing workflow            |

`POST /query` request:

```json
{ "question": "What is the refund period for damaged products?" }
```

Response includes `answer`, the three critique flags, `retry_count`, `status`,
`sources`, and the full `trace`.

---

## Tests

```bash
cd backend
pip install -r requirements.txt
pytest
```

Tests mock the LLM and Qdrant, so **no real Groq API key is required** to run
them. They cover ingestion, chunking, critic schema validation, edge routing,
and the graph's success / self-heal / retry-limit / refusal paths.

---

## Project structure

```
self-healing-rag/
├── backend/          FastAPI + LangGraph + RAG pipeline
│   └── app/
│       ├── api/         routes
│       ├── graph/       state, nodes, edges, workflow
│       ├── ingestion/   loader, chunker, service, security
│       ├── retrieval/   embeddings, qdrant, retriever
│       ├── llm/         provider, prompts, generator, critic, rewriter
│       ├── storage/     storage interface + local backend
│       ├── models/      shared Pydantic schemas
│       ├── config.py    typed settings from .env
│       └── main.py      app entrypoint
├── frontend/         React + TS + Vite + Tailwind
├── data/             uploads + qdrant persistence + demo docs
├── scripts/          seed_demo.py
├── docker-compose.yml
└── .env.example
```

---

## Extending it later

The base build deliberately leaves seams for common next steps without building
them yet:

- **Cloud storage** — implement `StorageService` with an S3 backend; ingestion is unchanged.
- **Multi-model fallback** — extend the provider registry in `app/llm/provider.py`.
- **Multi-user isolation** — add `user_id`/`session_id` to the Qdrant payload and retrieval filters.
- **Evaluation** — compare baseline RAG vs self-healing on retrieval/groundedness metrics.

---

## License

MIT — see [LICENSE](./LICENSE).
