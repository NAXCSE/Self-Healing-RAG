# Self-Healing RAG

A retrieval augmented generation (RAG) system that **critiques its own answers**
and repairs bad retrievals before responding or refuses honestly when the
documents don't contain an answer.

Most RAG systems retrieve a few chunks, generate an answer, and return it
whether or not the retrieved context actually supports it. This one adds a
feedback loop: a **Critique Agent** judges every answer for groundedness,
retrieval relevance, and evidence sufficiency. If the answer fails, the system
**reformulates the query, retrieves again, and regenerates** up to a
configurable retry limit. If it still can't find enough evidence, it returns a
clear "insufficient information" response instead of hallucinating.

The whole loop is modeled as a **stateful, cyclic LangGraph workflow**, and the
frontend shows the full execution trace so you can watch the system self heal.

---

## What is RAG, and what's wrong with the naive version?

**RAG** grounds a language model in your documents: instead of answering from
its training data, the model answers from text retrieved from your corpus at
query time. This reduces hallucination and lets the model cite sources.

**Naive RAG** trusts the first retrieval. If the retriever pulls the wrong
chunks — or chunks that are related but incomplete the model generates a
confident answer on a weak foundation, and nothing checks it.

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

## Tech stack

The current architecture is **fully API-based** no local ML model and no
Docker requirement so the backend is lightweight and runs on free-tier hosts.

- **Backend:** Python, FastAPI, LangChain, LangGraph
- **LLM:** Groq (`openai/gpt-oss-120b`)
- **Embeddings:** NVIDIA NIM (OpenAI-compatible embedding API)
- **Vector store:** Qdrant Cloud
- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Hosting:** Render (backend) + Vercel (frontend)

Provider choices are configuration, not code: the LLM, the embedding provider,
and the storage backend are each selected via `.env` and sit behind interfaces,
so any of them can be swapped without touching the RAG logic.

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
- Pluggable **storage** (`local` for dev, `noop` for lean production)

---

## Model note

The original brief specified `llama-3.3-70b-versatile` as the Groq model; that
model was retired from GroqCloud, so the default here is **`openai/gpt-oss-120b`**.
Because the LLM sits behind a provider abstraction, switching models is a
one-line change in `.env`:

```env
GROQ_MODEL=openai/gpt-oss-120b   # default
# GROQ_MODEL=openai/gpt-oss-20b  # faster / cheaper alternative
```

---

## Prerequisites (free accounts + keys)

1. **Groq** — https://console.groq.com → API key.
2. **NVIDIA NIM** — https://build.nvidia.com → pick an embedding model → Get API Key.
3. **Qdrant Cloud** — https://cloud.qdrant.io → free cluster → cluster URL + API key.

---

## Local setup

Use an **isolated virtual environment** (not a global/Anaconda environment) to
avoid dependency conflicts.

**Backend:**

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# Verify you are in the venv, not a global environment:
#   Windows: where python   (first path should end in .venv\Scripts\python.exe)
#   macOS/Linux: which python

