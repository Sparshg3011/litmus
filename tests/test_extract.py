from agent.extract import parse_claim


def test_parses_bare_json():
    raw = '{"dataset": "wine", "method": "svm", "metric": "MAD", "value": 0.46, "evidence": "table 2"}'
    claim = parse_claim(raw, "wine-red")
    assert claim.value == 0.46
    assert claim.paper_id == "wine-red"


def test_parses_fenced_json():
    raw = '```json\n{"dataset": "wine", "method": "svm", "metric": "MAD", "value": 0.46}\n```'
    assert parse_claim(raw, "wine-red").metric == "MAD"
