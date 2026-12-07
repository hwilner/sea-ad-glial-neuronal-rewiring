# Concept Figure — Glial-Neuronal Signaling Rewiring

> **Note.** The rendered concept figure is [`01-concept-schematic.png`](01-concept-schematic.png) in this folder — a generated scientific illustration. This file keeps the Mermaid source of the same diagram so it remains editable and re-renderable.

**Caption:** Donors are ordered along the pseudo-progression axis and binned into stages; CellChat and NicheNet infer ligand-receptor signaling per stage; a spatial filter keeps only sender-receiver pairs that actually neighbor each other in the mapped MERFISH tissue; rewiring statistics find edges gained and lost across stages; top edges are tested for replication in ROSMAP.

```mermaid
flowchart LR
    A["1. Progression axis<br/>donors ordered by<br/>progression score"] --> B["2. Stage bins<br/>early / mid / late"]
    B --> C["3. Signaling inference<br/>CellChat + NicheNet<br/>ligand-receptor networks"]
    C --> D["4. Spatial filter<br/>only true neighbors in<br/>MERFISH tissue"]
    D --> E["5. Rewiring statistics<br/>edges gained / lost<br/>across stages, in niches"]
    E --> F["6. ROSMAP replication<br/>427-donor cohort"]
    F -.-> G["Validated rewired edges<br/>for later work"]
```
