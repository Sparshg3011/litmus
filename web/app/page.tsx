"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Paper, Summary, loadJSON } from "./lib";
import { Badge } from "./components";

export default function Bench() {
  const [papers, setPapers] = useState<Paper[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);

  useEffect(() => {
    loadJSON<Paper[]>("/api/papers", "/data/papers.json").then((p) => setPapers(p ?? []));
    loadJSON<Summary>("/api/summary", "/data/summary.json").then(setSummary);
  }, []);

  return (
    <div className="space-y-8">
      {summary && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6">
          <p className="text-2xl font-semibold text-slate-100">
            recovers the reported result on {summary.reproduced}/{summary.total} papers
            within tolerance
          </p>
          <p className="mt-1 text-sm text-slate-400">
            claim extraction matched the curated ground truth on{" "}
            {summary.extraction_agreement}/{summary.total}
          </p>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {papers.map((p) => (
          <div key={p.id} className="flex flex-col rounded-xl border border-slate-800 bg-slate-900/40 p-5">
            <div className="flex items-start justify-between gap-3">
              <h2 className="text-sm font-medium leading-snug text-slate-100">{p.title}</h2>
              {p.latest && <Badge verdict={p.latest.verdict} />}
            </div>
            <p className="mt-1 text-xs text-slate-500">{p.authors}</p>
            <p className="mt-3 font-mono text-sm text-slate-300">
              {p.claim.metric} = {p.claim.value}{" "}
              <span className="text-slate-500">± {p.claim.tolerance}</span>
            </p>
            <div className="mt-auto pt-4">
              <Link
                href={`/run/${p.id}`}
                className="inline-block rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-200 hover:bg-slate-800"
              >
                reproduce →
              </Link>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
