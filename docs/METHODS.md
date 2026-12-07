# Methods — Glial–Neuronal Signaling Rewiring along AD Progression

**Audience:** new contributors who are new to data science. This document separates what exists from what is planned, and explains the reasoning behind every planned decision.

## Done

This repository is at the **planning stage**. What exists today:

- Repository scaffolding: `src/` (signaling-inference and network-comparison utilities will live here), `tests/` (synthetic tests), `docs/` (documentation), Python packaging (`pyproject.toml`) with a `pytest` entry point.
- An introduction for general readers (`docs/INTRODUCTION.md`) and an extended plain-language introduction (`docs/EXTENDED_INTRODUCTION.md`).
- A backlog of sixteen issues defining the work plan. Issue
  [#4 Implement ligand–receptor signaling inference utility with synthetic tests](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/4)
  is closed — its utility is the committed `src/signaling.py`. The remaining
  fifteen issues are open and are grouped under four umbrella issues:
  - [#3 Submit ROSMAP Synapse DUA application early](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/3) — gates the ROSMAP work.
  - [#5 Compute rewiring statistics along pseudo-progression](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/5) — children #6, #7, #8 and #9.
  - [#2 Validate rewired edges in ROSMAP](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/2) — children #13, #10 and #14.
  - [#1 Assemble results package and manuscript outline](https://github.com/hwilner/sea-ad-glial-neuronal-rewiring/issues/1) — children #15, #11, #16 and #12.

**Honest status: no analysis code has been run on real data and there are no results yet.** The ROSMAP data-use agreement has not yet been granted, which is why issue #3 (file it early) sits at the top of the practical to-do list.

## Intended

```mermaid
flowchart LR
    A[#3 ROSMAP DUA<br/>file early, runs in background] -.-> E
    B[#4 LR inference utility<br/>+ synthetic tests] --> C[Stage-resolved CellChat /<br/>NicheNet per progression stage]
    P1[Frozen stages<br/>+ niches] --> C
    P2[Mapped states<br/>+ spatial neighbors] --> C
    C --> D[#5 Rewiring statistics<br/>donor-level permutation nulls]
    D --> E[#2 ROSMAP replication<br/>of top edges]
    E --> F[#1 Results package<br/>+ manuscript]
```

### Step 1 — Progression staging (inherited, not rebuilt)

**Plan.** Donors are binned into progression stages using the **frozen** pseudo-progression model from `sea-ad-spatial-progression-niches`.

**Why.** The pseudo-progression axis is the shared timeline across the related analyses. Re-deriving it here would make stage boundaries incomparable with the upstream niche-mapping and state-mapping work. Binning a continuous axis loses information, so edge strength is *also* modeled continuously (see Step 4); bins are for interpretable network displays, models use the continuum.

### Step 2 — Ligand–receptor inference utility (issue #4)

**Plan.** A wrapper that takes per-cell state labels + expression and emits a scored edge list (sender type → receiver type → ligand–receptor pair → score → p-value), with synthetic tests on toy data where planted conversations must be recovered.

**Open decision: CellChat vs NicheNet vs spatially-constrained LR.** We will likely use them as *complementary layers*, but the choice rule is:

| Approach | Strength | Weakness | Choose when |
|---|---|---|---|
| CellChat [1] | Mature communication-probability model; handles complexes and cofactors; good network visualizations | Expression-only evidence; known false positives from co-expression | Building the stage-resolved network backbone — **default** |
| NicheNet [2] | Uses downstream target-gene evidence; better at ranking *functional* ligands | Needs a receiver gene-expression signature; less suited to whole-network enumeration | Prioritizing which ligands actually drive receiver responses |
| Spatially-constrained LR (custom, on the mapped MERFISH states) | Only edges between true neighbors survive; big false-positive reduction | Depends on the upstream mapping quality; thinner literature precedent | The SEA-AD spatial analysis, where proximity is measurable [3] |

**Rule:** CellChat defines the candidate network; NicheNet re-ranks ligands for the top rewired sender–receiver pairs; the spatial filter is applied to *all* candidate edges in the MERFISH analysis. An edge that survives all three is a high-confidence hit.

### Step 3 — Spatial filtering and niche resolution

**Plan.** Restrict candidate edges to sender–receiver pairs that significantly co-occur as neighbors in the mapped MERFISH tissue (Squidpy co-occurrence / neighborhood enrichment [3]), and resolve edge strength *within* the remodeling niches (~8 per section).

**Why.** Ligands act over microns; an edge between cell types that never touch is biologically implausible regardless of expression levels. Niche-resolved edge strength tests the study's central hypothesis: that rewiring concentrates in the early-remodeling niches.

### Step 4 — Rewiring statistics (issue #5)

**Plan.** For each edge, model strength as a function of pseudo-progression at **donor level**, with significance from donor-label permutation nulls; report gained, lost, and rerouted edges ranked by effect size.

**Why permutation nulls.** The null distribution of an edge score under "no progression effect" is unknown analytically (it depends on the network, the mapping, and the spatial filter), so we *simulate* it: shuffle donor stage labels many times, recompute, and ask how extreme the real value is. This makes minimal distributional assumptions — see the decision guide below.

**The multiple-testing burden.** Thousands of ligand–receptor pairs × dozens of sender–receiver pairs × several stages = tens of thousands of simultaneous tests. At p < 0.05, thousands would look significant *by pure chance*. Planned controls:

1. **Benjamini–Hochberg FDR** (q < 0.05) as the primary correction within each edge family — it controls the expected fraction of false discoveries rather than demanding near-impossible per-test certainty.
2. **Pre-registered primary hypotheses** (a short list of biologically motivated edges, e.g. DAM-state microglia → vulnerable neurons) tested with stricter Bonferroni control.
3. **Replication as the ultimate filter:** regardless of discovery p-value, only edges replicating in ROSMAP enter the high-confidence set (issue #2).

Learn more: StatQuest's videos on [p-values, FDR, and permutation tests](https://www.youtube.com/c/joshstarmer); Khan Academy on [hypothesis testing](https://www.khanacademy.org/math/statistics-probability).

### Step 5 — ROSMAP validation (issue #2)

**Plan.** Re-run the identical inference pipeline on ROSMAP snRNA-seq (no spatial data there, so the spatial filter is replaced by co-expression support) and test whether top SEA-AD rewired edges show concordant direction of change with pathology.

**Why.** Single-dataset signaling results are fragile; a pre-committed replication cohort converts "interesting pattern" into "finding." The DUA lead time is why issue #3 exists as its own task.

## Parametric vs non-parametric: a decision guide

- **Parametric tests** assume a data shape (e.g., normal residuals; negative-binomial counts). They give interpretable parameters (an edge's slope along progression) and maximum power when assumptions hold.
- **Non-parametric tests** (permutation, rank-based) assume little beyond exchangeability under the null. Safer for weird distributions and complex pipelines; less interpretable, sometimes less powerful.

```mermaid
flowchart TD
    A[Statistical question] --> B{Is the null distribution<br/>analytically known?}
    B -->|No — composite pipeline<br/>mapping + spatial filter + network| C[Permutation null<br/>donor-level shuffles]
    B -->|Yes| D{Assumptions checkable?<br/>residuals ~ normal, n(donors) adequate}
    D -->|Yes| E[Parametric model<br/>e.g. edge ~ progression, donor-level]
    D -->|No / borderline| F[Rank-based fallback<br/>Spearman, Wilcoxon]
    E --> G[Correct for multiple testing:<br/>BH-FDR primary, Bonferroni for<br/>pre-registered edges]
    C --> G
    F --> G
```

**Concrete rules for this paper:**

1. *Edge discovery along progression:* **non-parametric** donor-level permutation nulls — the pipeline is too composite for analytic nulls.
2. *Edge-strength effect sizes:* **parametric** donor-level linear models (strength ~ progression) for interpretable slopes, with a Spearman fallback if diagnostics fail.
3. *Stage-vs-stage network comparisons* (binned views): permutation tests on network-summary statistics.
4. *ROSMAP replication:* one-directional tests on pre-specified edges only — small test family, so light correction.

## Data-science hygiene

- **Donor is the unit of replication.** ~1.2M nuclei from ~84 donors [4] are 84 independent observations, not 1.2 million. All inference is donor-level; cell-level p-values would be pseudoreplication and are banned from results.
- **Seeds.** Permutation counts, model fits, and any stochastic tool get recorded seeds; every figure regenerates from seed + frozen inputs.
- **Batch effects.** Expression batches correlate with donors; network scores are computed within donor first and combined across donors, so no cross-donor batch can manufacture an edge.
- **Frozen upstream inputs.** The upstream stages/niches and state maps are read-only, versioned inputs. Mapping uncertainty from the state mapping is propagated: edges whose sender/receiver states are low-confidence are flagged, not hidden.
- **Correlational language.** All outputs describe *inferred, spatially consistent signaling* — never causal communication [1, 2].
- **Compliance.** ROSMAP outputs are governed by the Synapse DUA; nothing derived from ROSMAP is released until the DUA permits it.

## References

1. Jin S, Guerrero-Juarez CF, Zhang L, et al. Inference and analysis of cell-cell communication using CellChat. *Nature Communications* 12, 1088 (2021). doi:10.1038/s41467-021-21246-9. PMID: 33597522.
2. Browaeys R, Saelens W, Saeys Y. NicheNet: modeling intercellular communication by linking ligands to target genes. *Nature Methods* 17, 159–162 (2020). doi:10.1038/s41592-019-0667-5. PMID: 31819264.
3. Palla G, Spitzer H, Klein M, et al. Squidpy: a scalable framework for spatial omics analysis. *Nature Methods* 19, 171–178 (2022). doi:10.1038/s41592-021-01358-2.
4. Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. *Nature Neuroscience* 27, 2366–2383 (2024). doi:10.1038/s41593-024-01774-5.
