# Introduction — Paper 3: Glial–Neuronal Signaling Rewiring along AD Progression

**Series note:** This is **Paper 3 of 4** in the SEA-AD spatial Alzheimer's progression series. **It builds on Paper 1** (`sea-ad-spatial-progression-niches` — niche assignments, frozen dataset) **and Paper 2** (`sea-ad-snrna-merfish-state-mapping` — spatially mapped disease states), which together define the cell contexts in which signaling is inferred. Paper 4 builds on this paper's stage-resolved signaling results.

![Concept figure: donors ordered along progression, stage-binned signaling inference, spatial filtering to true neighbors, rewiring statistics, and ROSMAP replication.](figures/01-concept-schematic.png)

*Figure 1: The repository's pipeline in one view — ligand–receptor signaling is inferred within each progression stage, restricted to sender–receiver pairs that actually touch in mapped MERFISH tissue, compared across stages to find gained and lost edges, and re-tested in an independent cohort. (Editable Mermaid source: [docs/figures/concept_figure.md](figures/concept_figure.md).)*

## Background

Brains run on conversation. Neurons do not merely fire at one another across synapses; they exchange secreted ligands with the glia that surround them, and glia signal back. Astrocytes regulate synapse formation, pruning, and metabolism; microglia survey tissue, prune synapses, and respond to damage signals; oligodendrocytes tune myelination in response to neuronal activity. In Alzheimer's disease (AD), this conversation changes profoundly. As amyloid-β plaques and phospho-tau pathology accumulate along the stereotyped progression described by Braak and Braak [1], microglia adopt disease-associated (DAM) states [2] and astrocytes adopt disease-associated (DAA) states [3], each with altered surface receptors and secreted factors. Single-nucleus RNA-seq studies of human AD brain have catalogued the resulting cell-type-specific expression changes [4, 5], including evidence that glial metabolic programs are linked to cognitive resilience [6].