pip install -r requirements.txt
```

Create `.env` at the project root (copy from `.env.example`) and fill in your
keys. For local dev, keep `STORAGE_BACKEND=local`.

Run the backend:

```bash
uvicorn app.main:app --reload
```

Check health at http://localhost:8000/health — you want `"qdrant":"up"` and the
key fields `true`.

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

The dev server runs at http://localhost:5173 and proxies `/api` to the backend.
Open the app, upload a PDF/TXT/MD document, and ask a question.

---

## Environment variables

All configuration lives in `.env` (see `.env.example`). Key values:

| Variable               | Purpose                                          | Example / default          |
| ---------------------- | ------------------------------------------------ | -------------------------- |
| `GROQ_API_KEY`         | Groq API key (LLM)                               | *(required)*               |
| `GROQ_MODEL`           | Groq model id                                    | `openai/gpt-oss-120b`      |
| `EMBEDDING_API_KEY`    | NVIDIA NIM API key (embeddings)                  | *(required)*               |
| `EMBEDDING_BASE_URL`   | OpenAI-compatible embeddings endpoint            | NVIDIA integrate URL       |
| `EMBEDDING_MODEL`      | Embedding model id                               | `nvidia/nv-embedqa-e5-v5`  |
| `EMBEDDING_DIMENSION`  | Vector size (MUST match the model)               | `1024`                     |
| `QDRANT_URL`           | Qdrant Cloud cluster URL                         | `https://...:6333`         |
| `QDRANT_API_KEY`       | Qdrant Cloud API key                             | *(required for cloud)*     |
| `QDRANT_COLLECTION`    | Collection name                                  | `self_healing_rag`         |
| `STORAGE_BACKEND`      | `local` (dev) or `noop` (lean production)        | `local`                    |
| `TOP_K`                | Chunks retrieved per query                       | `5`                        |
| `SIMILARITY_THRESHOLD` | Minimum cosine score to keep a chunk             | `0.35`                     |
| `MAX_RETRIES`          | Self-healing retry ceiling                       | `2`                        |
| `CORS_ORIGINS`         | Allowed frontend origins (comma-separated)       | localhost + your Vercel URL|

`.env` is git-ignored and never returned by the API.


## API

| Method | Path                      | Description                                |
| ------ | ------------------------- | ------------------------------------------ |
| GET    | `/health`                 | App + Qdrant status, active model/embedder |
| POST   | `/documents`              | Upload and ingest a PDF/TXT/MD file        |
| GET    | `/documents`              | List indexed documents                     |
| DELETE | `/documents/{document_id}`| Remove a document's vectors                |
| POST   | `/query`                  | Run the self-healing workflow              |

`POST /query` returns `answer`, the three critique flags, `retry_count`,
`status`, `sources`, and the full `trace`.

---

## Tests

```bash
cd backend
pytest
```

Tests mock the LLM and Qdrant, so no real API keys are required to run them.
They cover ingestion, chunking, critic schema validation, edge routing, and the
graph's success / self-heal / retry-limit / refusal paths.

---

## Project structure

```
self-healing-rag/
├── backend/          FastAPI + LangGraph + RAG pipeline
│   └── app/
│       ├── api/         routes
│       ├── graph/       state, nodes, edges, workflow
│       ├── ingestion/   loader, chunker, service, security
│       ├── retrieval/   embeddings (API), qdrant, retriever
│       ├── llm/         provider, prompts, generator, critic, rewriter
│       ├── storage/     interface + local + noop backends
│       ├── models/      shared Pydantic schemas
│       ├── config.py    typed settings from .env
│       └── main.py      app entrypoint
├── frontend/         React + TS + Vite + Tailwind
├── data/demo/        sample documents
├── scripts/          seed_demo.py (local seeding)
├── render.yaml       Render blueprint
├── DEPLOYMENT.md     deployment guide
└── .env.example
```

---

## Build journey: what we tried, what broke, and what fixed it

This project evolved from a heavyweight local/Docker stack to a lightweight,
fully API-based, cloud-deployable one. The failures below are documented because
they are as instructive as the final design.

