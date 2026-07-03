# paper-reproduction-agent

An agent that reads an ML paper (PDF), extracts the claimed result, writes the
analysis pipeline itself, runs it in a sandbox, and checks whether the number
actually reproduces.

Work in progress — building this out over the next two weeks.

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

## Status

- [x] claim extraction from pdfs
- [x] pipeline code generation
- [x] docker sandbox runner
- [ ] verify + repair loop
- [ ] benchmark set (8-12 papers)
- [ ] web ui
