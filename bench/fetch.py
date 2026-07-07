import hashlib
import io
import zipfile

import requests

import bench
from agent import config


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch_paper(paper):
    out = config.DATA_DIR / paper["id"]
    out.mkdir(parents=True, exist_ok=True)

    pdf = out / "paper.pdf"
    if not pdf.exists():
        pdf.write_bytes(requests.get(paper["pdf_url"], timeout=60).content)
    digest = sha256(pdf.read_bytes())
    if paper.get("pdf_sha256") and paper["pdf_sha256"] != digest:
        raise SystemExit(f"checksum mismatch: {pdf}")
    print(f"{paper['id']}: paper.pdf sha256={digest[:12]}")

    for ds in paper["datasets"]:
        target = out / ds["file"]
        if not target.exists():
            raw = requests.get(ds["url"], timeout=120).content
            if ds["url"].endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    raw = z.read(ds["zip_member"])
            target.write_bytes(raw)
        digest = sha256(target.read_bytes())
        if ds.get("sha256") and ds["sha256"] != digest:
            raise SystemExit(f"checksum mismatch: {target}")
        print(f"{paper['id']}: {ds['file']} sha256={digest[:12]}")

    # some benchmark datasets carry their reported result in an official doc
    # (written by the dataset's creators) rather than the paper itself
    if paper.get("dataset_doc_url"):
        doc = out / "dataset_doc.txt"
        if not doc.exists():
            doc.write_bytes(requests.get(paper["dataset_doc_url"], timeout=60).content)
        digest = sha256(doc.read_bytes())
        if paper.get("dataset_doc_sha256") and paper["dataset_doc_sha256"] != digest:
            raise SystemExit(f"checksum mismatch: {doc}")
        print(f"{paper['id']}: dataset_doc.txt sha256={digest[:12]}")


if __name__ == "__main__":
    for paper in bench.load_papers().values():
        fetch_paper(paper)
