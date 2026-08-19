import { useState } from "react";
import type { RetrievedSource } from "../types";

export function SourcesPanel({ sources }: { sources: RetrievedSource[] }) {
  const [open, setOpen] = useState<Record<string, boolean>>({});

  if (!sources.length) return null;

  return (
    <section className="rounded-md border border-line bg-panel">
      <header className="border-b border-line px-4 py-3">
        <h2 className="font-mono text-xs uppercase tracking-[0.2em] text-muted">
          Sources
        </h2>
      </header>
      <ul className="divide-y divide-line-soft">
        {sources.map((s) => {
          const isOpen = open[s.chunk_id] ?? false;
          return (
            <li key={s.chunk_id} className="px-4 py-3">
              <button
                onClick={() =>
                  setOpen((o) => ({ ...o, [s.chunk_id]: !isOpen }))
                }
                className="flex w-full items-center justify-between gap-3 text-left"
              >
                <span className="min-w-0">
                  <span className="text-sm text-ink">{s.filename}</span>
                  {s.page != null && (
                    <span className="ml-2 font-mono text-[11px] text-faint">
                      page {s.page}
                    </span>
                  )}
                </span>
                <span className="flex shrink-0 items-center gap-2">
                  <span className="font-mono text-[11px] text-pass">
                    {s.score.toFixed(3)}
                  </span>
                  <span className="font-mono text-[11px] text-faint">
                    {isOpen ? "−" : "+"}
                  </span>
                </span>
              </button>
              {isOpen && (
                <p className="mt-2 whitespace-pre-wrap rounded border border-line-soft bg-base/60 p-3 font-mono text-[11px] leading-relaxed text-muted">
                  {s.text}
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
