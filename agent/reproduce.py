import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import bench
from agent import config
from agent.codegen import dataset_preview, generate, generate_pipeline
from agent.extract import extract_adhoc, extract_claim
from agent.pdf import pdf_to_text
from agent.schemas import Attempt, RunRecord, Verdict
from agent.verify import check
from sandbox.runner import run_pipeline


def build_feedback(code, run, verdict, target, tolerance):
    if verdict == Verdict.ERROR:
        if run.exit_code != 0:
            what = f"the script failed (exit {run.exit_code}).\nstderr:\n{run.stderr[-2000:]}"
        else:
            what = "the script finished but wrote no usable result.json"
    else:
        got = (run.result or {}).get("value")
        what = (
            f"the script ran but recovered {got}, while the paper claims "
            f"{target} (tolerance {tolerance}). the code probably deviates "
            f"from the paper's method or protocol somewhere. rethink those "
            f"details rather than tweaking randomly."
        )
    return f"Your previous script:\n```python\n{code}\n```\n\nWhat happened: {what}\nReturn the full corrected script."


def reproduce(paper_id: str, notify=None) -> RunRecord:
    def emit(event):
        if notify:
            notify(event)

    paper = bench.load_papers()[paper_id]
    truth = paper["claim"]
    data = [config.DATA_DIR / paper_id / d["file"] for d in paper["datasets"]]

    t0 = time.time()
    emit({"stage": "extracting"})
    claim = extract_claim(paper_id)
    print(f"extracted: {claim.metric} = {claim.value} ({claim.method})")
    emit({"stage": "extracted", "claim": claim.model_dump()})

    # the loop chases the claim the agent extracted; the official verdict at
    # the end is always against the curated manifest value. if extraction
    # picked a different target, comparing attempts to the manifest would
    # poison the feedback with an apples-to-oranges delta.
    match = abs(claim.value - truth["value"]) <= truth["tolerance"]
    loop_tol = truth["tolerance"] if match else max(0.05 * abs(claim.value), 1e-9)
    if not match:
        print(f"warning: extracted target {claim.value} disagrees with manifest {truth['value']}")

    attempts, feedback = [], ""
    run = None
    for n in range(1, config.MAX_ATTEMPTS + 1):
        emit({"stage": "generating", "attempt": n})
        code = generate_pipeline(paper_id, claim, feedback)
        emit({"stage": "running", "attempt": n, "lines": len(code.splitlines())})
        run = run_pipeline(code, data)
        verdict = check(run, claim.value, loop_tol)
        got = (run.result or {}).get("value")
        recovered = float(got) if isinstance(got, (int, float)) else None
        attempts.append(
            Attempt(n=n, exit_code=run.exit_code, recovered=recovered,
                    verdict=verdict, run_dir=run.run_dir)
        )
        print(f"attempt {n}: exit {run.exit_code}, recovered {recovered}, {verdict.value}")
        emit({"stage": "attempt_done", "attempt": n, "exit_code": run.exit_code,
              "recovered": recovered, "verdict": verdict.value,
              "stdout_tail": run.stdout[-600:], "stderr_tail": run.stderr[-600:]})
        if verdict == Verdict.REPRODUCED:
            break
        feedback = build_feedback(code, run, verdict, claim.value, loop_tol)

    official = check(run, truth["value"], truth["tolerance"])
    emit({"stage": "verdict", "verdict": official.value,
          "claimed": truth["value"], "tolerance": truth["tolerance"]})

    record = RunRecord(
        paper_id=paper_id,
        extracted=claim,
        extraction_match=match,
        target_value=truth["value"],
        tolerance=truth["tolerance"],
        attempts=attempts,
        verdict=official,
        started=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        seconds=round(time.time() - t0, 1),
    )
    out = config.RESULTS_DIR / "records"
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    (out / f"{paper_id}-{stamp}.json").write_text(record.model_dump_json(indent=2))
    return record


def reproduce_adhoc(pdf_path, dataset_path, notify=None):
    """Reproduce a user-supplied paper. There is no curated ground truth, so
    the loop chases the value the agent extracts from the paper and the result
    is reported as unverified — 'the paper claims Y, we recovered X'."""
    def emit(event):
        if notify:
            notify(event)

    dataset_file = Path(dataset_path).name
    emit({"stage": "extracting"})
    claim = extract_adhoc(pdf_path, dataset_file)
    print(f"extracted: {claim.metric} = {claim.value} ({claim.method})")
    emit({"stage": "extracted", "claim": claim.model_dump()})

    # no hand-verified value to check against; accept a 5% relative band
    tol = max(0.05 * abs(claim.value), 1e-9)
    text = pdf_to_text(pdf_path)
    preview = dataset_preview(dataset_path)

    feedback = ""
    verdict = Verdict.ERROR
    for n in range(1, config.MAX_ATTEMPTS + 1):
        emit({"stage": "generating", "attempt": n})
        code = generate(text, dataset_file, preview, claim, "", feedback)
        emit({"stage": "running", "attempt": n, "lines": len(code.splitlines())})
        run = run_pipeline(code, [dataset_path])
        verdict = check(run, claim.value, tol)
        got = (run.result or {}).get("value")
        recovered = float(got) if isinstance(got, (int, float)) else None
        print(f"attempt {n}: exit {run.exit_code}, recovered {recovered}, {verdict.value}")
        emit({"stage": "attempt_done", "attempt": n, "exit_code": run.exit_code,
              "recovered": recovered, "verdict": verdict.value,
              "stdout_tail": run.stdout[-600:], "stderr_tail": run.stderr[-600:]})
        if verdict == Verdict.REPRODUCED:
            break
        feedback = build_feedback(code, run, verdict, claim.value, tol)

    emit({"stage": "verdict", "verdict": verdict.value, "claimed": claim.value,
          "tolerance": round(tol, 4), "verified": False})


if __name__ == "__main__":
    record = reproduce(sys.argv[1])
    print(f"\nverdict: {record.verdict.value} after {len(record.attempts)} attempt(s), {record.seconds}s")