| # | Stage / What we tried | What happened / the failure | Root cause | The fix |
|---|------------------------|------------------------------|------------|---------|
| 1 | Initial build: Docker Compose with local `sentence-transformers` embeddings + local Qdrant | Chosen for a clean, reproducible, one-command stack | — | Backend, frontend, and Qdrant containers wired via Compose |
| 2 | `pip install` in the backend image | Build failed: `ResolutionImpossible` | `langchain-core` pinned to `0.3.28`, but `langchain-groq 0.2.3` required `>=0.3.29` (off-by-one pin) | Bumped `langchain-core`; switched exact pins to compatible version ranges |
| 3 | Building the torch-based image | Image consumed several GB; filled the Windows C: drive | Default `torch` pulls the full CUDA build (~2.5 GB of GPU libs) never used for CPU embedding | Installed CPU-only `torch` from PyTorch's CPU wheel index before other deps |
| 4 | Frontend Docker build (`npm run build`) | `TS6310: referenced project may not disable emit` | `tsconfig.node.json` was `composite` but set `noEmit: true` (a contradiction) | Replaced `noEmit` with `emitDeclarationOnly` + a temp `outDir` |
| 5 | Frontend build, next error | `TS2580: Cannot find name 'process'` | `vite.config.ts` referenced Node's `process` global without `@types/node` | Removed the `process` reference from `vite.config.ts` entirely (static dev-proxy default) |
| 6 | Backend startup / first query | `NotImplementedError: Cannot copy out of meta tensor` | The CPU-torch swap resolved a torch/transformers combo with a broken meta-device model-loading path | Pinned a known-good CPU set: `torch 2.3.1` + `transformers 4.44.2` + `sentence-transformers 3.0.1` |
| 7 | Dockerfile edit during the torch fix | `ModuleNotFoundError: No module named 'sentence_transformers'` | The `pip install -r requirements.txt` line was accidentally overwritten by the torch line | Restored both install lines in the correct order (torch first, then requirements) |
| 8 | Seeding demo docs inside Docker | `can't open file '/app/scripts/seed_demo.py'` | `scripts/` lived at repo root; the backend image only copied `backend/` | Mounted `scripts/` and `data/demo/` as volumes (and uploaded via the UI as the quick path) |
| 9 | Strategic pivot: escape Docker's disk cost | Docker's WSL2 virtual disk kept filling C: and never shrank | Local ML model (torch) forced a heavy image; Docker's disk image doesn't auto-compact | Re-architected to **API-based**: NVIDIA NIM embeddings + Qdrant Cloud; removed torch/sentence-transformers and Docker entirely |
| 10 | First run of the API-based backend (Windows, Anaconda) | `AttributeError: module 'langchain' has no attribute 'debug'` | Running in Anaconda's **base** env, which had conflicting global `langchain 1.x` packages shadowing the pinned `0.3.x` | Ran in a clean project venv; verified with `where python` and `import langchain_core; print(__file__)` |
| 11 | Uploading a document (Windows host) | `500`: `ValueError: Illegal storage key (path traversal)` on a valid filename | Path-traversal guard used a hardcoded `/` separator; Windows paths use `\`, so every valid file was rejected | Replaced the string check with cross-platform `Path.relative_to` |
| 12 | Answer formatting in the UI | Answers showed raw Markdown tables, `**bold**`, and `【n】` citation markers as literal text | The generator prompt didn't constrain output format; the UI renders plain text | Tightened the generator prompt to require clean professional prose and plain-parenthesis citations |
| 13 | Deleting a document (Qdrant Cloud) | `400 Bad Request: Index required but not found for "document_id"` | Filtering by a payload field requires a payload index the collection was created without | Create a `KEYWORD` payload index on `document_id` at collection setup |
| 14 | Production hosting choices | Needed free hosting; local disk won't persist on free tiers | Render's filesystem is ephemeral; keeping originals adds cost with no benefit (RAG never re-reads them) | Added a `noop` storage backend; made the frontend API base configurable via `VITE_API_BASE` for Vercel |

**Lessons that shaped the final design:**

- Exact version pins that aren't resolver-verified are fragile; ranges or a
  lockfile captured from a real install are safer.
- ML dependency stacks (torch/transformers) are heavy and version-sensitive —
  moving embeddings to an API removed an entire class of problems and made the
  app deployable for free.
- Several bugs (path separators, missing payload index) only appear against the
  real target environment (Windows host, Qdrant Cloud), not in Docker/Linux —
  test against the actual runtime early.
- Clean, isolated environments matter: a contaminated global environment caused
  a crash that looked like a code bug but wasn't.

---

## Extending it later

- **Cloud file storage** — implement `StorageService` with an S3/Supabase backend.
- **Multi-model fallback** — extend the provider registry in `app/llm/provider.py`.
- **Multi-user isolation** — add `user_id` to the Qdrant payload and retrieval filters.
- **Rate-limit resilience** — add retry-with-backoff around the Groq call.
- **Evaluation** — compare baseline RAG vs self-healing on retrieval/groundedness metrics.

---

## License

MIT — see [LICENSE](./LICENSE).