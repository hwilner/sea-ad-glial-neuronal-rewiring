# Extended Introduction — Paper 3: How Alzheimer's Rewires the Brain's Cell-to-Cell Conversations

![Concept figure: donors ordered along progression, stage-binned signaling inference, spatial filtering to true neighbors, rewiring statistics, and ROSMAP replication.](figures/01-concept-schematic.png)

*Figure: the pipeline in one view — signaling is inferred within each progression stage, restricted to cell pairs that actually touch in mapped MERFISH tissue, compared across stages to find gained and lost conversations, and re-tested in an independent cohort.*

> **Series note.** This is **Paper 3 of 4** in the SEA-AD spatial Alzheimer's progression series. **It builds on Paper 1** (`sea-ad-spatial-progression-niches` — which mapped 1.89M MERFISH cells from 27 donors and 69 sections into ~8 remodeling niches per section, with top neighborhood enrichment L4 IT – L5 IT at z = 31.2) **and Paper 2** (`sea-ad-snrna-merfish-state-mapping` — which maps deep molecular disease states onto those spatial coordinates). Paper 1 gave us the *where*, Paper 2 the *who-and-what-state*; this paper asks **who is talking to whom, and how the conversation changes as Alzheimer's progresses**. Paper 4 (`sea-ad-cross-region-extension`) tests whether our findings generalize across brain regions.

**Who this is for:** readers with zero biology or academic background.

![Data collection and measurement workflow: cell-type resolved spatial expression from SEA-AD is used to infer glial-neuronal ligand-receptor signaling, with an independent ROSMAP cohort used for validation](figures/02-data-collection.png)

*Data workflow: Cell-type resolved spatial expression from SEA-AD is used to infer glial-neuronal ligand-receptor signaling, with an independent ROSMAP cohort used for validation.*

## 1. The one-sentence version

Brain cells constantly "text" each other with chemical messages, Alzheimer's disease garbles and reroutes those texts — especially between support cells (glia) and neurons — and this paper plans to map exactly which conversations are gained, lost, or hijacked as the disease advances.

## 2. Cells texting each other: ligand–receptor signaling from scratch

Cells cannot speak, but they can send chemical messages. The system works like texting with a password:

- The **sender** cell releases a small molecule called a **ligand** — the text message.
- The **receiver** cell displays a **receptor** on its surface — a lock that only one shape of message fits.
- When ligand meets receptor, the receiver cell changes its behavior: divide, move, calm down, attack, eat something.

This is called **ligand–receptor signaling**, and it runs everything from development to immune responses. In the brain, the most important conversations are between **neurons** (the wiring) and **glia** (the support staff):

- **Astrocytes** (caretakers) tell neurons when to build new connections and recycle their spent neurotransmitter.
- **Microglia** (immune janitors/guards) prune weak synapses — literally eating away unused connections — and respond to distress calls from injured neurons.
- **Oligodendrocytes** adjust the insulation on neuronal wires in response to how much the wires are used.

In a healthy brain this is a well-run group chat. In Alzheimer's, two protein pathologies (amyloid plaques and tau tangles) accumulate in a stereotyped sequence described by Braak and Braak [1], and the chat degrades. Microglia switch into the disease-associated (DAM) state [2] — guards who have put on firefighting gear — and astrocytes into the disease-associated (DAA) state [3], each now expressing *different receptors* and sending *different ligands*. Single-nucleus RNA sequencing studies have catalogued these shifts in human AD brain [4, 5], including hints that some glial programs protect cognition [6]. But a catalogue of changed genes is not a map of changed *conversations*. That map is what this paper plans to build.

## 3. How do you eavesdrop on cells? CellChat and NicheNet

We cannot watch ligands fly between cells in human brain tissue. What we *can* measure — with RNA sequencing — is which ligand genes each cell has switched on and which receptor genes its neighbors have switched on. From that, we can *infer* likely conversations. Before naming any tool, here is the whole idea on a toy example with made-up numbers.

Suppose the phonebook of known message–lock pairs has two entries: ligand "CALM" fits receptor "calm-R", and ligand "ALARM" fits receptor "alarm-R". We measure average gene activity in astrocytes (senders) and in the neurons next to them (receivers):

| message → lock | sender astrocytes (ligand activity) | receiver neurons (receptor activity) | conversation score = sender × receiver |
|---|---|---|---|
| CALM → calm-R | 6 | 5 | 30 |
| ALARM → alarm-R | 1 | 1 | 1 |

The score is just a product: a conversation can only be loud if *both* sides are loud — a shouted message with no lock on the other end (6 × 0) scores zero, and so does a displayed lock nobody is messaging (0 × 5). In this toy tissue, astrocytes are mainly telling neurons to calm down.

