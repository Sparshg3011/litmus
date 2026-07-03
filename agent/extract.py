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

Find the paper's headline result for the dataset "{dataset}": the value of
the primary metric for the model the authors select as best. The primary
metric is the one the authors emphasize for model comparison — the number
they highlight in the main results table or would quote in the abstract.
Do not pick a secondary metric or an easier-looking variant of it, even if
its value looks more impressive.

Reply with one JSON object and nothing else:
{{"dataset": "name as the paper calls it",
 "method": "model and eval protocol, short",
 "metric": "metric name as used in the paper",
 "value": <number>,
 "evidence": "exact sentence or table row the value comes from"}}"""


def parse_claim(raw: str, paper_id: str) -> Claim:
    cleaned = re.sub(r"```(json)?", "", raw).strip()
    return Claim(paper_id=paper_id, **json.loads(cleaned))


def extract_claim(paper_id: str) -> Claim:
    paper = bench.load_papers()[paper_id]
    text = pdf_to_text(config.DATA_DIR / paper_id / "paper.pdf")
    prompt = PROMPT.format(text=text, dataset=paper["datasets"][0]["file"])
    raw = llm.complete(prompt, system=SYSTEM)
    try:
        return parse_claim(raw, paper_id)
    except (json.JSONDecodeError, ValueError):
        retry = prompt + "\n\nYour previous reply was not valid JSON. JSON only."
        return parse_claim(llm.complete(retry, system=SYSTEM), paper_id)


if __name__ == "__main__":
    claim = extract_claim(sys.argv[1])
    truth = bench.load_papers()[sys.argv[1]]["claim"]
    print(claim.model_dump_json(indent=2))
    print(f"\nmanifest says: {truth['metric']} = {truth['value']} ({truth['method']})")
