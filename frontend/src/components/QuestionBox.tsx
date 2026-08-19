import { useState } from "react";

interface Props {
  onAsk: (question: string) => void;
  loading: boolean;
}

export function QuestionBox({ onAsk, loading }: Props) {
  const [value, setValue] = useState("");

  function submit() {
    const q = value.trim();
    if (!q || loading) return;
    onAsk(q);
  }

  return (
    <div className="rounded-md border border-line bg-panel p-2">
      <div className="flex items-end gap-2">
        <textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
          rows={2}
          placeholder="Ask a question about your documents…"
          className="flex-1 resize-none bg-transparent px-2 py-1.5 text-sm text-ink placeholder:text-faint focus:outline-none"
        />
        <button
          onClick={submit}
          disabled={loading || !value.trim()}
          className="shrink-0 rounded border border-pass/40 px-4 py-2 font-mono text-xs uppercase tracking-wider text-pass transition-colors hover:bg-pass/10 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? "Running…" : "Ask"}
        </button>
      </div>
    </div>
  );
}
