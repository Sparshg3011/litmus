import sys
import time
from datetime import datetime, timezone

import bench
from agent import config
from agent.codegen import generate_pipeline
from agent.extract import extract_claim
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


def reproduce(paper_id: str) -> RunRecord:
    paper = bench.load_papers()[paper_id]
    truth = paper["claim"]
    data = [config.DATA_DIR / paper_id / d["file"] for d in paper["datasets"]]

    t0 = time.time()
    claim = extract_claim(paper_id)
    print(f"extracted: {claim.metric} = {claim.value} ({claim.method})")

    attempts, feedback = [], ""
    verdict = Verdict.ERROR
    for n in range(1, config.MAX_ATTEMPTS + 1):
        code = generate_pipeline(paper_id, claim, feedback)
        run = run_pipeline(code, data)
        verdict = check(run, truth["value"], truth["tolerance"])
        got = (run.result or {}).get("value")
        recovered = float(got) if isinstance(got, (int, float)) else None
        attempts.append(
            Attempt(n=n, exit_code=run.exit_code, recovered=recovered,
                    verdict=verdict, run_dir=run.run_dir)
        )
        print(f"attempt {n}: exit {run.exit_code}, recovered {recovered}, {verdict.value}")
        if verdict == Verdict.REPRODUCED:
            break
        feedback = build_feedback(code, run, verdict, truth["value"], truth["tolerance"])

    record = RunRecord(
        paper_id=paper_id,
        extracted=claim,
        target_value=truth["value"],
        tolerance=truth["tolerance"],
        attempts=attempts,
        verdict=verdict,
        started=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        seconds=round(time.time() - t0, 1),
    )
    out = config.RESULTS_DIR / "records"
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    (out / f"{paper_id}-{stamp}.json").write_text(record.model_dump_json(indent=2))
    return record


if __name__ == "__main__":
    record = reproduce(sys.argv[1])
    print(f"\nverdict: {record.verdict.value} after {len(record.attempts)} attempt(s), {record.seconds}s")
