# Introduction — Paper 3: Glial–Neuronal Signaling Rewiring along AD Progression

**Series note:** This is **Paper 3 of 4** in the SEA-AD spatial Alzheimer's progression series. **It builds on Paper 1** (`sea-ad-spatial-progression-niches` — niche assignments, frozen dataset) **and Paper 2** (`sea-ad-snrna-merfish-state-mapping` — spatially mapped disease states), which together define the cell contexts in which signaling is inferred. Paper 4 builds on this paper's stage-resolved signaling results.

## Background

Glial–neuronal communication is central to Alzheimer's pathophysiology, but how ligand–receptor signaling is *rewired* along a continuous disease trajectory — rather than between case/control labels — is unresolved. SEA-AD's pseudo-progression score and spatial data enable stage-resolved inference; ROSMAP (Mathys et al., *Nature* 2024; 2.3M nuclei, 427 donors, 6 regions) provides an external validation cohort (controlled access via Synapse AD Knowledge Portal DUA — request early).

## Research questions

1. Which glial→neuronal and neuronal→glial signaling edges are gained or lost along pseudo-progression?
2. Does rewiring concentrate in the remodeling niches identified in Paper 1?
3. Which rewired edges replicate in ROSMAP?

## Data

| Resource | Scale | Access |
|---|---|---|
| SEA-AD snRNA-seq + MERFISH | ~84 donors | Open (CELLxGENE / AWS) |
| ROSMAP snRNA-seq | 2.3M nuclei, 427 donors | **Controlled (Synapse DUA)** |
| Papers 1–2 outputs | internal | This series |

## Methods

CellChat/NicheNet signaling inference per progression stage, edge-level rewiring statistics, niche-resolved spatial context (from Papers 1–2), replication analysis in ROSMAP.

## Expected contributions

- A stage-resolved map of glial–neuronal signaling rewiring in AD.
- An independently validated, prioritized set of rewired signaling edges.

## Scope and boundary

This repository contains planning, software, and synthetic tests. Empirical outputs are produced under data-use compliance rules (including the ROSMAP DUA) and released only upon owner decision. Inferred signaling is correlational and does not establish causal communication.
