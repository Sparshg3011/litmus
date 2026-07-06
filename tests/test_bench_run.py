from agent.schemas import Attempt, Claim, RunRecord, Verdict
from bench.run import summarize


def record(pid, verdict, match=True):
    return RunRecord(
        paper_id=pid,
        extracted=Claim(paper_id=pid, dataset="d", method="m", metric="x", value=1.0),
        extraction_match=match,
        target_value=1.0,
        tolerance=0.1,
        attempts=[Attempt(n=1, exit_code=0, recovered=1.0, verdict=verdict)],
        verdict=verdict,
        started="2026-07-04T00:00:00+00:00",
        seconds=10.0,
    )


def test_summarize_counts_verdicts_and_skips_crashes():
    records = [
        record("a", Verdict.REPRODUCED),
        record("b", Verdict.NOT_REPRODUCED, match=False),
        None,
    ]
    s = summarize(records)
    assert s["reproduced"] == 1
    assert s["total"] == 2
    assert s["extraction_agreement"] == 1
    assert s["papers"]["b"]["verdict"] == "not_reproduced"


def test_latest_records_keeps_newest_per_paper(monkeypatch, tmp_path):
    import bench.summary as bs

    rec_dir = tmp_path / "records"
    rec_dir.mkdir()
    old = record("wine-red", Verdict.ERROR)
    new = record("wine-red", Verdict.REPRODUCED)
    (rec_dir / "wine-red-20260701T000000.json").write_text(old.model_dump_json())
    (rec_dir / "wine-red-20260705T000000.json").write_text(new.model_dump_json())

    monkeypatch.setattr(bs.config, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(bs, "load_papers", lambda: {"wine-red": {}})

    got = bs.latest_records()
    assert len(got) == 1
    assert got[0].verdict == Verdict.REPRODUCED
