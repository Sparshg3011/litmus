import json
import sys
import traceback

import bench
from agent import config
from agent.reproduce import reproduce
from agent.schemas import Verdict


def summarize(records: list) -> dict:
    done = [r for r in records if r is not None]
    reproduced = sum(r.verdict == Verdict.REPRODUCED for r in done)
    extraction_ok = sum(r.extraction_match for r in done)
    return {
        "reproduced": reproduced,
        "total": len(done),
        "extraction_agreement": extraction_ok,
        "papers": {
            r.paper_id: {
                "verdict": r.verdict.value,
                "attempts": len(r.attempts),
                "claimed": r.target_value,
                "recovered": r.attempts[-1].recovered if r.attempts else None,
                "extraction_match": r.extraction_match,
                "seconds": r.seconds,
            }
            for r in done
        },
    }


def main(paper_ids):
    papers = paper_ids or list(bench.load_papers())
    records = []
    for pid in papers:
        print(f"\n=== {pid} ===")
        try:
            records.append(reproduce(pid))
        except Exception:
            traceback.print_exc()
            records.append(None)

    summary = summarize(records)
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2))

    print(f"\n{'paper':<20} {'verdict':<16} {'claimed':>9} {'recovered':>10} {'tries':>5}")
    for pid, row in summary["papers"].items():
        rec = f"{row['recovered']:.3f}" if row["recovered"] is not None else "-"
        print(f"{pid:<20} {row['verdict']:<16} {row['claimed']:>9} {rec:>10} {row['attempts']:>5}")
    print(f"\nreproduced {summary['reproduced']}/{summary['total']}, "
          f"extraction agreed {summary['extraction_agreement']}/{summary['total']}")


if __name__ == "__main__":
    main(sys.argv[1:])
