from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_papers_lists_the_bench():
    r = client.get("/api/papers")
    assert r.status_code == 200
    ids = [p["id"] for p in r.json()]
    assert "wine-red" in ids and "bank-marketing" in ids


def test_unknown_paper_rejected():
    assert client.post("/api/reproduce/nope").status_code == 404


def test_unknown_stream_rejected():
    assert client.get("/api/stream/nope").status_code == 404
