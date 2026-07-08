"use client";

import { useEffect, useRef, useState } from "react";
import { RunEvent, verdictStripe } from "./lib";
import { Badge } from "./components";

export type Extracted = { metric: string; value: number; method: string; evidence?: string };

const STAGES = ["extract", "generate", "run", "verify"] as const;

export function useRun() {
  const [claim, setClaim] = useState<Extracted | null>(null);
  const [lines, setLines] = useState<string[]>([]);
  const [stage, setStage] = useState<string>("extract");
  const [attempt, setAttempt] = useState(0);
  const [recovered, setRecovered] = useState<number | null>(null);
  const [verdict, setVerdict] = useState<string | null>(null);
  const [claimed, setClaimed] = useState<number | null>(null);
  const [verified, setVerified] = useState(true);

  const log = (s: string) => setLines((p) => [...p, s]);

  const reset = () => {
    setClaim(null);
    setLines([]);
    setStage("extract");
    setAttempt(0);
    setRecovered(null);
    setVerdict(null);
    setClaimed(null);
    setVerified(true);
  };

  const apply = (ev: RunEvent) => {
    if (ev.stage === "extracting") {
      setStage("extract");
      log("reading the paper, extracting the claim…");
    } else if (ev.stage === "extracted") {
      const c = ev.claim as Extracted;
      setClaim(c);
      log(`claim: ${c.metric} = ${c.value}`);
    } else if (ev.stage === "generating") {
      setStage("generate");
      setAttempt(ev.attempt as number);
      log(`attempt ${ev.attempt}: writing the pipeline…`);
    } else if (ev.stage === "running") {
      setStage("run");
      log(`attempt ${ev.attempt}: running ${ev.lines} lines in the sandbox…`);
    } else if (ev.stage === "attempt_done") {
      const got = ev.recovered != null ? (ev.recovered as number).toFixed(3) : "nothing";
      log(`attempt ${ev.attempt}: exit ${ev.exit_code}, recovered ${got} → ${ev.verdict}`);
      if (ev.recovered != null) setRecovered(ev.recovered as number);
      const err = ev.stderr_tail as string | undefined;
      if (err) err.trim().split("\n").slice(-3).forEach((l) => log(`  ${l}`));
    } else if (ev.stage === "verdict") {
      setStage("verify");
      setVerdict(ev.verdict as string);
      setClaimed(ev.claimed as number);
      if (ev.verified === false) setVerified(false);
      const lead = ev.verified === false ? "against the paper's own claim" : "official verdict";
      log(`${lead}: ${ev.verdict} (claimed ${ev.claimed} ± ${ev.tolerance})`);
    } else if (ev.stage === "crashed") {
      setVerdict("error");
      log(`run crashed: ${ev.error}`);
    }
  };

  return { claim, lines, stage, attempt, recovered, verdict, claimed, verified, log, apply, reset };
}

export function RunDisplay({
  title,
  authors,
  run,
}: {
  title: string;
  authors?: string;
  run: ReturnType<typeof useRun>;
}) {
  const { claim, lines, stage, attempt, recovered, verdict, claimed, verified } = run;
  const logEnd = useRef<HTMLDivElement>(null);
  useEffect(() => logEnd.current?.scrollIntoView({ behavior: "smooth" }), [lines]);
  const stageIdx = STAGES.indexOf(stage as (typeof STAGES)[number]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-zinc-900">{title}</h1>
        {authors && <p className="text-xs text-zinc-500">{authors}</p>}
      </div>

      <div className="flex items-center gap-2 text-sm">
        {STAGES.map((s, i) => {
          const done = i < stageIdx || verdict;
          const current = i === stageIdx && !verdict;
          return (
            <div key={s} className="flex items-center gap-2">
              <span
                className={`inline-flex items-center rounded-full border px-3 py-1 transition-colors ${
                  current
                    ? "border-indigo-300 text-indigo-600"
                    : done
                      ? "border-teal-300 text-teal-700"
                      : "border-zinc-200 text-zinc-400"
                }`}
              >
                {current && (
                  <span
                    className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-indigo-500 motion-safe:animate-pulse"
                    aria-hidden
                  />
                )}
                {s}
                {s !== "extract" && attempt > 0 ? ` ${attempt}` : ""}
              </span>
              {i < STAGES.length - 1 && <span className="text-zinc-300">→</span>}
            </div>
          );
        })}
      </div>

      <div className="grid gap-4 lg:grid-cols-[260px,1fr]">
        <div className="rounded-xl border border-zinc-200 bg-white p-4">
          <p className="text-[11px] uppercase tracking-wider text-zinc-500">extracted claim</p>
          {claim ? (
            <dl className="mt-3 space-y-2 text-sm">
              <div>
                <dt className="text-[11px] uppercase tracking-wide text-zinc-500">metric</dt>
                <dd className="text-zinc-800">{claim.metric}</dd>
              </div>
              <div>
                <dt className="text-[11px] uppercase tracking-wide text-zinc-500">claimed</dt>
                <dd className="font-mono tabular-nums text-zinc-900">{claim.value}</dd>
              </div>
              <div>
                <dt className="text-[11px] uppercase tracking-wide text-zinc-500">method</dt>
                <dd className="text-zinc-700">{claim.method}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-3 text-sm text-zinc-400 motion-safe:animate-pulse">reading the pdf…</p>
          )}
        </div>

        <div className="h-80 overflow-y-auto rounded-xl border border-zinc-200 bg-zinc-50 p-4 font-mono text-xs leading-6 text-zinc-600">
          <p className="mb-2 text-[10px] uppercase tracking-wider text-zinc-400">sandbox</p>
          {lines.map((l, i) => (
            <div key={i}>{l}</div>
          ))}
          {!verdict && <div className="text-indigo-500 motion-safe:animate-pulse">▍</div>}
          <div ref={logEnd} />
        </div>
      </div>

      {verdict && (
        <div
          className={`flex flex-wrap items-center gap-x-4 gap-y-1 rounded-l-none rounded-r-xl border border-l-2 border-zinc-200 bg-white p-4 ${
            verdictStripe[verdict] ?? "border-l-zinc-300"
          }`}
        >
          <Badge verdict={verdict} />
          <p className="text-sm text-zinc-700">
            claimed <span className="font-mono tabular-nums text-zinc-900">{claimed}</span>
            {recovered != null && (
              <>
                {" "}→ recovered{" "}
                <span className="font-mono tabular-nums text-zinc-900">{recovered.toFixed(3)}</span>
              </>
            )}
            {attempt > 0 && <span className="text-zinc-500"> · {attempt} attempt(s)</span>}
          </p>
          {!verified && (
            <span className="text-xs text-zinc-500">
              unverified — no hand-checked reference, target extracted from the paper
            </span>
          )}
        </div>
      )}
    </div>
  );
}
