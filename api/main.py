import json
import os
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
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
    # newest record per paper; sorted() means later timestamps win. skip any
    # legacy/pre-schema record missing the fields we read, the same way runs()
    # and the summary loader do, so one stray file can't 500 the endpoint.
    latest = {}
    rec_dir = config.RESULTS_DIR / "records"
    if rec_dir.exists():
        for f in sorted(rec_dir.glob("*.json")):
            data = json.loads(f.read_text())
            if not {"paper_id", "verdict", "started"} <= data.keys():
                continue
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


async def _save_capped(upload: UploadFile, dest: Path, limit: int):
    # stream to disk so a large upload can't be read whole into memory
    size = 0
    with dest.open("wb") as out:
        while chunk := await upload.read(1 << 20):
            size += len(chunk)
            if size > limit:
                raise HTTPException(413, f"upload exceeds {limit // (1 << 20)} MiB")
            out.write(chunk)


@app.post("/api/reproduce_adhoc")
async def start_adhoc_run(
    pdf: UploadFile = File(...),
    dataset: UploadFile = File(...),
    x_adhoc_token: str = Header(""),
):
    if config.ADHOC_TOKEN and x_adhoc_token != config.ADHOC_TOKEN:
        raise HTTPException(401, "invalid or missing adhoc token")
    if not (pdf.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "paper must be a .pdf")
    if manager.active() >= config.MAX_LIVE_RUNS:
        raise HTTPException(429, "too many runs in progress, try again shortly")

    work = config.RESULTS_DIR / "uploads" / uuid.uuid4().hex[:12]
    work.mkdir(parents=True, exist_ok=True)
    limit = config.MAX_UPLOAD_MB * 1024 * 1024
    pdf_path = work / "paper.pdf"
    ds_path = work / Path(dataset.filename or "dataset.csv").name
    try:
        await _save_capped(pdf, pdf_path, limit)
        await _save_capped(dataset, ds_path, limit)
    except HTTPException:
        shutil.rmtree(work, ignore_errors=True)
        raise

    run_id = manager.start_adhoc(
        str(pdf_path), str(ds_path),
        cleanup=lambda: shutil.rmtree(work, ignore_errors=True),
    )
    return {"run_id": run_id}


@app.get("/api/stream/{run_id}")
def stream(run_id: str):
    if run_id not in manager.runs:
        raise HTTPException(404, "unknown run")

    def gen():
        for event in manager.stream(run_id):
            yield f"data: {json.dumps(event)}\n\n"
        yield 'data: {"stage": "done"}\n\n'

    return StreamingResponse(gen(), media_type="text/event-stream")
