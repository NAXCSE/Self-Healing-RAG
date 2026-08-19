import { useState } from "react";
import { deleteDocument } from "../api/client";
import type { DocumentInfo } from "../types";

interface Props {
  documents: DocumentInfo[];
  onDeleted: (documentId: string) => void;
}

export function DocumentList({ documents, onDeleted }: Props) {
  const [deleting, setDeleting] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleDelete(id: string) {
    setError(null);
    setDeleting(id);
    try {
      await deleteDocument(id);
      onDeleted(id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed.");
    } finally {
      setDeleting(null);
    }
  }

  if (documents.length === 0) {
    return (
      <p className="px-1 py-3 font-mono text-[11px] text-faint">
        No documents indexed yet. Upload one to begin.
      </p>
    );
  }

  return (
    <ul className="divide-y divide-line-soft">
      {documents.map((doc) => (
        <li
          key={doc.document_id}
          className="flex items-center justify-between gap-3 py-2.5"
        >
          <div className="min-w-0">
            <p className="truncate text-sm text-ink">{doc.filename}</p>
            <p className="font-mono text-[11px] text-faint">
              {doc.file_type.toUpperCase()} · {doc.chunks_created} chunks
            </p>
          </div>
          <button
            onClick={() => void handleDelete(doc.document_id)}
            disabled={deleting === doc.document_id}
            className="shrink-0 rounded border border-line px-2 py-1 font-mono text-[11px] text-muted transition-colors hover:border-fail hover:text-fail disabled:opacity-50"
          >
            {deleting === doc.document_id ? "…" : "Delete"}
          </button>
        </li>
      ))}
      {error && <li className="py-2 font-mono text-[11px] text-fail">{error}</li>}
    </ul>
  );
}
