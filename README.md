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
- [x] verify + repair loop
- [x] benchmark set (5 papers so far, growing to 8+)
- [x] web ui
