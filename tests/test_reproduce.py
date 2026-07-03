import agent.reproduce as rep
from agent.schemas import Claim, RunResult, Verdict


def fake_claim(paper_id="wine-red"):
    return Claim(paper_id=paper_id, dataset="d.csv", method="svm", metric="acc", value=62.4)


def test_retries_after_error_then_reproduces(monkeypatch, tmp_path):
    runs = [
        RunResult(exit_code=1, stderr="Traceback: KeyError"),
        RunResult(exit_code=0, result={"metric": "acc", "value": 62.0}),
    ]
    feedbacks = []

    monkeypatch.setattr(rep, "extract_claim", lambda pid: fake_claim(pid))
    monkeypatch.setattr(
        rep, "generate_pipeline",
        lambda pid, claim, feedback="": feedbacks.append(feedback) or "code",
    )
    monkeypatch.setattr(rep, "run_pipeline", lambda code, data: runs.pop(0))
    monkeypatch.setattr(rep.config, "RESULTS_DIR", tmp_path)

    record = rep.reproduce("wine-red")

    assert record.verdict == Verdict.REPRODUCED
    assert len(record.attempts) == 2
    assert feedbacks[0] == ""
    assert "KeyError" in feedbacks[1]
    assert list(tmp_path.glob("records/*.json"))


def test_extraction_mismatch_fails_officially_without_poisoned_feedback(monkeypatch, tmp_path):
    # agent extracts MAD 0.46 while the manifest says accuracy 62.4: the loop
    # should chase 0.46 and stop when it recovers it, but the official verdict
    # must still fail against the manifest
    monkeypatch.setattr(
        rep, "extract_claim",
        lambda pid: Claim(paper_id=pid, dataset="d.csv", method="svm", metric="MAD", value=0.46),
    )
    monkeypatch.setattr(rep, "generate_pipeline", lambda pid, claim, feedback="": "code")
    monkeypatch.setattr(
        rep, "run_pipeline",
        lambda code, data: RunResult(exit_code=0, result={"metric": "MAD", "value": 0.45}),
    )
    monkeypatch.setattr(rep.config, "RESULTS_DIR", tmp_path)

    record = rep.reproduce("wine-red")

    assert len(record.attempts) == 1
    assert record.attempts[0].verdict == Verdict.REPRODUCED
    assert record.verdict == Verdict.NOT_REPRODUCED
    assert record.extraction_match is False


def test_gives_up_after_max_attempts(monkeypatch, tmp_path):
    monkeypatch.setattr(rep, "extract_claim", lambda pid: fake_claim(pid))
    monkeypatch.setattr(rep, "generate_pipeline", lambda pid, claim, feedback="": "code")
    monkeypatch.setattr(
        rep, "run_pipeline",
        lambda code, data: RunResult(exit_code=0, result={"metric": "acc", "value": 40.0}),
    )
    monkeypatch.setattr(rep.config, "RESULTS_DIR", tmp_path)

    record = rep.reproduce("wine-red")

    assert record.verdict == Verdict.NOT_REPRODUCED
    assert len(record.attempts) == rep.config.MAX_ATTEMPTS
