// Types mirroring the backend API (app/models/schemas.py).

export interface DocumentInfo {
  document_id: string;
  filename: string;
  file_type: string;
  chunks_created: number;
}

export interface IngestResult {
  document_id: string;
  filename: string;
  file_type: string;
  chunks_created: number;
  status: string;
}

export interface RetrievedSource {
  document_id: string;
  filename: string;
  file_type: string;
  page: number | null;
  chunk_id: string;
  text: string;
  score: number;
}

export interface TraceStep {
  step: string;
  attempt?: number | null;
  status?: string | null;
  detail?: Record<string, unknown>;
}

export interface QueryResponse {
  answer: string;
  grounded: boolean;
  retrieval_relevant: boolean;
  sufficient_evidence: boolean;
  retry_count: number;
  status: "answered" | "insufficient_evidence";
  sources: RetrievedSource[];
  trace: TraceStep[];
}

export interface HealthResponse {
  status: string;
  qdrant: string;
  llm_provider: string;
  model: string;
  groq_api_key_set: boolean;
}
