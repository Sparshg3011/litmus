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

  useEffect(() => {
    loadJSON<Paper[]>("/api/papers", "/data/papers.json").then((all) =>
      setPaper((all ?? []).find((p) => p.id === paperId) ?? null),
    );
  }, [paperId]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    // static demo: replay a recorded run on a timer so it looks live
    if (STATIC) {
      let timer: ReturnType<typeof setTimeout>;
      run.log("replaying a recorded run…");
      loadJSON<RunEvent[]>("", `/data/replay/${paperId}.json`).then((events) => {
        const evs = events ?? [];
        let i = 0;
        const tick = () => {
          if (i >= evs.length) return;
          const ev = evs[i++];
          run.apply(ev);
          const pause = ev.stage === "running" ? 1400 : ev.stage === "extracting" ? 900 : 650;
          if (i < evs.length) timer = setTimeout(tick, pause);
        };
        timer = setTimeout(tick, 400);
      });
      return () => clearTimeout(timer);
    }

    // live: drive a real reproduction over server-sent events
    let es: EventSource;
    run.log("starting run…");
    fetch(`${API}/api/reproduce/${paperId}`, { method: "POST" })
      .then((r) => r.json())
      .then(({ run_id }) => {
        es = new EventSource(`${API}/api/stream/${run_id}`);
        es.onmessage = (m) => {
          const ev = JSON.parse(m.data);
          if (ev.stage === "done") es.close();
          else run.apply(ev);
        };
        es.onerror = () => es.close();
      });
    return () => es?.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paperId]);

  return <RunDisplay title={paper?.title ?? paperId} authors={paper?.authors} run={run} />;
}
