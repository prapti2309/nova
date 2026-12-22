import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { apiFetch } from "../lib/api";

interface LabProps {
  section: "models" | "datasets" | "training" | "experiments" | "checkpoints";
}

interface SectionPanel {
  label: string;
  endpoint: string;
}

const SECTION_PANELS: Record<LabProps["section"], SectionPanel[]> = {
  models: [
    { label: "Registered Models", endpoint: "/api/v1/lab/registry/models" },
    { label: "Model Versions", endpoint: "/api/v1/lab/registry/model-versions" },
    { label: "Filesystem Models", endpoint: "/api/v1/lab/models" },
  ],
  datasets: [
    { label: "Registered Datasets", endpoint: "/api/v1/lab/registry/datasets" },
    { label: "Model Evaluations", endpoint: "/api/v1/lab/registry/evaluations" },
    { label: "RAG Evaluation Reports (08D–08E.2)", endpoint: "/api/v1/lab/evaluations" },
  ],
  training: [
    { label: "Hardware Telemetry", endpoint: "/api/v1/lab/hardware/telemetry" },
    { label: "Training Jobs", endpoint: "/api/v1/lab/training/jobs" },
    { label: "System Status", endpoint: "/api/v1/lab/system" },
  ],
  experiments: [
    { label: "Registered Experiments", endpoint: "/api/v1/lab/registry/experiments" },
    { label: "Filesystem Experiments", endpoint: "/api/v1/lab/experiments" },
  ],
  checkpoints: [
    { label: "Registered Checkpoints", endpoint: "/api/v1/lab/registry/checkpoints" },
    { label: "Filesystem Checkpoints", endpoint: "/api/v1/lab/checkpoints" },
  ],
};

