"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { API, Paper, RunEvent, STATIC, loadJSON } from "../../lib";
import { Badge } from "../../components";

type Extracted = { metric: string; value: number; method: string; evidence?: string };

const STAGES = ["extract", "generate", "run", "verify"] as const;

export default function RunView() {
  const { paperId } = useParams<{ paperId: string }>();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [claim, setClaim] = useState<Extracted | null>(null);
  const [lines, setLines] = useState<string[]>([]);
  const [stage, setStage] = useState<string>("extract");
  const [attempt, setAttempt] = useState(0);
  const [recovered, setRecovered] = useState<number | null>(null);
  const [verdict, setVerdict] = useState<string | null>(null);
  const started = useRef(false);
  const logEnd = useRef<HTMLDivElement>(null);

  const log = (s: string) => setLines((prev) => [...prev, s]);

  useEffect(() => {
    loadJSON<Paper[]>("/api/papers", "/data/papers.json").then((all) =>
      setPaper((all ?? []).find((p) => p.id === paperId) ?? null),
    );
  }, [paperId]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;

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
        log(`official verdict: ${ev.verdict} (claimed ${ev.claimed} ± ${ev.tolerance})`);
      } else if (ev.stage === "crashed") {
        setVerdict("error");
        log(`run crashed: ${ev.error}`);
      }
    };

    // static demo: replay a recorded run on a timer so it looks live
    if (STATIC) {
      let timer: ReturnType<typeof setTimeout>;
      log("replaying a recorded run…");
      loadJSON<RunEvent[]>("", `/data/replay/${paperId}.json`).then((events) => {
        const evs = events ?? [];
        let i = 0;
        const tick = () => {
          if (i >= evs.length) return;
          const ev = evs[i++];
          apply(ev);
          const pause = ev.stage === "running" ? 1400 : ev.stage === "extracting" ? 900 : 650;
          if (i < evs.length) timer = setTimeout(tick, pause);
        };
        timer = setTimeout(tick, 400);
      });
      return () => clearTimeout(timer);
    }

    // live: drive a real reproduction over server-sent events
    let es: EventSource;
    log("starting run…");
    fetch(`${API}/api/reproduce/${paperId}`, { method: "POST" })
      .then((r) => r.json())
      .then(({ run_id }) => {
        es = new EventSource(`${API}/api/stream/${run_id}`);
        es.onmessage = (m) => {
          const ev = JSON.parse(m.data);
          if (ev.stage === "done") es.close();
          else apply(ev);
        };
        es.onerror = () => es.close();
      });
    return () => es?.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paperId]);

  useEffect(() => logEnd.current?.scrollIntoView({ behavior: "smooth" }), [lines]);

  const stageIdx = STAGES.indexOf(stage as (typeof STAGES)[number]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-slate-100">{paper?.title ?? paperId}</h1>
        <p className="text-xs text-slate-500">{paper?.authors}</p>
      </div>

      <div className="flex items-center gap-2 text-sm">
        {STAGES.map((s, i) => (
          <div key={s} className="flex items-center gap-2">
            <span
              className={`rounded-full border px-3 py-1 ${
                i < stageIdx || verdict
                  ? "border-emerald-500/40 text-emerald-400"
                  : i === stageIdx
                    ? "border-sky-500/50 text-sky-300"
                    : "border-slate-800 text-slate-600"
              }`}
            >
              {s}
              {s !== "extract" && attempt > 0 ? ` ${attempt}` : ""}
            </span>
            {i < STAGES.length - 1 && <span className="text-slate-700">→</span>}
          </div>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-[260px,1fr]">
        <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
          <p className="text-xs uppercase tracking-wide text-slate-500">extracted claim</p>
          {claim ? (
            <dl className="mt-3 space-y-2 text-sm">
              <div>
                <dt className="text-slate-500">metric</dt>
                <dd className="text-slate-200">{claim.metric}</dd>
              </div>
              <div>
                <dt className="text-slate-500">claimed</dt>
                <dd className="font-mono text-slate-100">{claim.value}</dd>
              </div>
              <div>
                <dt className="text-slate-500">method</dt>
                <dd className="text-slate-300">{claim.method}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-3 animate-pulse text-sm text-slate-600">reading the pdf…</p>
          )}
        </div>

        <div className="h-80 overflow-y-auto rounded-xl border border-slate-800 bg-slate-900/60 p-4 font-mono text-xs leading-6 text-slate-300">
          {lines.map((l, i) => (
            <div key={i}>{l}</div>
          ))}
          {!verdict && <div className="animate-pulse text-slate-600">▍</div>}
          <div ref={logEnd} />
        </div>
      </div>

      {verdict && (
        <div className="flex items-center gap-4 rounded-xl border border-slate-800 bg-slate-900/40 p-4">
          <Badge verdict={verdict} />
          <p className="text-sm text-slate-300">
            claimed <span className="font-mono">{paper?.claim.value}</span>
            {recovered != null && (
              <>
                {" "}→ recovered <span className="font-mono">{recovered.toFixed(3)}</span>
              </>
            )}
            {attempt > 0 && <span className="text-slate-500"> · {attempt} attempt(s)</span>}
          </p>
        </div>
      )}
    </div>
  );
}
