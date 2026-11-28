<div align="center">

# Litmus

**A litmus test for research claims — reads a machine-learning paper, reruns its method in a sandbox, and checks whether the reported number actually holds.**

[![Reproduces](https://img.shields.io/badge/reproduces-7%2F8_papers-1d9e75?style=for-the-badge)](#results)
[![Extraction](https://img.shields.io/badge/claim_extraction-8%2F8-1d9e75?style=for-the-badge)](#results)
[![Tests](https://img.shields.io/badge/tests-21_passing-1d9e75?style=for-the-badge&logo=pytest&logoColor=white)](#quick-start)

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Claude](https://img.shields.io/badge/Claude-Anthropic-D97757?style=for-the-badge&logo=anthropic&logoColor=white)](https://www.anthropic.com/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

[Results](#results) · [How it works](#how-it-works) · [The hard part](#the-hard-part) · [Architecture](#architecture) · [Quick start](#quick-start) · [Deploy](#deploy)

<br>

<img src="docs/demo.gif" alt="Litmus bench: a paper that reproduces, a paper that correctly does not, and the scoreboard" width="860">

<sub>The web viewer replaying recorded agent runs: one paper that reproduces, one that correctly does not, then the scoreboard.</sub>

</div>

---

## About

Reproducing a paper's result is real work: read the method, implement it faithfully, run it, and compare the numbers. This agent does exactly that, end to end. It is handed only a PDF and a public dataset — no notebook, no starter code, no hard-coded answer. It finds the number the paper is proud of, writes the analysis pipeline from the paper's own method, runs that code in an offline container, and checks whether what came out lands within tolerance of what the paper claimed.

The check is unfakeable, which is the whole point. A metric either reproduces or it doesn't, and the agent is scored against a ground truth it doesn't get to edit.

Scope is deliberately narrow: classical ML / statistics papers with a public dataset and a single headline number. No 70B pretraining runs here — just the honest question, *does the number hold up?*

---

## Results

Eight classic papers, each paired with its public dataset and the single headline number the paper reports. Recovered values are the agent's own sandboxed runs, scored against a value hand-curated from each paper.

<div align="center">
<img src="docs/scoreboard.png" alt="Reproduction scoreboard — recovered vs claimed, in units of each paper's tolerance" width="840">
</div>

| Paper | Dataset | Claimed | Recovered | Verdict |
|:------|:--------|--------:|----------:|:--------|
| Modeling wine preferences — Cortez 2009 | wine quality, red | 62.4% acc | 62.9% | ✅ reproduced |
| Modeling wine preferences — Cortez 2009 | wine quality, white | 64.6% acc | 64.1% | ✅ reproduced |
| Predicting forest fires — Cortez 2007 | forest fires | 12.71 MAD | 12.75 | ✅ reproduced |
| Radar returns from the ionosphere — Sigillito 1989 | ionosphere | 98.0% acc | 96.7% | ✅ reproduced |
| Dysphonia measurements — Little 2009 | parkinsons voice | 91.4% acc | 93.4% | ✅ reproduced |
| Naive-Bayes / tree hybrid — Kohavi 1996 | adult / census income | 85.9% acc | 86.1% | ✅ reproduced |
| Bank direct marketing — Moro 2011 | bank marketing | 0.938 AUC | 0.913 | ✅ reproduced |
| Predicting bank telemarketing — Moro 2014 | bank marketing | 0.794 AUC | 0.751 | ❌ not reproduced |

> **7 of 8 reproduced within tolerance. Claim extraction matched the curated ground truth on 8 of 8.**

### Reading these honestly

The one failure is the interesting one, and the two bank papers explain it. The 2011 paper's dataset is fully public, so its number reproduces cleanly. The 2014 follow-up reports a stronger result — but it was measured on 2012–13 contacts using features the bank never released, and the public data ends in 2010. Same authors, same task: one reproduces and one can't, and the agent tells them apart without being told which is which. **A benchmark that can say *no* is what makes the *yes* worth anything.**

The wins aren't gimmes either. Ionosphere is a 1989 neural-net paper; forest fires needs a log-transformed target inverted before scoring; parkinsons is a bootstrap protocol on grouped recordings. The agent reads each method out of the prose and rebuilds it.

---

## How it works

```mermaid
flowchart TB
    P["Paper PDF + dataset"] --> X["Extract the claim"]
    X --> G["Write the pipeline"]
    G --> R["Run in Docker sandbox<br/>offline, capped"]
    R --> C{"Within tolerance?"}
    C -->|yes| V["Reproduced"]
    C -->|no, retry| G
    C -->|no, gave up| N["Not reproduced"]

    style P fill:#f4f4f5,stroke:#a1a1aa,stroke-width:2px,color:#27272a
    style X fill:#f4f4f5,stroke:#6366f1,stroke-width:2px,color:#27272a
    style G fill:#f4f4f5,stroke:#6366f1,stroke-width:2px,color:#27272a
    style R fill:#f4f4f5,stroke:#14b8a6,stroke-width:2px,color:#27272a
    style C fill:#f4f4f5,stroke:#14b8a6,stroke-width:2px,color:#27272a
    style V fill:#f4f4f5,stroke:#14b8a6,stroke-width:2px,color:#27272a
    style N fill:#f4f4f5,stroke:#f43f5e,stroke-width:2px,color:#27272a
```

The retry edge is the loop that matters: on a crash or a miss, the agent reads the traceback or the wrong number, rewrites the pipeline, and tries again — bounded at four attempts. Parkinsons reproduced on attempt 2 after its first split leaked subjects across train and test.

Beyond the fixed benchmark, a local **bring your own paper** mode lets you upload any paper PDF and dataset and watch the agent try to reproduce it live. It runs the same pipeline but is *unverified* — with no hand-checked ground truth it reports what the paper claims versus what the pipeline recovered, so the curated benchmark stays the graded story.

---

## The hard part

None of this is prompt-and-print. Four pieces do the real work:

| Piece | What it does |
|:------|:-------------|
| **Two-value honesty check** | The repair loop chases the claim the agent *extracted* — so extraction quality genuinely matters — but the final verdict is scored against a value curated by hand. Extraction can't grade its own homework, so the agent can't quietly lower the bar to pass. |
| **Sandboxed execution** | The agent's freshly-written code runs inside Docker with no network, a memory cap, and a time limit. Every run is isolated and reproducible, and its script, logs, and result are kept as an audit trail. |
| **Bounded repair loop** | On a crash or a wrong number, the agent reads the failure, rewrites the pipeline, and retries — up to four times. Reading a stack trace into a *better* next attempt is the loop, not a random retry. |
| **Trustworthy curation** | Papers and datasets are fetched by script and pinned by sha256, never committed — a silently-changed download can't corrupt a result. Pairings are verified by *fingerprint*: the parkinsons dataset was matched to its true source paper by confirming the file's 75.4% class balance equals the figure the paper states. |

---

## Architecture

```mermaid
graph TB
    subgraph Web ["Web - Next.js"]
        A[Bench]
        B[Run - live]
        C[Results]
    end

    subgraph API ["API - FastAPI"]
        D[Run manager]
        E[Endpoints + SSE stream]
    end

    subgraph Agent ["Agent core"]
        F[Extract claim]
        G[Generate pipeline]
        H[Verify + repair]
    end

    subgraph Sandbox ["Sandbox"]
        I["Docker runner<br/>offline, capped"]
    end

    J[("results JSON<br/>records + summary")]

    A --> D
    B --> D
    C --> D
    D --> E
    D --> F
    F --> G
    G --> I
    I --> H
    H -->|retry| G
    H --> J
    E -->|reads| J

    style Web fill:#f4f4f5,stroke:#6366f1,stroke-width:2px,color:#27272a
    style API fill:#f4f4f5,stroke:#6366f1,stroke-width:2px,color:#27272a
    style Agent fill:#f4f4f5,stroke:#14b8a6,stroke-width:2px,color:#27272a
    style Sandbox fill:#f4f4f5,stroke:#14b8a6,stroke-width:2px,color:#27272a
```

The agent core is standalone — `python -m bench.run` scores the whole benchmark from the command line. The API and web layers are a live viewer on top of the same `results/` files, not the engine.

---

## Quick start

### Prerequisites

- **Python** 3.10+
- **Docker** (for the sandbox)
- **Node.js** 18+ (only for the web UI)
- An **Anthropic API key**

### Setup

```bash
# python side
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # add your ANTHROPIC_API_KEY
docker build -t repro-sandbox sandbox/

# fetch the benchmark papers + datasets (never committed; hashes verified)
.venv/bin/python -m bench.fetch
```

### Run it

```bash
# score the whole benchmark from the cli
.venv/bin/python -m bench.run

# or drive it from the web ui
.venv/bin/python -m uvicorn api.main:app --port 8000   # backend
npm --prefix web run dev                               # frontend → http://localhost:3000
```

---

## Project structure

```
litmus/
├── agent/                  # the agent core
│   ├── extract.py          # pull the claim (metric, value) from the paper + dataset doc
│   ├── codegen.py          # write the analysis pipeline from the paper's method
│   ├── verify.py           # is recovered within tolerance of claimed?
│   ├── reproduce.py        # the extract → generate → run → verify → repair loop
│   ├── llm.py              # claude client
│   └── schemas.py          # Claim, RunResult, RunRecord
├── sandbox/
│   ├── Dockerfile          # python + the analysis stack, nothing else
│   └── runner.py           # run one pipeline offline, memory + time capped
├── bench/                  # the benchmark
│   ├── manifest.yaml       # papers, datasets, curated claims, sha256 pins
│   ├── fetch.py            # download + hash-verify papers and datasets
│   ├── run.py              # score the whole set → reproduction rate
│   ├── summary.py          # rebuild the scoreboard from stored records
│   ├── export_static.py    # bake the static demo snapshot
│   └── plot.py             # render the scoreboard chart
├── api/                    # fastapi: endpoints + live SSE run stream
├── web/                    # next.js ui: bench, run (live), results
├── tests/                  # pytest (sandbox tests behind a docker marker)
└── docs/                   # readme assets
```

---

## Deploy

**Frontend (static, free).** The benchmark and its recorded runs are baked into `web/public/data/`, so the site is fully interactive with no server.

```bash
.venv/bin/python -m bench.export_static   # refresh the baked snapshot
# deploy web/ to Vercel (root directory: web) — NEXT_PUBLIC_STATIC=1 is the default
```

**Backend (optional, for the live "your paper" explorer).** The repo ships a `Dockerfile` that runs the API and the analysis stack as one container. It runs as an unprivileged user and, since Docker-in-Docker isn't available on most hosts, executes pipelines in `SANDBOX_MODE=subprocess` — a resource-capped child process — so it deploys anywhere (a free Hugging Face Docker Space, Fly.io, Render, Railway…).

```bash
docker build -t litmus-backend .          # the deployable image
# on the host, set these and expose the port:
#   ANTHROPIC_API_KEY = your key
#   CORS_ORIGINS      = https://<your-vercel-app>.vercel.app
#   ADHOC_TOKEN       = optional shared secret to lock the explorer down
# then on Vercel, set NEXT_PUBLIC_API_BASE = https://<your-backend-url>
```

Once `NEXT_PUBLIC_API_BASE` points at the deployed backend, the **your paper** tab goes live — visitors upload a paper + dataset and watch a real reproduction stream in. Without a backend configured, the tab shows a "run locally" note and the rest of the site is unaffected. Local `npm run dev` talks to a local `uvicorn` backend for real runs.

**A note on the sandbox.** The explorer runs model-generated code derived from an uploaded paper, so isolation matters. The real boundary is **Docker mode** (the local default): each pipeline runs in a throwaway container with `--network none` and memory/CPU caps, so even hostile code can't phone home. **Subprocess mode** is a reduced-isolation fallback — scrubbed environment, resource limits (address space, CPU, file size), a hard timeout, and a non-root user — but it does *not* isolate the network or filesystem. For a public deployment, prefer Docker mode, or lock the explorer with `ADHOC_TOKEN` and give the backend a dedicated API key with a low spend cap. Uploads are size-capped (`MAX_UPLOAD_MB`, default 20) and concurrent runs are bounded (`MAX_LIVE_RUNS`, default 4).

---

## Tech stack

| Layer | Technology |
|:------|:-----------|
| Agent core | Python |
| Reasoning | Anthropic Claude API (claim extraction + code generation) |
| Execution | Docker sandbox — offline, memory/time capped |
| Backend | FastAPI with server-sent events |
| Frontend | Next.js + Tailwind |
| Data | YAML manifest, sha256-pinned; JSON run records |
| Tests | pytest |

---

## Contributing

1. Fork the repository
2. Create your feature branch → `git checkout -b feat/amazing-feature`
3. Commit your changes → `git commit -m "feat: add amazing feature"`
4. Push to the branch → `git push origin feat/amazing-feature`
5. Open a Pull Request

---

## License

Released under the MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**[Back to top](#litmus)**

</div>
