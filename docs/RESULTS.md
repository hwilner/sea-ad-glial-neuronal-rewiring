# Results — Paper 3: Glial–Neuronal Signaling Rewiring along AD Progression

**Status: pre-registered skeleton.** This repository is at the planning stage: no
empirical analysis has been run on real data, and no SEA-AD or ROSMAP results
exist yet. Tables 1–5 and Figures 1–2 below are **structural placeholders** that
fix, in advance, what will be reported and in what format — each is linked to
the backlog issue that authorizes the underlying analysis. Placeholder cells
are marked *pending*. Table 6 is completed: it records the synthetic-data
validation of the committed signaling-inference utility (closed issue #4).

Hygiene rules carried into every table (see `docs/METHODS.md`): the **donor**
is the unit of replication; all inference is donor-level; every stochastic
step records its seed; all outputs describe *inferred, spatially consistent
signaling* — no causal language.

## Table 1. Stage-resolved glial–neuronal signaling network summary

**Authorizing issues:** [#5](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/5)
(umbrella) with [#7](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/7);
inference utility per closed [#4](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/4).
Stage bins use Paper 1's frozen pseudo-progression model; contexts are Paper 2
mapped states. *Pre-registered placeholder.*

| Progression stage | Donors (n) | Contexts scored (n) | Candidate edges (n) | Edges passing spatial filter (n) | Median edge score |
|---|---|---|---|---|---|
| Early | *pending* | *pending* | *pending* | *pending* | *pending* |
| Intermediate | *pending* | *pending* | *pending* | *pending* | *pending* |
| Late | *pending* | *pending* | *pending* | *pending* | *pending* |

## Table 2. Ranked rewired signaling edges along pseudo-progression

**Authorizing issues:** [#5](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/5)
(umbrella) with [#7](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/7),
[#8](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/8),
[#9](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/9).
Effect sizes from donor-level linear models (strength ~ progression, Spearman
fallback); significance from donor-label permutation nulls with
Benjamini–Hochberg FDR. *Pre-registered placeholder.*

| Rank | Sender → Receiver | LR pair | Direction (gained/lost) | Effect size (slope) | Permutation p | BH-FDR q |
|---|---|---|---|---|---|---|
| 1 | *pending* | *pending* | *pending* | *pending* | *pending* | *pending* |
| 2 | *pending* | *pending* | *pending* | *pending* | *pending* | *pending* |
| … | *pending* | *pending* | *pending* | *pending* | *pending* | *pending* |

## Table 3. Multiple-testing control summary

**Authorizing issues:** [#6](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/6)
(pre-registered edge-level testing procedure) and
[#8](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/8).
*Pre-registered placeholder.*

| Test family | Tests (n) | Correction | Threshold | Discoveries (n) |
|---|---|---|---|---|
| Discovery edge screen (all edges) | *pending* | BH-FDR | q < 0.05 | *pending* |
| Pre-registered primary edges | *pending* | Bonferroni | *pending* | *pending* |
| ROSMAP replication (pre-specified edges only) | *pending* | Light (small family) | *pending* | *pending* |

## Table 4. Niche-resolved rewiring breakdown (Paper 1 niches)

**Authorizing issue:** [#9](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/9).
Tests the central hypothesis that rewiring concentrates in Paper 1's
early-remodeling niches. *Pre-registered placeholder.*

| Niche (Paper 1) | Sections present (n) | Rewired edges (n) | Gained (n) | Lost (n) | Mean |effect size| |
|---|---|---|---|---|---|---|
| *pending* | *pending* | *pending* | *pending* | *pending* | *pending* |

## Table 5. ROSMAP external replication summary

**Authorizing issues:** [#2](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/2)
(umbrella) with [#13](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/13),
[#10](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/10),
[#14](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/14),
[#11](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/11);
requires the Synapse DUA
([#3](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/3)).
Non-replicating edges will be reported, not dropped. *Pre-registered placeholder.*

| SEA-AD rewired edge (sender → receiver, LR pair) | Discovery direction | ROSMAP direction | Concordant? | ROSMAP effect size | Replication verdict |
|---|---|---|---|---|---|
| *pending* | *pending* | *pending* | *pending* | *pending* | *pending* |

**Summary row (planned):** replication rate = *pending* of *pending* tested
edges concordant; effect-size correlation (SEA-AD vs ROSMAP) = *pending*.

## Figure 1 (planned). Stage-resolved rewiring network diagrams

**Authorizing issue:** [#15](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/15).
Per-stage glial–neuronal networks (early/intermediate/late), edge width ∝
communication score, gained edges and lost edges highlighted relative to the
early-stage backbone. Regenerable from committed code + frozen inputs + seed.

## Figure 2 (planned). Rewiring along pseudo-progression and niche enrichment

**Authorizing issue:** [#15](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/15).
Left: edge-strength trajectories along the continuous pseudo-progression axis
for top rewired edges (donor-level points, fitted slopes). Right: niche-level
enrichment of rewired edges (Table 4 rendered).

## Table 6. Validation record — signaling-inference utility (synthetic data)

**Completed this run (2026-10-21).** Records the synthetic-data validation of
`src/signaling.py` (closed issue
[#4](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/4)) on
`main` @ `bb80c67`. Suite: `tests/test_signaling.py`, 56 tests, unittest-based,
run via `python -m unittest discover -s tests -v` (README's
`python -m pytest -q` collects the same unittest.TestCase suite). Environment:
Python 3.12, CPU, numpy 2.2.5, no other dependencies.

| Check | Expectation (planted ground truth) | Observed | Pass |
|---|---|---|---|
| Full suite | 56/56 pass | 56/56 pass, 0.19 s | ✅ |
| Planted TGFB1→TGFBR1+TGFBR2 edge is top-ranked | score = 0.64 (hill(2.0)·hill(2.0)) | 0.64 | ✅ |
| Planted CX3CL1→CX3CR1 edge is second-ranked | score = 0.64 | 0.64 | ✅ |
| Permutation p-values (199 perms, seed 7) flag planted edges | p ≤ 0.05 | p = 0.005 (both) | ✅ |
| Background edges not significant | median p > 0.5 | median p = 1.0 | ✅ |
| Curated LR table loads (data/lr_pairs.csv) | ≥ 20 pairs, version 1.0 | 24 pairs, v1.0 | ✅ |
| Determinism / seeding, stage isolation, validation errors | per suite | per suite | ✅ |

**Verification note:** clean-room copies of `conftest.py`, `src/__init__.py`,
`src/signaling.py`, and `data/lr_pairs.csv` were verified bit-identical to the
committed blobs by git blob-SHA parity. The `tests/test_signaling.py` copy
differs from committed blob `b5b2588` by exactly 1 byte (24,813 vs 24,812
bytes; all-ASCII, no tabs or trailing whitespace) — an unlocated transcription
artifact of the offline copy path; the suite outcome above is unaffected at
the Python-semantics level.

**Deferred (needs environment/data):** real-data analyses — stage-resolved
inference (#5 umbrella), rewiring nulls/FDR (#8), ranked table (#9), ROSMAP
replication (#2 umbrella, DUA-gated by #3), figures (#15), results package
(#1 umbrella) and its reproducibility re-run (#16).