Is a score of 30 impressive? Only relative to chance. So we do the same trick Paper 1 used for neighbor counts: **shuffle the cell-type labels** (relabel cells at random, keeping all measurements), recompute the score, and repeat many times. If shuffled datasets routinely also produce ~30, the real score means nothing; if shuffles give 2, 5, 1, 4, then 30 is far above anything random relabeling produced, and we trust it. That is the entire logic of the "permutation nulls" and "communication probabilities" below.

Now the two tools automate this at scale:

- **CellChat** [7] takes a curated phonebook of known ligand–receptor pairs and computes the product-style score for every sender–receiver cell-type pair, adjusted for how many cells of each type exist and checked against the label-shuffle trick. Analogy: if Alice's phone shows she typed a message and Bob's phone shows his ringer is on and he has Alice's number, a text probably went through.
- **NicheNet** [8] goes one step further: it checks whether the receiver's *downstream genes* — the genes already known, from prior experiments, to respond to that ligand — actually changed in the receiving cells. Toy version: science says ligand CALM normally switches on receiver genes G1, G2, G3. In our neurons, the genes that changed are G1, G2, and G9. Two of CALM's three known fingerprints appear — evidence that CALM really arrived and acted, not just that it was sent. Analogy: not just "the text was delivered" but "Bob then did the thing the text asked." That regulatory evidence makes NicheNet better at prioritizing which ligands are driving real change.

The core CellChat shorthand, after the toy table:

> **P(ligand L from sender A → receptor R on receiver B) ∝ mean expression of L in A × mean expression of R in B, rescaled by how many cells of each type exist and compared against shuffled label nulls.**

*Plain sentence:* a conversation scores high when senders strongly express the message *and* receivers strongly express the matching lock — the multiplication from the toy table — and we only trust scores that beat what random relabeling of cells would produce. ("∝" means "proportional to": the score grows as the product grows, up to rescaling.)

NicheNet's core scoring is:

> **ligand activity(L) = how well L's known target genes predict the observed gene-expression changes in the receiver (an AUC-like score).**

*Plain sentence:* a ligand is "active" when the genes it is known to switch on are precisely the genes that did switch on in the receiving cells — the fingerprint match from the toy example. ("AUC" is just a standard way to grade such fingerprint lists: how often a truly changed gene ranks above an unchanged one.)

Free resources for the underlying math and stats:

