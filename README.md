# paper-reproduction-agent

An agent that reads an ML paper (PDF), extracts the claimed result, writes the
analysis pipeline itself, runs it in a sandbox, and checks whether the number
actually reproduces.

**Recovers the reported result on 7/8 benchmark papers within tolerance.**
Claim extraction matched the hand-curated ground truth on 8/8.

| paper | claimed | recovered | verdict |
|---|---|---|---|
| wine quality, red (Cortez 2009) | 62.4% acc | 62.9% | reproduced |
| wine quality, white (Cortez 2009) | 64.6% acc | 64.1% | reproduced |
| forest fires (Cortez 2007) | 12.71 MAD | 12.75 | reproduced |
| ionosphere (Sigillito 1989) | 98.0% acc | 96.7% | reproduced |
| parkinsons voice (Little 2009) | 91.4% acc | 93.4% | reproduced |
| adult / census income (Kohavi 1996) | 85.9% acc | 86.1% | reproduced |
| bank marketing (Moro 2011) | 0.938 AUC | 0.913 | reproduced |
| bank marketing (Moro 2014) | 0.794 AUC | 0.751 | not reproduced |

The one failure is honest, and the two bank papers show why. The 2011 paper's
dataset is fully public and reproduces cleanly. The 2014 follow-up reports a
higher-quality number, but it was measured on 2012-13 contacts using features
the bank never released — the public data ends in 2010. Same authors, same
task; one reproduces and one can't, and the agent tells them apart. A benchmark
that can say no is what makes the yes believable.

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

## Live demo (static)

The public demo runs with no backend. `bench.export_static` bakes the results
into `web/public/data/` and reconstructs each run's event stream, so the site
is fully interactive — the run view even replays a real recorded reproduction,
streaming stage by stage — without a server, an API key, or Docker exposed.

```bash
.venv/bin/python -m bench.export_static   # refresh the baked snapshot
# then deploy web/ to Vercel (root dir: web) — NEXT_PUBLIC_STATIC=1 is the default
```

Local `npm run dev` still talks to the live FastAPI backend and runs real
reproductions; only the production build serves the static snapshot.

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
