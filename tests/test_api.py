from fastapi.testclient import TestClient

from agent import config
from api.main import app

client = TestClient(app)


def _upload(pdf_name="paper.pdf", pdf_bytes=b"%PDF-1.4", dataset_bytes=b"a,b\n1,2\n", headers=None):
    return client.post(
        "/api/reproduce_adhoc",
        files={
            "pdf": (pdf_name, pdf_bytes, "application/pdf"),
            "dataset": ("data.csv", dataset_bytes, "text/csv"),
        },
        headers=headers or {},
    )


def test_papers_lists_the_bench():
    r = client.get("/api/papers")
    assert r.status_code == 200
    ids = [p["id"] for p in r.json()]
    assert "wine-red" in ids and "bank-marketing" in ids


def test_unknown_paper_rejected():
    assert client.post("/api/reproduce/nope").status_code == 404


def test_unknown_stream_rejected():
    assert client.get("/api/stream/nope").status_code == 404


def test_adhoc_rejects_non_pdf():
    assert _upload(pdf_name="paper.txt").status_code == 400


def test_adhoc_rejects_oversized_upload(monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 0)
    assert _upload().status_code == 413


def test_adhoc_requires_token_when_set(monkeypatch):
    monkeypatch.setattr(config, "ADHOC_TOKEN", "secret")
    assert _upload().status_code == 401
    assert _upload(headers={"x-adhoc-token": "wrong"}).status_code == 401
