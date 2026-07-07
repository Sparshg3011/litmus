"use client";

import { useEffect, useState } from "react";
import { RunRecord, loadJSON } from "../lib";
import { Badge } from "../components";

type Detail = { code: string; stdout: string; stderr: string };

export default function Results() {
  const [records, setRecords] = useState<RunRecord[]>([]);
  const [open, setOpen] = useState<string | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [detailKey, setDetailKey] = useState("");

  useEffect(() => {
    loadJSON<RunRecord[]>("/api/runs", "/data/runs.json").then((r) => setRecords(r ?? []));
  }, []);

  const loadDetail = (record: string, n: number) => {
    setDetailKey(`${record}:${n}`);
    setDetail(null);
    loadJSON<Detail>(`/api/runs/${record}/attempts/${n}`, `/data/attempts/${record}__${n}.json`).then(
      setDetail,
    );
  };

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold text-slate-100">all runs</h1>
      <div className="overflow-hidden rounded-xl border border-slate-800">
        <table className="w-full text-sm">
          <thead className="bg-slate-900 text-left text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-4 py-3">paper</th>
              <th className="px-4 py-3">verdict</th>
              <th className="px-4 py-3">claimed</th>
              <th className="px-4 py-3">recovered</th>
              <th className="px-4 py-3">tries</th>
              <th className="px-4 py-3">when</th>
            </tr>
          </thead>
          <tbody>
            {records.map((r) => {
              const last = r.attempts[r.attempts.length - 1];
              return (
                <>
                  <tr
                    key={r.record}
                    onClick={() => setOpen(open === r.record ? null : r.record)}
                    className="cursor-pointer border-t border-slate-800/60 hover:bg-slate-900/50"
                  >
                    <td className="px-4 py-3 text-slate-200">{r.paper_id}</td>
                    <td className="px-4 py-3"><Badge verdict={r.verdict} /></td>
                    <td className="px-4 py-3 font-mono">{r.target_value}</td>
                    <td className="px-4 py-3 font-mono">
                      {last?.recovered != null ? last.recovered.toFixed(3) : "—"}
                    </td>
                    <td className="px-4 py-3">{r.attempts.length}</td>
                    <td className="px-4 py-3 text-slate-500">{r.started.slice(0, 16)}</td>
                  </tr>
                  {open === r.record && (
                    <tr key={`${r.record}-detail`} className="border-t border-slate-800/60 bg-slate-900/30">
                      <td colSpan={6} className="px-4 py-4">
                        <div className="mb-3 flex flex-wrap items-center gap-2">
                          {!r.extraction_match && (
                            <span className="text-xs text-amber-400">
                              extraction disagreed with the manifest
                            </span>
                          )}
                          {r.attempts.map((a) => (
                            <button
                              key={a.n}
                              onClick={() => loadDetail(r.record, a.n)}
                              className={`rounded-lg border px-2.5 py-1 text-xs ${
                                detailKey === `${r.record}:${a.n}`
                                  ? "border-sky-500/60 text-sky-300"
                                  : "border-slate-700 text-slate-300 hover:bg-slate-800"
                              }`}
                            >
                              attempt {a.n} · {a.verdict.replace("_", " ")}
                            </button>
                          ))}
                        </div>
                        {detailKey.startsWith(r.record) && detail && (
                          <div className="grid gap-3 lg:grid-cols-2">
                            <pre className="max-h-72 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-slate-300">
                              {detail.code || "(no code kept)"}
                            </pre>
                            <pre className="max-h-72 overflow-auto rounded-lg bg-slate-950 p-3 text-xs text-slate-400">
                              {detail.stdout || detail.stderr || "(no logs kept)"}
                            </pre>
                          </div>
                        )}
                      </td>
                    </tr>
                  )}
                </>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
