import React, { useEffect, useState } from "react";
import { Trash2, UploadCloud } from "lucide-react";
import { apiFetch } from "../lib/api";

interface Doc {
  id: string;
  filename: string;
  detected_format: string;
  size_bytes: number;
  status: string;
}

export function DocumentsPage() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const load = () => apiFetch<{ documents: Doc[] }>("/api/v1/documents").then((d) => setDocs(d.documents));

  useEffect(() => {
    load();
  }, []);

  const onUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      await apiFetch("/api/v1/documents", { method: "POST", body: form });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const onRetry = async (id: string) => {
    await apiFetch(`/api/v1/documents/${id}/retry`, { method: "POST" });
    await load();
  };

  const onDelete = async (id: string) => {
    await apiFetch(`/api/v1/documents/${id}`, { method: "DELETE" });
    setDocs((p) => p.filter((d) => d.id !== id));
  };

  return (
    <div className="flex-1 p-6 md:p-10 max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-medium">Document Library</h1>
          <p className="text-xs text-muted">PDF, TXT, DOCX · Max 15 MB per file · Max 100 PDF pages · Max 10 documents per conversation.</p>
        </div>
        <label className="cursor-pointer rounded-lg bg-accent text-white text-xs font-medium px-4 py-2 flex items-center gap-1.5">
          <UploadCloud className="h-4 w-4" />
          {uploading ? "Uploading..." : "Upload"}
          <input type="file" accept=".pdf,.txt,.docx" onChange={onUpload} className="hidden" />
        </label>
      </div>

      {error && <div role="alert" className="text-xs text-red-500 border border-red-500/30 bg-red-500/10 rounded-lg p-2.5">{error}</div>}

      <div className="rounded-xl border border-line bg-surface overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="border-b border-line text-muted">
            <tr>
              <th className="p-3">Filename</th>
              <th className="p-3">Format</th>
              <th className="p-3">Size</th>
              <th className="p-3">Status</th>
              <th className="p-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {docs.length === 0 ? (
              <tr><td colSpan={5} className="p-4 text-center text-muted">No documents uploaded yet.</td></tr>
            ) : (
              docs.map((d) => (
                <tr key={d.id} className="border-b last:border-0 border-line">
                  <td className="p-3 font-medium">{d.filename}</td>
                  <td className="p-3 uppercase">{d.detected_format}</td>
                  <td className="p-3 font-mono">{(d.size_bytes / 1024).toFixed(1)} KB</td>
                  <td className="p-3 capitalize">{d.status}</td>
                  <td className="p-3 text-right space-x-2">
                    {d.status === "failed" && (
                      <button type="button" onClick={() => onRetry(d.id)} className="text-accent hover:underline">
                        Retry
                      </button>
                    )}
                    <button type="button" onClick={() => onDelete(d.id)} aria-label="Delete document" className="text-muted hover:text-red-500">
                      <Trash2 className="h-4 w-4 inline" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
