# Q-Genesis research papers

**Axyndra Research** · [Project overview](https://axyndra-research.org/q-genesis/) · [Ising experiments](https://github.com/Axyndra-Research/axyndra-rg-ising) · [Optimization library](https://github.com/Axyndra-Research/axyndra-opt)

When does the structure of a problem help a classical solver? These three preprints by Christopher Aleman follow that question from GPU algorithms for spin glasses to public optimization benchmarks.

| Start with | Read | Inspect |
| --- | --- | --- |
| **1. GPU Ising optimization** — how the algorithm works | [Zenodo preprint](https://doi.org/10.5281/zenodo.24962918) | [LaTeX](paper1/main.tex) · [Figures](paper1/figures/) · [Code archive](https://doi.org/10.5281/zenodo.24957788) |
| **2. Structural limits** — where gains disappear | [PDF](paper2/main.pdf) · [Zenodo](https://doi.org/10.5281/zenodo.24985384) | [LaTeX](paper2/main.tex) · [Figures](paper2/figures/) · [Code v0.2.0](https://github.com/Axyndra-Research/axyndra-rg-ising/releases/tag/v0.2.0) |
| **3. QOBLIB** — how to check specific benchmark submissions | [PDF](paper3/main.pdf) · [Zenodo](https://doi.org/10.5281/zenodo.24985386) | [LaTeX](paper3/main.tex) · [Code v0.1.0](https://github.com/Axyndra-Research/axyndra-opt/releases/tag/v0.1.0) |
| **8. Overthinking Cliff (Path B)** — Concise-R1, Catalyzed Finetuning & Thinking RLVR | [PDF](paper8/main.pdf) · [Zenodo](https://doi.org/10.5281/zenodo.25585237) | [LaTeX](paper8/main.tex) · [Code v1.0.0](https://github.com/Axyndra-Research/axyndra-path-b/releases/tag/v1.0.0) |

## Reproduce a result

### 1. Check a single graph

*Sparse Real-Space Domain Renormalization for GPU Ising Optimization: Shiloach–Vishkin Coarsening, Adaptive Parallel Tempering, and Million-Spin Scaling*

The algorithm groups spins into domains and searches over collective moves. Start with the [mathematical specification](https://github.com/Axyndra-Research/axyndra-rg-ising/blob/main/PAPER_SPEC.md) for an independent implementation. To run the authors’ code, follow the [setup instructions](https://github.com/Axyndra-Research/axyndra-rg-ising#readme) and use the `smoke` suite on G11. Matching one graph checks the setup. The scaling results require separate experiments.

### 2. Look for a counterexample

*Toward Structure-Aware Classical Computation: Computational Phase Diagrams, Correlation-Core Emergent Geometry, and Honest Failure Boundaries of GPU Multi-Scale Renormalization*

Compare the [rewiring experiments](paper2/figures/fig1_rewiring_phase_diagram.pdf) with the [failure cases](paper2/figures/fig4_honest_failure_boundaries.pdf). In the weight-rounding experiment, the authors reported no improvement over coordinate descent in 192 row-level trials across four conditions. A useful replication keeps the baseline, time budget and problem family explicit.

[Download the Paper 2 release PDF](https://github.com/Axyndra-Research/axyndra-papers/releases/download/v2026.12/Axyndra_Paper2_Phase_Diagrams_CorrTunnel.pdf)

### 3. Trace a benchmark entry

*Structure-First GPU+Exact Hybrid Optimization: Breaking Three ZIB-QOBLIB Tracks on a Single Consumer RTX 4090 (and Honest Failure Boundaries)*

Match the instance ID in the manuscript to its upstream submission, then check the objective, feasibility and any optimality certificate. A feasible solution can improve a published score without proving optimality. Rankings in the paper refer to the comparison at the time of the study.

| Track | Upstream submission |
| --- | --- |
| Network design | [08-network · #109](https://github.com/ZIB-AOPT/QOBLIB/pull/109) |
| Portfolio optimization | [06-portfolio · #110](https://github.com/ZIB-AOPT/QOBLIB/pull/110) |
| Steiner packing | [04-steiner · #111](https://github.com/ZIB-AOPT/QOBLIB/pull/111) |

[Download the Paper 3 release PDF](https://github.com/Axyndra-Research/axyndra-papers/releases/download/v2026.12/Axyndra_Paper3_QOBLIB_Triple_Crown_AxyndraOpt.pdf)

## Build the manuscripts

Each paper includes REVTeX 4.2 source and a BibTeX bibliography. From a checkout of this repository, use a TeX distribution with REVTeX 4.2, the packages listed in `main.tex` and `latexmk`. Substitute `paper2` or `paper3` to build a different manuscript.

```sh
cd paper1
latexmk -pdf main.tex
```

| Directory | Bibliography | Overleaf bundle | Submission source |
| --- | --- | --- | --- |
| [Paper 1](paper1/) | [BibTeX](paper1/references.bib) | [ZIP](paper1/overleaf-submission.zip) | [TAR.GZ](paper1/arxiv-submission.tar.gz) |
| [Paper 2](paper2/) | [BibTeX](paper2/references.bib) | [ZIP](paper2/overleaf-submission.zip) | [TAR.GZ](paper2/arxiv-submission.tar.gz) |
| [Paper 3](paper3/) | [BibTeX](paper3/references.bib) | [ZIP](paper3/overleaf-submission.zip) | [TAR.GZ](paper3/arxiv-submission.tar.gz) |

The builds use the included vector figures. Regenerating them with the [Paper 1](paper1/generate_figures.py) or [Paper 2](paper2/generate_figures.py) scripts requires additional experiment logs under `results/`. The Paper 1 script writes to `paper/figures/`, while its manuscript reads from `paper1/figures/`.

## Cite or report a discrepancy

Use the relevant Zenodo record for citation metadata. For experiments, include the software tag or commit, hardware, seed, time budget and the table or figure you checked. The authors welcome both matches and disagreements.

[Email Christopher Aleman](mailto:chris@axyndra-research.org) · [@axyndraresearch](https://x.com/axyndraresearch)
