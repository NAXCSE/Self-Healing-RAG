// Thin API client.
// - Local dev: VITE_API_BASE is unset, so BASE="/api" and Vite proxies to the
//   backend (see vite.config.ts).
// - Production (Vercel): set VITE_API_BASE to the Render backend URL, e.g.
//   https://self-healing-rag-backend.onrender.com

import type {
  DocumentInfo,
  HealthResponse,
  IngestResult,
  QueryResponse,
} from "../types";

// Vite exposes env vars prefixed with VITE_ on import.meta.env.
const API_BASE = import.meta.env.VITE_API_BASE?.replace(/\/$/, "") ?? "";
const BASE = API_BASE || "/api";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // non-JSON error body; keep the default message
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function getHealth(): Promise<HealthResponse> {
  return handle<HealthResponse>(await fetch(`${BASE}/health`));
}

export async function listDocuments(): Promise<DocumentInfo[]> {
  return handle<DocumentInfo[]>(await fetch(`${BASE}/documents`));
}

export async function uploadDocument(file: File): Promise<IngestResult> {
  const form = new FormData();
  form.append("file", file);
  return handle<IngestResult>(
    await fetch(`${BASE}/documents`, { method: "POST", body: form })
  );
}

export async function deleteDocument(documentId: string): Promise<void> {
  const res = await fetch(`${BASE}/documents/${documentId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    let detail = `Delete failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
}

export async function askQuestion(question: string): Promise<QueryResponse> {
  return handle<QueryResponse>(
    await fetch(`${BASE}/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    })
  );
}
