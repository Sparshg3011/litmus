"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Paper, Summary, loadJSON, verdictStripe } from "./lib";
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
        <div className="rounded-xl border border-zinc-200 bg-white p-6">
          <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            reproduction bench
          </p>
          <p className="mt-2 flex flex-wrap items-baseline gap-x-2.5 gap-y-1 text-lg text-zinc-700 [text-wrap:balance]">
            <span className="font-mono text-4xl font-semibold tabular-nums text-zinc-900">
              {summary.reproduced}
              <span className="text-zinc-400">/{summary.total}</span>
            </span>{" "}
            recovers the reported result within tolerance
          </p>
          <p className="mt-3 text-sm text-zinc-500">
            claim extraction matched the curated ground truth on{" "}
            <span className="font-mono tabular-nums text-zinc-700">
              {summary.extraction_agreement}/{summary.total}
            </span>
          </p>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {papers.map((p) => (
          <div
            key={p.id}
            className={`group/card flex flex-col rounded-l-none rounded-r-xl border border-l-2 border-zinc-200 bg-white p-5 transition-colors duration-200 hover:border-zinc-300 ${
              verdictStripe[p.latest?.verdict ?? ""] ?? "border-l-zinc-300"
            }`}
          >
            <div className="flex items-start justify-between gap-3">
              <h2 className="text-[15px] font-medium leading-snug text-zinc-900 [text-wrap:balance]">
                {p.title}
              </h2>
              {p.latest && <Badge verdict={p.latest.verdict} />}
            </div>
            <p className="mt-1.5 text-xs text-zinc-500">{p.authors}</p>

            <div className="mt-4 rounded-lg border border-zinc-200 bg-zinc-50 px-3.5 py-3">
              <p className="text-[11px] font-medium uppercase leading-snug tracking-wider text-zinc-500 [text-wrap:balance]">
                {p.claim.metric}
              </p>
              <p className="mt-1.5 flex items-baseline gap-1.5 font-mono tabular-nums">
                <span className="text-xl font-semibold text-zinc-900">{p.claim.value}</span>
                <span className="text-sm text-zinc-400">± {p.claim.tolerance}</span>
              </p>
            </div>

            <div className="mt-auto pt-4">
              <Link
                href={`/run/${p.id}`}
                className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-300 px-3 py-1.5 text-sm text-indigo-600 transition-colors hover:border-indigo-300 hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500/40 focus-visible:ring-offset-2 focus-visible:ring-offset-white"
              >
                reproduce
                <span className="transition-transform group-hover/card:translate-x-0.5" aria-hidden>
                  →
                </span>
              </Link>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
