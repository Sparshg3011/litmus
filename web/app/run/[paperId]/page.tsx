"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { API, Paper, RunEvent, STATIC, loadJSON } from "../../lib";
import { RunDisplay, useRun } from "../../runview";

export default function RunPage() {
  const { paperId } = useParams<{ paperId: string }>();
  const [paper, setPaper] = useState<Paper | null>(null);
  const run = useRun();
  const started = useRef(false);
  const cancelled = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const es = useRef<EventSource>();

  useEffect(() => {
    loadJSON<Paper[]>("/api/papers", "/data/papers.json").then((all) =>
      setPaper((all ?? []).find((p) => p.id === paperId) ?? null),
    );
  }, [paperId]);

  useEffect(() => {
    // start the run once (Strict Mode mounts effects twice in dev), but always
    // register a cleanup so the timer / stream is torn down on unmount — the
    // async callbacks re-check `cancelled` before touching a dead component.
    cancelled.current = false;
    if (!started.current) {
      started.current = true;

      if (STATIC) {
        // static demo: replay a recorded run on a timer so it looks live
        run.log("replaying a recorded run…");
        loadJSON<RunEvent[]>("", `/data/replay/${paperId}.json`).then((events) => {
          if (cancelled.current) return;
          const evs = events ?? [];
          let i = 0;
          const tick = () => {
            if (cancelled.current || i >= evs.length) return;
            const ev = evs[i++];
            run.apply(ev);
            const pause = ev.stage === "running" ? 1400 : ev.stage === "extracting" ? 900 : 650;
            if (i < evs.length) timer.current = setTimeout(tick, pause);
          };
          timer.current = setTimeout(tick, 400);
        });
      } else {
        // live: drive a real reproduction over server-sent events
        run.log("starting run…");
        fetch(`${API}/api/reproduce/${paperId}`, { method: "POST" })
          .then((r) => r.json())
          .then(({ run_id }) => {
            if (cancelled.current) return;
            const source = new EventSource(`${API}/api/stream/${run_id}`);
            es.current = source;
            source.onmessage = (m) => {
              const ev = JSON.parse(m.data);
              if (ev.stage === "done") source.close();
              else run.apply(ev);
            };
            source.onerror = () => source.close();
          });
      }
    }

    return () => {
      cancelled.current = true;
      clearTimeout(timer.current);
      es.current?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paperId]);

  return <RunDisplay title={paper?.title ?? paperId} authors={paper?.authors} run={run} />;
}
