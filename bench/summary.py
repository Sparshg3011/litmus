import json

from pydantic import ValidationError

from agent import config
from agent.schemas import RunRecord
from bench import load_papers
from bench.run import summarize


def latest_records():
    """The most recent parseable record per paper, in manifest order."""
    rec_dir = config.RESULTS_DIR / "records"
    latest = {}
    if rec_dir.exists():
        for f in sorted(rec_dir.glob("*.json")):
            data = json.loads(f.read_text())
            try:
                record = RunRecord(**data)
            except ValidationError:
                continue  # a record from before the schema settled; superseded
            latest[data["paper_id"]] = record
    return [latest[pid] for pid in load_papers() if pid in latest]


def rebuild():
    summary = summarize(latest_records())
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    s = rebuild()
    print(f"reproduced {s['reproduced']}/{s['total']}, "
          f"extraction agreed {s['extraction_agreement']}/{s['total']}")
    for pid, row in s["papers"].items():
        rec = f"{row['recovered']:.3f}" if row["recovered"] is not None else "-"
        print(f"  {pid:<22} {row['verdict']:<16} {row['claimed']:>9} -> {rec}")
