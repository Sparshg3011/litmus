from pathlib import Path

import pytest

from agent import config
from sandbox.runner import run_pipeline

pytestmark = pytest.mark.docker

FIXTURES = Path(__file__).parent / "fixtures"


def test_runs_a_trivial_script():
    out = run_pipeline('import json; json.dump({"metric": "x", "value": 1.0}, open("result.json", "w"))', [])
    assert out.exit_code == 0
    assert out.result == {"metric": "x", "value": 1.0}


def test_network_is_off():
    script = "import urllib.request; urllib.request.urlopen('https://example.com', timeout=5)"
    out = run_pipeline(script, [], timeout=60)
    assert out.exit_code != 0


def test_wine_reference_pipeline():
    script = (FIXTURES / "wine_pipeline.py").read_text()
    csv = config.DATA_DIR / "wine-red" / "winequality-red.csv"
    out = run_pipeline(script, [csv])
    assert out.exit_code == 0, out.stderr
    assert abs(out.result["value"] - 62.4) <= 3.0
