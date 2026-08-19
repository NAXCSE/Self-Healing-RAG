# Start Here

The fastest path to a running Self-Healing RAG.

## 1. Install Docker Desktop
https://www.docker.com/products/docker-desktop/

## 2. Configure your environment
```bash
cp .env.example .env
```
Open `.env` and set your Groq API key (free at https://console.groq.com):
```env
GROQ_API_KEY=your_key_here
```

## 3. Start everything
```bash
docker compose up --build
```
First build takes a few minutes (it downloads the embedding model into the
backend image so queries are fast later).

## 4. Open the app
http://localhost:5173

## 5. Load the demo documents
In a second terminal, with the stack running:
```bash
docker compose exec backend python scripts/seed_demo.py
```

## 6. Ask a question
Try these against the demo data:
- "What is the refund period for damaged products?"  (grounded answer)
- "How long is the standard hardware warranty?"       (grounded answer)
- "What is the CEO's home address?"                   (graceful refusal)

## 7. Watch it work
Below each answer you'll see the **sources** used and the **execution trace** —
retrieval → generation → critique, plus any self-healing reformulation cycles.

## Stop the app
```bash
docker compose down          # stop, keep your indexed data
docker compose down -v       # stop and remove volumes
```

---

Note: the default model is `openai/gpt-oss-120b` (the brief's original
`llama-3.3-70b-versatile` was retired from Groq). Change `GROQ_MODEL` in `.env`
to switch — no code changes needed. See README.md for details.