A key technology for turning expression data into hypotheses about cell–cell communication is ligand–receptor inference [9]. Tools such as CellChat [7] and NicheNet [8] combine curated ligand–receptor interaction databases with expression data (and, in NicheNet's case, downstream gene-regulatory evidence) to predict which sender–receiver cell pairs are communicating and through which pathways. Spatial transcriptomics sharpens these inferences substantially, because true signaling requires proximity: a ligand can reach only those receptors within diffusion or contact distance. MERFISH [10] provides exactly this proximity information at single-cell resolution.

The Seattle Alzheimer's Disease Brain Cell Atlas (SEA-AD) [11] combines all the necessary ingredients — matched snRNA-seq and MERFISH from the same donors, quantitative neuropathology, and a continuous pseudo-progression score. Papers 1 and 2 of this series used these data to build, respectively, a map of remodeling spatial niches along progression and uncertainty-quantified maps of molecular disease states in space. This paper addresses the next question: as those niches remodel, how is the *wiring* between glia and neurons — the set of active signaling edges — gained, lost, or rerouted?

## Prior work and gap

Ligand–receptor tools have been applied to AD snRNA-seq data, but nearly always by comparing coarse "AD versus control" groups, which conflates disease stage and ignores where in the tissue the signaling occurs. The pseudo-progression axis of SEA-AD, combined with the spatial context from Papers 1–2, enables stage-resolved, spatially constrained inference for the first time. A second gap is validation: signaling inferences from a single dataset are notoriously fragile [9]. The ROSMAP cohorts [12] — and the recent 2.3-million-nuclei, 427-donor, six-region ROSMAP atlas [6] — provide an external replication cohort (controlled access via the Synapse AD Knowledge Portal DUA — requests must be filed early).

## Research questions

1. Which glial→neuronal and neuronal→glial signaling edges are gained or lost along the pseudo-progression continuum?
2. Does rewiring concentrate in the remodeling niches identified in Paper 1 — that is, is niche remodeling mechanistically coupled to signaling change?
3. Which rewired edges replicate in the independent ROSMAP cohort?

## Data

| Resource | Scale | Access |
|---|---|---|
| SEA-AD snRNA-seq + MERFISH (MTG) | ~1.2M nuclei / ~500K cells, ~84 donors | Open (CELLxGENE / AWS) [11] |
| ROSMAP snRNA-seq (6 regions) | ~2.3M nuclei, 427 donors | **Controlled (Synapse DUA)** [6, 12] |
| Paper 1 niches, Paper 2 mapped states | internal | This series |

## Methods

Donors are binned into progression stages using the Paper 1 frozen pseudo-progression model. Within each stage, CellChat [7] infers cell-type-pair communication networks, and NicheNet [8] prioritizes ligands with downstream regulatory support. Spatial filtering restricts candidate edges to sender–receiver pairs that actually neighbor each other in the Paper 2 mapped MERFISH tissue (using spatial co-occurrence statistics from Squidpy [13]), and edge strength is additionally resolved within Paper 1 niches. Rewiring statistics compare edge presence and strength across stages with donor-level permutation nulls. Top rewired edges are tested for replication in ROSMAP using the same inference pipeline. All results are reported with uncertainty propagated from Paper 2's mapping.

## Expected contributions

- A stage-resolved map of glial–neuronal signaling rewiring along human AD progression, spatially anchored to remodeling niches.
- A prioritized, independently validated set of rewired signaling edges as candidate mechanistic handles (for example, protective versus toxic glial signaling near vulnerable neurons).
- A reusable, spatially constrained signaling-inference workflow for the series.

## Scope and boundary

This repository contains planning, software, and synthetic tests. Empirical outputs are produced under data-use compliance rules (including the ROSMAP DUA) and released only upon owner decision. Inferred signaling is correlational, derived from expression and proximity; it does not establish causal or functional communication, which requires perturbational experiments outside this paper's scope.

## References

1. Braak H, Braak E. Neuropathological stageing of Alzheimer-related changes. *Acta Neuropathologica* 82, 239–259 (1991). doi:10.1007/BF00308809.
2. Keren-Shaul H, Spinrad A, Weiner A, et al. A unique microglia type associated with restricting development of Alzheimer's disease. *Cell* 169, 1276–1290.e17 (2017). doi:10.1016/j.cell.2017.05.018.
3. Habib N, McCabe C, Medina S, et al. Disease-associated astrocytes in Alzheimer's disease and aging. *Nature Neuroscience* 23, 701–706 (2020). doi:10.1038/s41593-020-0624-8.
4. Mathys H, Davila-Velderrain J, Peng Z, et al. Single-cell transcriptomic analysis of Alzheimer's disease. *Nature* 570, 332–337 (2019). doi:10.1038/s41586-019-1195-2. PMID: 31042697.
5. Grubman A, Chew G, Ouyang JF, et al. A single-cell atlas of entorhinal cortex from individuals with Alzheimer's disease reveals cell-type-specific gene expression regulation. *Nature Neuroscience* 22, 2087–2097 (2019). doi:10.1038/s41593-019-0539-4.
6. Mathys H, Boix CA, Akay LA, et al. Single-cell multiregion dissection of Alzheimer's disease. *Nature* 632, 858–868 (2024). doi:10.1038/s41586-024-07606-7. PMID: 39048816.
7. Jin S, Guerrero-Juarez CF, Zhang L, et al. Inference and analysis of cell-cell communication using CellChat. *Nature Communications* 12, 1088 (2021). doi:10.1038/s41467-021-21246-9. PMID: 33597522.
8. Browaeys R, Saelens W, Saeys Y. NicheNet: modeling intercellular communication by linking ligands to target genes. *Nature Methods* 17, 159–162 (2020). doi:10.1038/s41592-019-0667-5. PMID: 31819264.
9. Armingol E, Officer A, Harismendy O, Lewis NE. Deciphering cell–cell interactions and communication from gene expression. *Nature Reviews Genetics* 22, 71–88 (2021). doi:10.1038/s41576-020-00292-x.
10. Chen KH, Boettiger AN, Moffitt JR, Wang S, Zhuang X. Spatially resolved, highly multiplexed RNA profiling in single cells. *Science* 348, aaa6090 (2015). doi:10.1126/science.aaa6090.
11. Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. *Nature Neuroscience* 27, 2366–2383 (2024). doi:10.1038/s41593-024-01774-5.
12. De Jager PL, Ma Y, McCabe C, et al. A multi-omic atlas of the human frontal cortex for aging and Alzheimer's disease research. *Scientific Data* 5, 180142 (2018). doi:10.1038/sdata.2018.142.
13. Palla G, Spitzer H, Klein M, et al. Squidpy: a scalable framework for spatial omics analysis. *Nature Methods* 19, 171–178 (2022). doi:10.1038/s41592-021-01358-2.
