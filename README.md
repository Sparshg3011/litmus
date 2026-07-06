# paper-reproduction-agent

An agent that reads an ML paper (PDF), extracts the claimed result, writes the
analysis pipeline itself, runs it in a sandbox, and checks whether the number
actually reproduces.

**Recovers the reported result on 4/5 benchmark papers within tolerance.**
Claim extraction matched the hand-curated ground truth on 5/5.

| paper | claimed | recovered | attempts | verdict |
|---|---|---|---|---|
| wine quality, red (Cortez 2009) | 62.4% acc | 62.6% | 2 | reproduced |
| wine quality, white (Cortez 2009) | 64.6% acc | 64.1% | 1 | reproduced |
| forest fires (Cortez 2007) | 12.71 MAD | 12.75 | 1 | reproduced |
| ionosphere (Sigillito 1989) | 98.0% acc | 96.7% | 2 | reproduced |
| bank marketing (Moro 2014) | 0.794 AUC | 0.751 | 4 | not reproduced |

The bank paper's failure is honest: the public dataset ends in 2010 but the
paper evaluated on 2012-13 contacts with features that were never released.
A benchmark that can say no is what makes the yes believable.

Work in progress — building this out over two weeks.

## Demo

<!-- demo.gif: 30s screen recording of the run view streaming a live reproduction.
     record the browser at localhost:3000, click a paper -> reproduce, capture
     the stepper + streaming log through to the green verdict, export as gif. -->
![live reproduction](docs/demo.gif)

Paste a paper, watch the agent extract the claim, write the pipeline, run it in
the sandbox, and land (or miss) the number — streamed live.

## Why

Reproducing a paper is real work: read the method, implement it faithfully,
run it, compare numbers. The nice part is that the check is unfakeable —
either the recovered metric lands within tolerance of the paper's reported
number or it doesn't.

Scope is deliberately narrow: classical ML / statistics papers with a public
dataset and a single headline number. No 70B pretraining runs here.

## How it works

```
paper pdf + dataset
      |
claim extraction        <- metric, value, tolerance pulled from the pdf
      |
pipeline synthesis      <- agent writes the analysis code
      |
sandboxed run           <- docker, no network, capped memory/time
      |
reproduction check      <- recovered vs claimed, retry on miss (max 4)
      |
verdict logged
```

Two ideas keep the check honest:

- The generated pipeline chases the claim the agent *extracted* from the pdf,
  but the final verdict is scored against a value I curated by hand from the
  paper. Extraction can't grade its own homework.
- Datasets and pdfs are never committed. A manifest lists their urls and
  sha256 hashes; a fetch script pulls them and refuses on a mismatch, so a
  silently-changed download can't corrupt a result.

## Architecture

```
  web/ (next.js)                 api/ (fastapi)              agent/ + sandbox/
  ┌──────────────┐   POST/SSE    ┌──────────────┐  spawns   ┌───────────────┐
  │ bench        │◄─────────────►│ run manager  │──────────►│ extract       │
  │ run  (live)  │   events      │ + endpoints  │           │ codegen (llm) │
  │ results      │               └──────┬───────┘           │ docker run    │
  └──────────────┘                      │ reads             │ verify+repair │
                                        ▼                    └──────┬────────┘
                                  results/*.json  ◄─────────────────┘
                                  (records + summary + run artifacts)
```

The agent core runs standalone (`python -m bench.run`); the api and web layers
are a viewer on top of the same `results/` files.

## Quickstart

```bash
# 1. python side
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # add your ANTHROPIC_API_KEY
docker build -t repro-sandbox sandbox/

# 2. fetch the benchmark papers + datasets (never committed)
.venv/bin/python -m bench.fetch

# 3a. run the whole benchmark from the cli
.venv/bin/python -m bench.run

# 3b. or drive it from the web ui
.venv/bin/python -m uvicorn api.main:app --port 8000   # backend
npm --prefix web run dev                               # frontend on :3000
```

## Stack

Python agent core · Anthropic API for extraction + codegen · Docker sandbox
(offline, memory/time capped) · FastAPI with server-sent events · Next.js +
Tailwind · pytest.

## Status

- [x] claim extraction from pdfs
- [x] pipeline code generation
- [x] docker sandbox runner
- [x] verify + repair loop
- [x] benchmark set (7 papers, growing)
- [x] web ui with live run streaming
