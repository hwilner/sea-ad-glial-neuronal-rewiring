# SEA-AD Glial–Neuronal Signaling Rewiring (Paper 3)

This independent research repository plans and tracks an analysis of glial–neuronal ligand–receptor signaling rewiring along Alzheimer's disease progression, with external validation in ROSMAP. It provides data-free signaling-inference utilities for transparent review and extension.

## Series position

This is **Paper 3** of the SEA-AD spatial Alzheimer's progression series (4 papers). **It builds on Papers 1 and 2** (`sea-ad-spatial-progression-niches`, `sea-ad-snrna-merfish-state-mapping`): niche assignments from Paper 1 and spatially mapped disease states from Paper 2 define the sender–receiver cell contexts analyzed here.

## Research plan

| Planned work | Expected outcome |
|---|---|
| Ligand–receptor inference per progression stage (CellChat/NicheNet) | Stage-resolved glial–neuronal signaling networks. |
| Rewiring statistics along pseudo-progression | Ranked list of gained/lost signaling edges. |
| External validation in ROSMAP multi-region snRNA-seq | Replication report (ROSMAP requires Synapse DUA). |
| Spatial-context integration from Papers 1–2 | Niche-resolved signaling maps. |

**Current status:** planning stage; no empirical calculation has been run. ROSMAP DUA must be requested early.

## What is included

| Path | Contents |
|---|---|
| `src/` | In-memory signaling-inference and network-comparison utilities (added as issues are completed). |
| `tests/` | Synthetic tests for signaling-scoring invariants. |
| `docs/` | Research status, methods scope, and contribution guidance. |

## Use and validation

Install the Python requirements in an isolated environment, then run:

```bash
python -m pytest -q
```

## Keywords

Alzheimer's disease, SEA-AD, ROSMAP, ligand–receptor analysis, CellChat, NicheNet, glia, computational neuroscience, reproducible research.

## Documentation

- [Introduction for new readers](docs/INTRODUCTION.md)
