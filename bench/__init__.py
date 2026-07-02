from pathlib import Path

import yaml


def load_papers():
    path = Path(__file__).parent / "manifest.yaml"
    return {p["id"]: p for p in yaml.safe_load(path.read_text())["papers"]}
