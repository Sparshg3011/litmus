"use client";

import { useEffect, useRef, useState } from "react";
import { ADHOC, API } from "../lib";
import { RunDisplay, useRun } from "../runview";

export default function Byo() {
  const [pdf, setPdf] = useState<File | null>(null);
  const [dataset, setDataset] = useState<File | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const run = useRun();
  const esRef = useRef<EventSource | null>(null);

  // close the stream if the user navigates away mid-run
  useEffect(() => () => esRef.current?.close(), []);

  const submit = async () => {
    if (!pdf || !dataset || running) return;
    setError("");
    run.reset();
    setRunning(true);
    run.log("uploading paper + dataset…");
    const fd = new FormData();
    fd.append("pdf", pdf);
    fd.append("dataset", dataset);
    try {
      const res = await fetch(`${API}/api/reproduce_adhoc`, { method: "POST", body: fd });
      if (!res.ok) {
        const detail = res.status === 413 ? "file too large" : "the paper must be a .pdf";
        setError(`upload rejected — ${detail}`);
        setRunning(false);
        return;
      }
      const { run_id } = await res.json();
      const es = new EventSource(`${API}/api/stream/${run_id}`);
      esRef.current = es;
      es.onmessage = (m) => {
        const ev = JSON.parse(m.data);
        if (ev.stage === "done") es.close();
        else run.apply(ev);
      };
      es.onerror = () => {
        es.close();
        if (!run.verdict) run.apply({ stage: "crashed", error: "connection lost" });
      };
    } catch {
      setError("could not reach the backend");
      setRunning(false);
    }
  };

  const startOver = () => {
    esRef.current?.close();
    run.reset();
    setRunning(false);
    setError("");
  };

  const field =
    "block w-full rounded-lg border border-zinc-300 bg-zinc-50 px-3.5 py-2.5 text-sm text-zinc-700 file:mr-3 file:rounded-md file:border-0 file:bg-zinc-200 file:px-3 file:py-1.5 file:text-xs file:text-zinc-700 hover:file:bg-zinc-300";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-zinc-900">bring your own paper</h1>
        <p className="mt-1.5 max-w-2xl text-sm text-zinc-600">
          Upload a paper PDF and its dataset, and watch the agent extract the claim and try to
          reproduce it. This is <span className="text-zinc-900">unverified</span> — there is no
          hand-checked ground truth, so it reports what the paper claims versus what the pipeline
          recovered, rather than a trustworthy verdict. The eight-paper{" "}
          <span className="text-zinc-900">benchmark</span> is the graded story; this is exploration.
        </p>
      </div>

      {!ADHOC ? (
        <div className="rounded-xl border border-zinc-200 bg-white p-5 text-sm text-zinc-600">
          <p className="text-zinc-900">No backend is connected here.</p>
          <p className="mt-2">
            This build has no reproduction backend configured, so it cannot run uploads. Point it at
            a deployed backend by setting <code className="text-zinc-900">NEXT_PUBLIC_API_BASE</code>,
            or run it locally:
          </p>
          <pre className="mt-3 overflow-x-auto rounded-lg border border-zinc-200 bg-zinc-50 p-3 font-mono text-xs leading-6 text-zinc-600">
{`python -m uvicorn api.main:app --port 8000
npm --prefix web run dev   # then open the "your paper" tab`}
          </pre>
        </div>
      ) : !running ? (
        <div className="max-w-xl space-y-4 rounded-xl border border-zinc-200 bg-white p-5">
          <label className="block space-y-1.5">
            <span className="text-[11px] uppercase tracking-wider text-zinc-500">paper (.pdf)</span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => setPdf(e.target.files?.[0] ?? null)}
              className={field}
            />
          </label>
          <label className="block space-y-1.5">
            <span className="text-[11px] uppercase tracking-wider text-zinc-500">
              dataset (.csv / .data)
            </span>
            <input
              type="file"
              accept=".csv,.data,.txt,text/csv"
              onChange={(e) => setDataset(e.target.files?.[0] ?? null)}
              className={field}
            />
          </label>
          {error && <p className="text-sm text-rose-600">{error}</p>}
          <button
            onClick={submit}
            disabled={!pdf || !dataset}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-300 px-3 py-1.5 text-sm text-indigo-600 transition-colors hover:border-indigo-300 hover:bg-indigo-50 disabled:cursor-not-allowed disabled:border-zinc-200 disabled:text-zinc-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500/40 focus-visible:ring-offset-2 focus-visible:ring-offset-white"
          >
            reproduce <span aria-hidden>→</span>
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          <RunDisplay title={pdf?.name ?? "your paper"} run={run} />
          {run.verdict && (
            <button
              onClick={startOver}
              className="text-sm text-indigo-600 transition-colors hover:text-indigo-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500/40"
            >
              ← reproduce another paper
            </button>
          )}
        </div>
      )}
    </div>
  );
}
