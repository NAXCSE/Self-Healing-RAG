import type { TraceStep } from "../types";

// The signature component: a typed, ordered timeline of the graph's execution.
// Order carries real meaning here (retrieve -> generate -> critic -> rewrite ->
// retrieve ...), so the numbered/status treatment is earned, not decorative.

const STEP_LABELS: Record<string, string> = {
  query_analysis: "Query analysis",
  retrieval: "Retrieval",
  generation: "Generation",
  critique: "Critique",
  query_rewrite: "Query reformulation",
  refusal: "Insufficient evidence",
  final_answer: "Final answer",
};

type Kind = "pass" | "retry" | "fail" | "neutral";

function kindOf(step: TraceStep): Kind {
  switch (step.step) {
    case "critique": {
      const d = step.detail ?? {};
      const ok = d.grounded && d.retrieval_relevant && d.sufficient_evidence;
      return ok ? "pass" : "fail";
    }
    case "query_rewrite":
      return "retry";
    case "refusal":
      return "fail";
    case "final_answer":
      return "pass";
    default:
      return "neutral";
  }
}

const DOT: Record<Kind, string> = {
  pass: "border-pass bg-pass/20",
  retry: "border-retry bg-retry/20",
  fail: "border-fail bg-fail/20",
  neutral: "border-line-soft bg-panel-2",
};

const GLYPH: Record<Kind, string> = {
  pass: "✓",
  retry: "↻",
  fail: "✗",
  neutral: "•",
};

const GLYPH_COLOR: Record<Kind, string> = {
  pass: "text-pass",
  retry: "text-retry",
  fail: "text-fail",
  neutral: "text-faint",
};

function detailLine(step: TraceStep): string | null {
  const d = step.detail ?? {};
  switch (step.step) {
    case "retrieval":
      return `${d.chunks_retrieved ?? 0} chunks retrieved`;
    case "critique": {
      const flags = [
        `grounded=${d.grounded}`,
        `relevant=${d.retrieval_relevant}`,
        `sufficient=${d.sufficient_evidence}`,
      ].join("  ");
      return flags;
    }
    case "query_rewrite":
      return d.new_query ? `→ "${String(d.new_query)}"` : null;
    default:
      return null;
  }
}

export function ExecutionTrace({ trace }: { trace: TraceStep[] }) {
  if (!trace.length) return null;

  return (
    <section className="rounded-md border border-line bg-panel">
      <header className="flex items-center justify-between border-b border-line px-4 py-3">
        <h2 className="font-mono text-xs uppercase tracking-[0.2em] text-muted">
          Self-healing execution trace
        </h2>
        <span className="font-mono text-[11px] text-faint">
          {trace.length} steps
        </span>
      </header>

      <ol className="relative px-4 py-4">
        {/* connecting rail */}
        <span
          aria-hidden
          className="absolute left-[27px] top-6 bottom-6 w-px bg-line"
        />
        {trace.map((step, i) => {
          const kind = kindOf(step);
          const label = STEP_LABELS[step.step] ?? step.step;
          const detail = detailLine(step);
          return (
            <li key={i} className="relative flex gap-3 pb-4 last:pb-0">
              <span
                className={`z-10 mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border ${DOT[kind]}`}
              >
                <span className={`text-xs ${GLYPH_COLOR[kind]}`}>
                  {GLYPH[kind]}
                </span>
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex items-baseline gap-2">
                  <span className="text-sm text-ink">{label}</span>
                  {step.attempt != null && (
                    <span className="font-mono text-[11px] text-faint">
                      attempt {step.attempt}
                    </span>
                  )}
                </div>
                {detail && (
                  <p className="mt-0.5 break-words font-mono text-[11px] text-muted">
                    {detail}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
