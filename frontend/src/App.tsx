import { useEffect, useState } from "react";
import { askQuestion, getHealth, listDocuments } from "./api/client";
import { AnswerPanel } from "./components/AnswerPanel";
import { DocumentList } from "./components/DocumentList";
import { ExecutionTrace } from "./components/ExecutionTrace";
import { QuestionBox } from "./components/QuestionBox";
import { SourcesPanel } from "./components/SourcesPanel";
import { UploadArea } from "./components/UploadArea";
import type { DocumentInfo, HealthResponse, QueryResponse } from "./types";

export default function App() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [queryError, setQueryError] = useState<string | null>(null);

  async function refreshDocuments() {
    try {
      setDocuments(await listDocuments());
    } catch {
      // Surface silently in the list area; health banner shows backend state.
    }
  }

  useEffect(() => {
    void refreshDocuments();
    void getHealth().then(setHealth).catch(() => setHealth(null));
  }, []);

  async function handleAsk(question: string) {
    setLoading(true);
    setQueryError(null);
    setResult(null);
    try {
      setResult(await askQuestion(question));
    } catch (e) {
      setQueryError(e instanceof Error ? e.message : "Query failed.");
    } finally {
      setLoading(false);
    }
  }

  const qdrantDown = health && health.qdrant !== "up";
  const keyMissing = health && !health.groq_api_key_set;

  return (
    <div className="mx-auto min-h-full max-w-5xl px-5 py-8">
      {/* Header */}
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-5">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-ink">
            Self Healing RAG
          </h1>
          <p className="mt-1 max-w-xl text-sm text-muted">
            Retrieval augmented answers that are critiqued for groundedness and
            re-retrieved until the evidence holds or honestly refused.
          </p>
          <p className="mt-1 max-w-xl text-sm text-blue-300">
            The backend might take a moment to start since it goes to sleep when no one is using it. 
            You can see the model on the right with a green light, it means the backend is running.
          </p>
        </div>

        {health && (
          <div className="flex items-center gap-3 font-mono text-[11px]">
            <span className="flex items-center gap-1.5 text-faint">
              <span
                className={`inline-block h-1.5 w-1.5 rounded-full ${
                  health.qdrant === "up" ? "bg-pass" : "bg-fail"
                }`}
              />
              qdrant
            </span>
            <span className="text-faint">{health.model}</span>
          </div>
        )}
      </header>

      {(qdrantDown || keyMissing) && (
        <div className="mb-6 rounded-md border border-retry/40 bg-retry/5 px-4 py-3 font-mono text-[11px] text-retry">
          {qdrantDown && <div>Vector database is unreachable.</div>}
          {keyMissing && (
            <div>GROQ_API_KEY is not set queries will fail until configured.</div>
          )}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
        {/* Document workspace */}
        <aside className="space-y-4">
          <section className="rounded-md border border-line bg-panel p-4">
            <h2 className="mb-3 font-mono text-xs uppercase tracking-[0.2em] text-muted">
              Documents
            </h2>
            <UploadArea
              onUploaded={() => {
                void refreshDocuments();
              }}
            />
            <div className="mt-3">
              <DocumentList
                documents={documents}
                onDeleted={() => void refreshDocuments()}
              />
            </div>
          </section>
        </aside>

        {/* Question / Answer / Sources / Trace */}
        <main className="space-y-6">
          <QuestionBox onAsk={handleAsk} loading={loading} />

          {queryError && (
            <div className="rounded-md border border-fail/40 bg-fail/5 px-4 py-3 font-mono text-[11px] text-fail">
              {queryError}
            </div>
          )}

          {loading && (
            <div className="rounded-md border border-line bg-panel px-4 py-6 text-center font-mono text-xs text-muted">
              Running self healing workflow…
            </div>
          )}

          {result && !loading && (
            <>
              <AnswerPanel result={result} />
              <SourcesPanel sources={result.sources} />
              <ExecutionTrace trace={result.trace} />
            </>
          )}

          {!result && !loading && !queryError && (
            <div className="rounded-md border border-dashed border-line px-4 py-10 text-center text-sm text-faint">
              Ask a question to see the answer, its sources, and the execution
              trace.
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
