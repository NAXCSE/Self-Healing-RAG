import type { QueryResponse } from "../types";

function Badge({
  label,
  ok,
}: {
  label: string;
  ok: boolean;
}) {
  return (
    <span
      className={`rounded border px-2 py-0.5 font-mono text-[11px] ${
        ok
          ? "border-pass/40 text-pass"
          : "border-fail/40 text-fail"
      }`}
    >
      {label} {ok ? "✓" : "✗"}
    </span>
  );
}

export function AnswerPanel({ result }: { result: QueryResponse }) {
  const refused = result.status === "insufficient_evidence";

  return (
    <section className="rounded-md border border-line bg-panel">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-3">
        <h2 className="font-mono text-xs uppercase tracking-[0.2em] text-muted">
          {refused ? "No grounded answer" : "Answer"}
        </h2>
        <div className="flex flex-wrap items-center gap-2">
          <Badge label="grounded" ok={result.grounded} />
          <Badge label="relevant" ok={result.retrieval_relevant} />
          <Badge label="sufficient" ok={result.sufficient_evidence} />
          <span className="rounded border border-line px-2 py-0.5 font-mono text-[11px] text-muted">
            retries {result.retry_count}
          </span>
        </div>
      </header>
      <div className="px-4 py-4">
        <p
          className={`whitespace-pre-wrap text-sm leading-relaxed ${
            refused ? "text-retry" : "text-ink"
          }`}
        >
          {result.answer}
        </p>
      </div>
    </section>
  );
}