- StatQuest: [AUC, ROC, and machine-learning basics](https://www.youtube.com/c/joshstarmer) — NicheNet's scoring and model evaluation intuition.
- Khan Academy: [probability and statistical inference](https://www.khanacademy.org/math/statistics-probability) — null hypotheses, p-values, permutation tests.
- Seeing Theory: [seeing-theory.brown.edu](https://seeing-theory.brown.edu/) — interactive chapters on probability and inference.
- 3Blue1Brown: [Essence of linear algebra](https://www.3blue1brown.com/topics/linear-algebra) — for the network/matrix view of cell–cell interactions.

## 4. Why "where" matters: spatial constraint

A text only arrives if the phones are in range. Ligands diffuse over tiny distances or require direct contact, so **only neighboring cells can realistically signal**. Dissociated sequencing (the blender) cannot see neighbors — but MERFISH [9] can. That is why Paper 2's mapped MERFISH tissue is the launchpad for this paper: we plan to restrict candidate ligand–receptor edges to sender–receiver pairs that actually sit next to each other in real tissue, using the same neighbor-counting statistics as Paper 1 [12]. This one filter removes a huge fraction of the false positives that plague blend-only signaling studies.

```mermaid
flowchart LR
    P1[Paper 1: niches<br/>WHERE tissue remodels] --> C{Spatial filter:<br/>are sender & receiver<br/>actually neighbors?}
    P2[Paper 2: mapped states<br/>WHO is where, in which state] --> C
    DB[(Ligand–receptor<br/>phonebook database)] --> CC[CellChat / NicheNet<br/>per progression stage]
    C --> CC
    CC --> R[Rewiring statistics:<br/>which edges gained / lost<br/>along progression]
    R --> V[ROSMAP validation:<br/>do top edges replicate?]
```

## 5. What "rewiring" means here

Most AD signaling studies compare two buckets — "AD" versus "control." That is like comparing a city's traffic at 3 a.m. and 6 p.m. and declaring one change: it conflates everything in between. SEA-AD gives each donor a continuous **pseudo-progression score** [10] — a position on the disease timeline built from quantitative pathology — and Paper 1 froze that model. We therefore plan to bin donors into stages and ask, *stage by stage*: which glia→neuron edges appear? Which vanish? Which reroute from one receiver to another? A **rewired edge** is simply a conversation whose strength changes significantly along that timeline — "significantly" meaning: bigger than the changes we see when we shuffle the stage labels on donors, the same shuffle-test logic as in Section 3, one level up. And because Paper 1 found niches that remodel early, we can ask the sharper question: is the rewiring *concentrated inside the remodeling niches* — is the tissue restructuring mechanistically coupled to the conversation change?

```mermaid
flowchart TB
    P1[Paper 1<br/>sea-ad-spatial-progression-niches<br/>remodeling niches] --> P3
    P2[Paper 2<br/>sea-ad-snrna-merfish-state-mapping<br/>states in space] --> P3
    P3[Paper 3: THIS REPO<br/>sea-ad-glial-neuronal-rewiring<br/>stage-resolved signaling rewiring] --> P4[Paper 4<br/>sea-ad-cross-region-extension<br/>do rewired edges generalize?]
```

## 6. Trust, but verify: ROSMAP replication

Signaling inferences from a single dataset are famously fragile — small analytic choices flip the answer. So this paper pre-commits to external validation: the **ROSMAP** cohorts [11], including a recent 2.3-million-nucleus, 427-donor, six-region atlas [6], provide an independent replication set. Access is controlled through a Synapse data-use agreement, so the application must be filed early (it is literally one of our tracked issues). Only rewired edges that replicate in ROSMAP will be presented as high-confidence findings. Everything else is labeled exploratory.

A second honesty note: inferred signaling is **correlational**. Expression plus proximity suggest a conversation; they do not prove one, and they certainly do not prove that blocking it would change the disease. Causal claims require perturbation experiments that are outside this paper's scope — and the paper says so.

## 7. What this paper will contribute

1. A stage-resolved map of glial–neuronal signaling rewiring along the human AD progression continuum, anchored in real tissue space.
2. A prioritized, externally replicated set of gained/lost edges — candidate mechanistic handles, e.g. protective versus toxic glial signals near vulnerable neurons.
3. A reusable, spatially constrained signaling workflow that Paper 4 carries to new brain regions.

## References

1. Braak H, Braak E. Neuropathological stageing of Alzheimer-related changes. *Acta Neuropathologica* 82, 239–259 (1991). doi:10.1007/BF00308809.
2. Keren-Shaul H, Spinrad A, Weiner A, et al. A unique microglia type associated with restricting development of Alzheimer's disease. *Cell* 169, 1276–1290.e17 (2017). doi:10.1016/j.cell.2017.05.018.
3. Habib N, McCabe C, Medina S, et al. Disease-associated astrocytes in Alzheimer's disease and aging. *Nature Neuroscience* 23, 701–706 (2020). doi:10.1038/s41593-020-0624-8.
4. Mathys H, Davila-Velderrain J, Peng Z, et al. Single-cell transcriptomic analysis of Alzheimer's disease. *Nature* 570, 332–337 (2019). doi:10.1038/s41586-019-1195-2. PMID: 31042697.
5. Grubman A, Chew G, Ouyang JF, et al. A single-cell atlas of entorhinal cortex from individuals with Alzheimer's disease reveals cell-type-specific gene expression regulation. *Nature Neuroscience* 22, 2087–2097 (2019). doi:10.1038/s41593-019-0539-4.
6. Mathys H, Boix CA, Akay LA, et al. Single-cell multiregion dissection of Alzheimer's disease. *Nature* 632, 858–868 (2024). doi:10.1038/s41586-024-07606-7. PMID: 39048816.
7. Jin S, Guerrero-Juarez CF, Zhang L, et al. Inference and analysis of cell-cell communication using CellChat. *Nature Communications* 12, 1088 (2021). doi:10.1038/s41467-021-21246-9. PMID: 33597522.
8. Browaeys R, Saelens W, Saeys Y. NicheNet: modeling intercellular communication by linking ligands to target genes. *Nature Methods* 17, 159–162 (2020). doi:10.1038/s41592-019-0667-5. PMID: 31819264.
9. Chen KH, Boettiger AN, Moffitt JR, Wang S, Zhuang X. Spatially resolved, highly multiplexed RNA profiling in single cells. *Science* 348, aaa6090 (2015). doi:10.1126/science.aaa6090.
10. Gabitto MI, Travaglini KJ, Rachleff VM, et al. Integrated multimodal cell atlas of Alzheimer's disease. *Nature Neuroscience* 27, 2366–2383 (2024). doi:10.1038/s41593-024-01774-5.
11. De Jager PL, Ma Y, McCabe C, et al. A multi-omic atlas of the human frontal cortex for aging and Alzheimer's disease research. *Scientific Data* 5, 180142 (2018). doi:10.1038/sdata.2018.142.
12. Palla G, Spitzer H, Klein M, et al. Squidpy: a scalable framework for spatial omics analysis. *Nature Methods* 19, 171–178 (2022). doi:10.1038/s41592-021-01358-2.
