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
      <h1 className="text-lg font-semibold text-zinc-900">results</h1>
      <div className="overflow-hidden rounded-xl border border-zinc-200">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-zinc-100 text-left text-[11px] uppercase tracking-wider text-zinc-500">
              <tr>
                <th className="px-4 py-3 font-medium">paper</th>
                <th className="px-4 py-3 font-medium">verdict</th>
                <th className="px-4 py-3 font-medium">claimed</th>
                <th className="px-4 py-3 font-medium">recovered</th>
                <th className="px-4 py-3 font-medium">tries</th>
                <th className="px-4 py-3 font-medium">when</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => {
                const last = r.attempts[r.attempts.length - 1];
                const isOpen = open === r.record;
                return (
                  <>
                    <tr
                      key={r.record}
                      onClick={() => setOpen(isOpen ? null : r.record)}
                      className={`cursor-pointer border-t border-zinc-200 transition-colors hover:bg-zinc-50 ${
                        isOpen ? "bg-zinc-50" : ""
                      }`}
                    >
                      <td className="px-4 py-3 text-zinc-800">{r.paper_id}</td>
                      <td className="px-4 py-3"><Badge verdict={r.verdict} /></td>
                      <td className="px-4 py-3 font-mono tabular-nums text-zinc-700">{r.target_value}</td>
                      <td className="px-4 py-3 font-mono tabular-nums text-zinc-900">
                        {last?.recovered != null ? last.recovered.toFixed(3) : <span className="text-zinc-400">—</span>}
                      </td>
                      <td className="px-4 py-3 text-zinc-700">{r.attempts.length}</td>
                      <td className="px-4 py-3 text-zinc-500">{r.started.slice(0, 16)}</td>
                    </tr>
                    {isOpen && (
                      <tr key={`${r.record}-detail`} className="border-t border-zinc-200 bg-zinc-50">
                        <td colSpan={6} className="px-4 py-4">
                          <div className="mb-3 flex flex-wrap items-center gap-2">
                            {!r.extraction_match && (
                              <span className="text-xs text-amber-700">
                                extraction disagreed with the manifest
                              </span>
                            )}
                            {r.attempts.map((a) => (
                              <button
                                key={a.n}
                                onClick={() => loadDetail(r.record, a.n)}
                                className={`rounded-lg border bg-white px-2.5 py-1 text-xs transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500/40 ${
                                  detailKey === `${r.record}:${a.n}`
                                    ? "border-indigo-300 text-indigo-600"
                                    : "border-zinc-300 text-zinc-600 hover:bg-zinc-100"
                                }`}
                              >
                                attempt {a.n} · {a.verdict.replace("_", " ")}
                              </button>
                            ))}
                          </div>
                          {detailKey.startsWith(r.record) && detail && (
                            <div className="grid gap-3 lg:grid-cols-2">
                              <pre className="max-h-72 overflow-auto rounded-lg border border-zinc-200 bg-white p-3 text-xs leading-6 text-zinc-700">
                                {detail.code || "(no code kept)"}
                              </pre>
                              <pre className="max-h-72 overflow-auto rounded-lg border border-zinc-200 bg-white p-3 text-xs leading-6 text-zinc-500">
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
    </div>
  );
}
