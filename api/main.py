import json
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

import bench
from agent import config
from api.manager import manager

app = FastAPI(title="Litmus")

# localhost for dev, plus any deployed frontend origins from CORS_ORIGINS
origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
origins += [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


def latest_verdicts():
    latest = {}
    rec_dir = config.RESULTS_DIR / "records"
    if rec_dir.exists():
        for f in sorted(rec_dir.glob("*.json")):
            data = json.loads(f.read_text())
            latest[data["paper_id"]] = {
                "verdict": data["verdict"],
                "started": data["started"],
                "record": f.stem,
            }
    return latest


@app.get("/api/papers")
def papers():
    latest = latest_verdicts()
    return [
        {
            "id": pid,
            "title": p["title"],
            "authors": p["authors"],
            "claim": p["claim"],
            "latest": latest.get(pid),
        }
        for pid, p in bench.load_papers().items()
    ]


@app.get("/api/summary")
def summary():
    f = config.RESULTS_DIR / "summary.json"
    if not f.exists():
        raise HTTPException(404, "no bench run yet")
    return json.loads(f.read_text())


@app.get("/api/runs")
def runs():
    # one row per paper — the latest run of each benchmark paper, newest first
    rec_dir = config.RESULTS_DIR / "records"
    if not rec_dir.exists():
        return []
    papers = bench.load_papers()
    latest = {}
    for f in rec_dir.glob("*.json"):
        data = json.loads(f.read_text())
        pid = data.get("paper_id")
        if pid not in papers or "extraction_match" not in data:
            continue
        data["record"] = f.stem
        if pid not in latest or data["started"] > latest[pid]["started"]:
            latest[pid] = data
    return sorted(latest.values(), key=lambda r: r["started"], reverse=True)


@app.get("/api/runs/{record}/attempts/{n}")
def attempt_detail(record: str, n: int):
    f = config.RESULTS_DIR / "records" / f"{record}.json"
    if not f.exists():
        raise HTTPException(404, "no such record")
    data = json.loads(f.read_text())
    match = [a for a in data["attempts"] if a["n"] == n]
    if not match:
        raise HTTPException(404, "no such attempt")
    run_dir = Path(match[0]["run_dir"])
    if not run_dir.is_relative_to(config.RESULTS_DIR):
        raise HTTPException(400, "bad run dir")

    def read(name):
        p = run_dir / name
        return p.read_text() if p.exists() else ""

    return {
        "code": read("pipeline.py"),
        "stdout": read("stdout.txt"),
        "stderr": read("stderr.txt"),
        "result": read("result.json"),
    }


@app.post("/api/reproduce/{paper_id}")
def start_run(paper_id: str):
    if paper_id not in bench.load_papers():
        raise HTTPException(404, "unknown paper")
    return {"run_id": manager.start(paper_id)}


@app.post("/api/reproduce_adhoc")
async def start_adhoc_run(pdf: UploadFile = File(...), dataset: UploadFile = File(...)):
    if not (pdf.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "paper must be a .pdf")
    work = config.RESULTS_DIR / "uploads" / uuid.uuid4().hex[:12]
    work.mkdir(parents=True, exist_ok=True)
    pdf_path = work / "paper.pdf"
    ds_path = work / (Path(dataset.filename or "dataset.csv").name)
    pdf_path.write_bytes(await pdf.read())
    ds_path.write_bytes(await dataset.read())
    return {"run_id": manager.start_adhoc(str(pdf_path), str(ds_path))}


@app.get("/api/stream/{run_id}")
def stream(run_id: str):
    if run_id not in manager.runs:
        raise HTTPException(404, "unknown run")

    def gen():
        for event in manager.stream(run_id):
            yield f"data: {json.dumps(event)}\n\n"
        yield 'data: {"stage": "done"}\n\n'

    return StreamingResponse(gen(), media_type="text/event-stream")
