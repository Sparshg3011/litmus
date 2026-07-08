import json
import re
import sys

import bench
from agent import config, llm
from agent.pdf import pdf_to_text
from agent.schemas import Claim

SYSTEM = "You read machine learning papers carefully and reply only with JSON."

PROMPT = """Below is the full text of a paper.

<paper>
{text}
</paper>
{doc_section}
Find the paper's headline result for the dataset "{dataset}": the value of
the primary metric for the model the authors select as best. Decide in this
order:
1. if the authors quote a specific number for this dataset in the abstract
   or conclusions, that number is the headline — prefer it over table-only
   values.
2. otherwise take the primary comparison metric from the main results table
   (usually the one marked best or statistically significant).
3. if the paper reports only cross-dataset averages and the official dataset
   documentation above gives the number for this specific dataset and the
   paper's own method, use that number.
Never pick a metric variant just because its value looks more impressive.

Reply with one JSON object and nothing else:
{{"dataset": "name as the paper calls it",
 "method": "model and eval protocol, short",
 "metric": "metric name as used in the paper",
 "value": <number>,
 "evidence": "exact sentence or table row the value comes from"}}"""

DOC_SECTION = """
The dataset ships with official documentation written by its creators, which
may state the reported benchmark result for this dataset:

<dataset_documentation>
{doc}
</dataset_documentation>
"""


def parse_claim(raw: str, paper_id: str) -> Claim:
    cleaned = re.sub(r"```(json)?", "", raw).strip()
    return Claim(paper_id=paper_id, **json.loads(cleaned))


def _run_extraction(text: str, dataset_file: str, paper_id: str, doc_text: str = "") -> Claim:
    doc_section = DOC_SECTION.format(doc=doc_text[:6000]) if doc_text else ""
    prompt = PROMPT.format(text=text, dataset=dataset_file, doc_section=doc_section)
    raw = llm.complete(prompt, system=SYSTEM)
    try:
        return parse_claim(raw, paper_id)
    except (json.JSONDecodeError, ValueError):
        retry = prompt + "\n\nYour previous reply was not valid JSON. JSON only."
        return parse_claim(llm.complete(retry, system=SYSTEM), paper_id)


def extract_claim(paper_id: str) -> Claim:
    paper = bench.load_papers()[paper_id]
    text = pdf_to_text(config.DATA_DIR / paper_id / "paper.pdf")
    doc_path = config.DATA_DIR / paper_id / "dataset_doc.txt"
    doc_text = doc_path.read_text(errors="ignore") if doc_path.exists() else ""
    return _run_extraction(text, paper["datasets"][0]["file"], paper_id, doc_text)


def extract_adhoc(pdf_path, dataset_file: str) -> Claim:
    """Extract a claim from a user-supplied paper with no manifest entry."""
    return _run_extraction(pdf_to_text(pdf_path), dataset_file, "adhoc")


if __name__ == "__main__":
    claim = extract_claim(sys.argv[1])
    truth = bench.load_papers()[sys.argv[1]]["claim"]
    print(claim.model_dump_json(indent=2))
    print(f"\nmanifest says: {truth['metric']} = {truth['value']} ({truth['method']})")