export function LabPage({ section }: LabProps) {
  const [results, setResults] = useState<Array<{ label: string; data?: unknown; error?: string }>>([]);
  const [loading, setLoading] = useState(true);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [actionResult, setActionResult] = useState<unknown>(null);

  // Action inputs
  const [expId, setExpId] = useState("");
  const [expName, setExpName] = useState("");
  const [targetId, setTargetId] = useState("");
  const [paramCount, setParamCount] = useState("114752");
  const [batchSize, setBatchSize] = useState("2");
  const [ctxLen, setCtxLen] = useState("64");
  const [device, setDevice] = useState("cpu");

  const load = async () => {
    setLoading(true);
    const panels = SECTION_PANELS[section];
    const settled = await Promise.all(
      panels.map(async (panel) => {
        try {
          const data = await apiFetch<unknown>(panel.endpoint);
          return { label: panel.label, data };
        } catch (err) {
          return {
            label: panel.label,
            error: err instanceof Error ? err.message : "Failed to load data.",
          };
        }
      })
    );
    setResults(settled);
    setLoading(false);
  };

  useEffect(() => {
    setActionMsg(null);
    setActionErr(null);
    setActionResult(null);
    let active = true;
    const run = async () => {
      if (!active) return;
      await load();
    };
    run();
    if (section !== "training") {
      return () => {
        active = false;
      };
    }
    const id = window.setInterval(run, 10000);
    return () => {
      active = false;
      window.clearInterval(id);
    };
  }, [section]);

  const runAction = async (label: string, fn: () => Promise<unknown>) => {
    setActionMsg(null);
    setActionErr(null);
    setActionResult(null);
    try {
      const res = await fn();
      setActionMsg(`${label} succeeded.`);
      setActionResult(res);
      await load();
    } catch (err) {
      setActionErr(err instanceof Error ? err.message : `${label} failed.`);
    }
  };

  const titleMap: Record<LabProps["section"], string> = {
    models: "Model Management & Versions",
    datasets: "Datasets & Evaluations",
    training: "Hardware Telemetry & Training Jobs",
    experiments: "Experiments",
    checkpoints: "Checkpoints",
  };

  return (
    <div className="flex-1 p-6 md:p-10 max-w-5xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-[11px] font-medium uppercase tracking-wider text-accent mb-1">
            LAB · Administrator Environment
          </div>
          <h1 className="text-xl font-medium">{titleMap[section]}</h1>
        </div>
        <button
          type="button"
          onClick={load}
          className="flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs hover:bg-subtle"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {/* Real CSRF-protected operational controls */}
      <div className="rounded-xl border border-line bg-surface p-4 space-y-3">
        <div className="text-xs font-medium uppercase tracking-wider text-muted">Operations</div>

        {section === "experiments" && (
          <div className="flex flex-wrap gap-2">
            <input
              value={expId}
              onChange={(e) => setExpId(e.target.value)}
              placeholder="Experiment ID (e.g. exp02)"
              className="rounded-lg border border-line bg-transparent px-3 py-1.5 text-xs"
            />
            <input
              value={expName}
              onChange={(e) => setExpName(e.target.value)}
              placeholder="Human-readable name"
              className="rounded-lg border border-line bg-transparent px-3 py-1.5 text-xs"
            />
            <button
              type="button"
              onClick={() =>
                runAction("Create experiment", () =>
                  apiFetch("/api/v1/lab/registry/experiments", {
                    method: "POST",
                    body: JSON.stringify({ id: expId.trim(), name: expName.trim() }),
                  })
                )
              }
              className="rounded-lg bg-accent px-3 py-1.5 text-xs font-medium text-white hover:opacity-90"
            >
              Create Experiment
            </button>
          </div>
        )}

        {section === "training" && (
          <div className="flex flex-wrap gap-2">
            <input value={paramCount} onChange={(e) => setParamCount(e.target.value)} placeholder="Params" className="w-28 rounded-lg border border-line bg-transparent px-3 py-1.5 text-xs" />
            <input value={batchSize} onChange={(e) => setBatchSize(e.target.value)} placeholder="Batch" className="w-20 rounded-lg border border-line bg-transparent px-3 py-1.5 text-xs" />
            <input value={ctxLen} onChange={(e) => setCtxLen(e.target.value)} placeholder="Ctx len" className="w-20 rounded-lg border border-line bg-transparent px-3 py-1.5 text-xs" />
            <select value={device} onChange={(e) => setDevice(e.target.value)} className="rounded-lg border border-line bg-surface px-3 py-1.5 text-xs">
              <option value="cpu">cpu</option>
              <option value="auto">auto</option>
              <option value="cuda">cuda</option>
            </select>
            <button
              type="button"
              onClick={() =>
                runAction("Resource preflight", () =>
                  apiFetch("/api/v1/lab/hardware/preflight", {
                    method: "POST",
                    body: JSON.stringify({
                      param_count: Number(paramCount),
                      batch_size: Number(batchSize),
                      context_length: Number(ctxLen),
                      requested_device: device,
                    }),
                  })
                )
              }
              className="rounded-lg bg-accent px-3 py-1.5 text-xs font-medium text-white hover:opacity-90"
            >
              Run Preflight
            </button>
          </div>
        )}

        {(section === "models" || section === "checkpoints" || section === "datasets") && (
          <div className="flex flex-wrap gap-2">
            <input
              value={targetId}
              onChange={(e) => setTargetId(e.target.value)}
              placeholder={
                section === "models"
                  ? "Model version ID"
                  : section === "checkpoints"
                  ? "Checkpoint ID"
                  : "Evaluation ID"
              }
              className="w-72 rounded-lg border border-line bg-transparent px-3 py-1.5 text-xs"
            />
            <button
              type="button"
              onClick={() => {
                const id = targetId.trim();
                if (!id) return;
                if (section === "models") {
                  runAction("Promote model version", () =>
                    apiFetch(`/api/v1/lab/registry/model-versions/${encodeURIComponent(id)}/promote`, { method: "POST" })
                  );
                } else if (section === "checkpoints") {
                  runAction("Verify checkpoint SHA-256", () =>
                    apiFetch(`/api/v1/lab/registry/checkpoints/${encodeURIComponent(id)}/verify`, { method: "POST" })
                  );
                } else {
                  runAction("Archive evaluation", () =>
                    apiFetch(`/api/v1/lab/registry/evaluations/${encodeURIComponent(id)}/archive`, { method: "POST" })
                  );
                }
              }}
              className="rounded-lg bg-accent px-3 py-1.5 text-xs font-medium text-white hover:opacity-90"
            >
              {section === "models" ? "Promote Version" : section === "checkpoints" ? "Verify SHA-256" : "Archive Evaluation"}
            </button>
          </div>
        )}

        {actionMsg && <div className="text-xs text-emerald-600 dark:text-emerald-400">{actionMsg}</div>}
        {actionErr && <div role="alert" className="text-xs text-red-500">{actionErr}</div>}
        {actionResult !== null && (
          <pre className="rounded-lg border border-line bg-subtle p-3 text-[11px] font-mono overflow-x-auto">
            {JSON.stringify(actionResult, null, 2)}
          </pre>
        )}
      </div>

      {loading && <div className="text-xs text-muted">Loading real LAB data...</div>}

      {!loading && (
        <div className="space-y-4">
          {results.map((item) => (
            <section key={item.label} className="space-y-1.5">
              <h2 className="text-xs font-medium uppercase tracking-wider text-muted">{item.label}</h2>
              {item.error ? (
                <div role="alert" className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-500">
                  {item.error}
                </div>
              ) : (
                <pre className="rounded-xl border border-line bg-surface p-4 text-xs font-mono overflow-x-auto leading-relaxed">
                  {JSON.stringify(item.data, null, 2)}
                </pre>
              )}
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
