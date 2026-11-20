# SEA-AD Glial–Neuronal Signaling Rewiring (Paper 3)

## Introduction

This independent research repository plans and tracks an analysis of
glial–neuronal ligand–receptor signaling rewiring along Alzheimer's disease
progression, with external validation in ROSMAP. It provides data-free
signaling-inference utilities for transparent review and extension. See
[docs/INTRODUCTION.md](docs/INTRODUCTION.md) for a general-audience
introduction.

## Extended introduction

This is **Paper 3** of the SEA-AD spatial Alzheimer's progression series
(4 papers). **It builds on Papers 1 and 2** (`sea-ad-spatial-progression-niches`,
`sea-ad-snrna-merfish-state-mapping`): niche assignments from Paper 1 and
spatially mapped disease states from Paper 2 define the sender–receiver cell
contexts analyzed here. The extended plain-language introduction
([docs/EXTENDED_INTRODUCTION.md](docs/EXTENDED_INTRODUCTION.md)) explains the
biology and the series context; concept figures live in
[docs/figures/](docs/figures/).

## Materials and methods

[docs/METHODS.md](docs/METHODS.md) defines the planned pipeline and its
decision rules: progression staging inherited frozen from Paper 1;
CellChat-style ligand–receptor inference with NicheNet re-ranking and a
spatial filter on Paper 2 maps (Step 2, open-decision table); donor-level
permutation nulls with BH-FDR primary and Bonferroni for pre-registered edges
(Step 4); parametric-vs-non-parametric decision guide; and hygiene rules —
donor as the unit of replication, recorded seeds, within-donor scoring,
frozen upstream inputs, correlational language only, ROSMAP Synapse DUA
compliance. The committed, data-free inference utility is `src/signaling.py`
(Hill-function communication score, geometric-mean complexes, seeded
label-permutation p-values, per-stage stratification), validated on synthetic
planted conversations in `tests/test_signaling.py` against the versioned
curated pair table `data/lr_pairs.csv` (24 pairs, v1.0).

## Results

**Current status:** planning stage; no empirical calculation has been run on
real data. ROSMAP DUA must be requested early (issue #3). The pre-registered
results skeleton — captioned paper-style tables and planned figures, each
linked to its authorizing issue — lives in
[docs/RESULTS.md](docs/RESULTS.md), including the completed validation record
(Table 6) for the committed inference utility.

Planned work, mapped to the atomic issue backlog:

| Planned work | Expected outcome | Issues |
|---|---|---|
| Ligand–receptor inference utility + synthetic tests | Data-free scoring utility | #4 (closed) |
| Rewiring statistics along pseudo-progression | Ranked gained/lost edges, FDR-controlled | #5 umbrella → #6, #7, #8, #9 |
| External validation in ROSMAP multi-region snRNA-seq | Replication report (requires Synapse DUA) | #3 → #2 umbrella → #13, #10, #14 |
| Results package and manuscript | Figures, replication summary, outline | #1 umbrella → #15, #11, #16, #12 |

## What is included

| Path | Contents |
|---|---|
| `src/` | In-memory signaling-inference and network-comparison utilities (added as issues are completed). |
| `tests/` | Synthetic tests for signaling-scoring invariants. |
| `docs/` | Research status, methods scope, pre-registered results skeleton, and contribution guidance. |
| `data/` | Versioned curated ligand–receptor pair table (`lr_pairs.csv`, v1.0). |
| `pyproject.toml` | Project metadata, the declared dependency set and the pytest configuration. |
| `tools/` | Repository guards that keep the documentation and the suite in agreement. |

## Use and validation

Install the project and its test dependencies in an isolated environment, then
run:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

`numpy` is the only runtime dependency and `pytest` is the only test
dependency; both are declared in `pyproject.toml`, so the command above
installs exactly what the CI workflow exercises.

Latest validation (2026-11-20, branch
`chore/daily-2026-11-20-glial-neuronal-rewiring`, Python 3.11, CPU, numpy
2.4.6): 59/59 synthetic tests pass in 0.48 s; planted conversations recovered
at the hand-computed score with permutation p = 0.005; curated table loads
(24 pairs, v1.0). Full record:
[docs/VERIFICATION.md](docs/VERIFICATION.md); the earlier validation of the
inference utility itself is [docs/RESULTS.md](docs/RESULTS.md), Table 6.

## Keywords

Alzheimer's disease, SEA-AD, ROSMAP, ligand–receptor analysis, CellChat, NicheNet, glia, computational neuroscience, reproducible research.

## Documentation

- [Introduction for new readers](docs/INTRODUCTION.md)
- [Extended introduction](docs/EXTENDED_INTRODUCTION.md)
- [Methods](docs/METHODS.md)
- [Results (pre-registered skeleton + validation record)](docs/RESULTS.md)
