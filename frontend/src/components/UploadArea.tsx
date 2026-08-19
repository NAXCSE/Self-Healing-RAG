import { useRef, useState } from "react";
import { uploadDocument } from "../api/client";
import type { IngestResult } from "../types";

interface Props {
  onUploaded: (result: IngestResult) => void;
}

const ACCEPTED = ".pdf,.txt,.md";

export function UploadArea({ onUploaded }: Props) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setError(null);
    setBusy(true);
    try {
      // Upload sequentially so the document list updates predictably.
      for (const file of Array.from(files)) {
        const result = await uploadDocument(file);
        onUploaded(result);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed.");
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  return (
    <div>
      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          void handleFiles(e.dataTransfer.files);
        }}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
        }}
        className={`cursor-pointer rounded-md border border-dashed px-4 py-8 text-center transition-colors ${
          dragging
            ? "border-pass bg-pass/5"
            : "border-line hover:border-faint bg-panel-2/40"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          multiple
          className="hidden"
          onChange={(e) => void handleFiles(e.target.files)}
        />
        <p className="text-sm text-ink">
          {busy ? "Indexing…" : "Drop a document, or click to browse"}
        </p>
        <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-faint">
          PDF · TXT · MD
        </p>
      </div>
      {error && (
        <p className="mt-2 font-mono text-[11px] text-fail">{error}</p>
      )}
    </div>
  );
}
