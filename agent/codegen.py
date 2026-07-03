import re
import sys
from itertools import islice

import bench
from agent import config, llm
from agent.pdf import pdf_to_text

SYSTEM = "You write clean, deterministic python analysis scripts. Reply with only code."

PROMPT = """You are reproducing a result from a paper. The full paper text:

<paper>
{text}
</paper>

The claim to reproduce:
- dataset file: {dataset} (already in the current directory)
- method: {method}
- metric: {metric}
- reported value: {value}
- evaluation protocol: {protocol}

First lines of the dataset file:
{preview}

Write one python script that:
- reads {dataset} from the current directory
- implements the method and protocol as faithfully as the paper describes
- uses only numpy, pandas, scikit-learn, statsmodels, scipy, matplotlib
- makes no network calls and seeds all randomness
- prints brief progress to stdout
- finally writes result.json: {{"metric": "{metric}", "value": <recovered float>}}

Reply with only python code, no explanations.{feedback}"""


def strip_fences(raw: str) -> str:
    raw = raw.strip()
    m = re.search(r"```(?:python)?\n(.*?)```", raw, re.S)
    return (m.group(1) if m else raw).strip()


def dataset_preview(path, lines: int = 5) -> str:
    with open(path) as f:
        return "".join(islice(f, lines))


def generate_pipeline(paper_id: str, feedback: str = "") -> str:
    paper = bench.load_papers()[paper_id]
    claim = paper["claim"]
    ds = paper["datasets"][0]
    text = pdf_to_text(config.DATA_DIR / paper_id / "paper.pdf")
    fb = f"\n\nFeedback from the previous attempt:\n{feedback}" if feedback else ""
    prompt = PROMPT.format(
        text=text,
        dataset=ds["file"],
        method=claim["method"],
        metric=claim["metric"],
        value=claim["value"],
        protocol=claim["protocol"],
        preview=dataset_preview(config.DATA_DIR / paper_id / ds["file"]),
        feedback=fb,
    )
    return strip_fences(llm.complete(prompt, system=SYSTEM, max_tokens=8000))


if __name__ == "__main__":
    print(generate_pipeline(sys.argv[1]))
