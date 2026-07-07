import json
from pathlib import Path

from fastapi import HTTPException

import bench
from agent import config
from api import main as api
from bench.summary import rebuild

WEB_DATA = config.ROOT / "web" / "public" / "data"


def build_replay(record: dict) -> list:
    """Reconstruct the live event stream from a stored record, so the deployed
    run view can replay a real run without a backend."""
    events = [
        {"stage": "extracting"},
        {"stage": "extracted", "claim": record["extracted"]},
    ]
    for a in record["attempts"]:
        run_dir = Path(a["run_dir"]) if a.get("run_dir") else None
        code = stderr = ""
        if run_dir and run_dir.exists():
            code = (run_dir / "pipeline.py").read_text() if (run_dir / "pipeline.py").exists() else ""
            stderr = (run_dir / "stderr.txt").read_text() if (run_dir / "stderr.txt").exists() else ""
        events.append({"stage": "generating", "attempt": a["n"]})
        events.append({"stage": "running", "attempt": a["n"], "lines": len(code.splitlines())})
        events.append({
            "stage": "attempt_done", "attempt": a["n"], "exit_code": a["exit_code"],
            "recovered": a["recovered"], "verdict": a["verdict"], "stderr_tail": stderr[-600:],
        })
    events.append({
        "stage": "verdict", "verdict": record["verdict"],
        "claimed": record["target_value"], "tolerance": record["tolerance"],
    })
    return events


def export():
    rebuild()  # refresh results/summary.json from the latest records
    papers = bench.load_papers()
    for sub in ("attempts", "replay"):
        (WEB_DATA / sub).mkdir(parents=True, exist_ok=True)

    (WEB_DATA / "papers.json").write_text(json.dumps(api.papers(), indent=2))
    (WEB_DATA / "summary.json").write_text(json.dumps(api.summary(), indent=2))

    # only current, current-schema runs — keeps the demo's results table clean
    runs = [r for r in api.runs() if "extraction_match" in r and r["paper_id"] in papers]
    (WEB_DATA / "runs.json").write_text(json.dumps(runs, indent=2))

    for r in runs:
        for a in r["attempts"]:
            try:
                detail = api.attempt_detail(r["record"], a["n"])
            except HTTPException:
                continue
            (WEB_DATA / "attempts" / f"{r['record']}__{a['n']}.json").write_text(json.dumps(detail))

    latest = {}
    for r in runs:  # runs is newest-first, so the first per paper is the latest
        latest.setdefault(r["paper_id"], r)
    for pid, r in latest.items():
        (WEB_DATA / "replay" / f"{pid}.json").write_text(json.dumps(build_replay(r), indent=2))

    print(f"exported {len(runs)} runs and {len(latest)} replays to {WEB_DATA}")


if __name__ == "__main__":
    export()
