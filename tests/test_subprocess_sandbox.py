from agent import config
from sandbox import runner


def test_subprocess_mode_runs_a_script(monkeypatch):
    monkeypatch.setattr(config, "SANDBOX_MODE", "subprocess")
    out = runner.run_pipeline(
        'import json; json.dump({"metric": "x", "value": 1.0}, open("result.json", "w"))', []
    )
    assert out.exit_code == 0
    assert out.result == {"metric": "x", "value": 1.0}


def test_subprocess_timeout_kills_the_run(monkeypatch):
    monkeypatch.setattr(config, "SANDBOX_MODE", "subprocess")
    out = runner.run_pipeline("import time; time.sleep(30)", [], timeout=2)
    assert out.exit_code == -1
    assert "timed out" in out.stderr
