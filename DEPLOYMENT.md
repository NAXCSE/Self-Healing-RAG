# Deployment Guide

Deploy the backend to **Render** (free) and the frontend to **Vercel** (free),
using **Qdrant Cloud** (free) for vectors, **NVIDIA NIM** for embeddings, and
**Groq** for the LLM. No files are persisted in production (`STORAGE_BACKEND=noop`).

## Prerequisites (free accounts + keys)

1. **Groq** — https://console.groq.com → API key.
2. **NVIDIA NIM** — https://build.nvidia.com → pick an embedding model → Get API Key.
3. **Qdrant Cloud** — https://cloud.qdrant.io → create a free cluster → copy the
   cluster **URL** (looks like `https://xxxx.gcp.cloud.qdrant.io:6333`) and its
   **API key**.
4. Code pushed to a **GitHub** repo.

---

## Part 1 — Backend on Render

1. In Render: **New + → Blueprint**, connect your GitHub repo. Render reads
   `render.yaml` automatically. (Or use **New + → Web Service** and set:
   root directory `backend`, build `pip install -r requirements.txt`,
   start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.)

2. Set the **secret** environment variables in the Render dashboard (the ones
   marked `sync: false`):
   - `GROQ_API_KEY`
   - `EMBEDDING_API_KEY` (your NVIDIA key)
   - `QDRANT_URL` (your Qdrant Cloud cluster URL)
   - `QDRANT_API_KEY`
   - `CORS_ORIGINS` — leave as `*` for now, tighten after the frontend is live.

3. Deploy. When it's up, visit `https://YOUR-BACKEND.onrender.com/health`.
   You want `"qdrant":"up"` and both `*_api_key_set` fields `true`.

Note: the free plan **sleeps after ~15 min idle**; the first request after that
takes ~30–60s to wake. Fine for a demo.

---

## Part 2 — Frontend on Vercel

1. In Vercel: **Add New → Project**, import the same repo.
2. Set **Root Directory** to `frontend`.
3. Framework preset: **Vite**. Build command `npm run build`, output `dist`
   (Vercel detects these automatically for Vite).
4. Add an **Environment Variable**:
   - `VITE_API_BASE` = your Render backend URL, e.g.
     `https://self-healing-rag-backend.onrender.com`
     (no trailing slash, no `/api`).
5. Deploy. Vercel gives you a URL like `https://your-app.vercel.app`.

---

## Part 3 — Connect them (CORS)

1. Copy your Vercel URL.
2. In Render, set `CORS_ORIGINS` to that exact URL (comma-separate if several),
   e.g. `https://your-app.vercel.app`. Save — Render redeploys.
3. Open the Vercel URL, upload a document, ask a question.

---

## Seeding documents in production

There's no seed script step in production — just **upload documents through the
UI**. They're embedded via NVIDIA and stored in Qdrant Cloud, which persists.
(Originals aren't saved, by design.)

## Portfolio tip

Add a note near your demo link: *"First load may take ~30s while the free
backend wakes up."* It sets expectations and shows you understand the tradeoffs
of free-tier hosting.

## Troubleshooting

- **CORS error in browser console** → `CORS_ORIGINS` on Render doesn't exactly
  match your Vercel URL (check https/trailing slash).
- **/health shows `qdrant: down`** → wrong `QDRANT_URL`/`QDRANT_API_KEY`, or the
  cluster is paused.
- **Upload 500** → check the Render logs; usually a wrong `EMBEDDING_MODEL` id or
  a `EMBEDDING_DIMENSION` that doesn't match the model.
- **Everything slow on first hit** → the backend was asleep; normal on free tier.
