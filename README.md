# Deployable 3D architectures from wafer-fabricated precursors

Code and data accompanying the paper:

> **Deployable 3D architectures from wafer-fabricated precursors**
> Yue Wang, Kelvin Shum, Yuyang Song, Tian Chen. *Nature Communications* (2026).
> Paper DOI: `[TBD on publication]` · Archived release: <https://doi.org/10.5281/zenodo.20393900>

## Overview

This repository contains the custom code used to design, simulate, and analyze deployable 3D mesoscale structures fabricated from planar wafer precursors. The core task is to convert a target doubly-curved 3D surface into a manufacturable, spatially heterogeneous 2D bistable-auxetic precursor pattern, together with the finite-element, optics, and image-reconstruction analyses reported in the paper.

The workflow has three stages:

1. **Generative design** — a target 3D surface mesh is conformally flattened to the plane using Boundary First Flattening (BFF) to obtain the per-face isotropic scale factor lambda; a square grid is superimposed and each cell is assigned its unit-cell parameters (theta, l) from a precomputed finite-element library; the assembled spatially heterogeneous pattern is exported as a DXF file for maskless lithography.
2. **Finite-element analysis** — unit-cell characterization, deployment, and indentation models are generated parametrically and solved in Abaqus/Standard, driven by Python scripts.

## Repository structure

```
[Replace with your actual layout, e.g.:]
design-algorithm/  Generative design: BFF flattening, grid sampling, pattern assembly, DXF export
fem/               Abaqus Python scripts: deployment, indentation
fabrication/       Sample fabrication DXF for maskless lithography
Source Data/       Data used for plots in all the figures
LICENSE            MIT license
README.md          This file
```

## Requirements

**Python**
- Python 3.10
- NumPy, SciPy, pandas, Matplotlib, OpenCV

**Commercial software** (required only for the design-generation and finite-element stages)
- Rhinoceros3D 8 + Grasshopper — precursor pattern generation and DXF export
- Abaqus/Standard 2026 — finite-element analysis

**External tool**
- Boundary First Flattening (BFF) for conformal flattening (Sawhney & Crane, *ACM Trans. Graph.* 2017)

## Installation

Rhinoceros3D/Grasshopper and Abaqus require separate commercial licenses and must be installed following the vendors' instructions.

## Demo

Open `design-algorithm\generation_bistable.gh` in Grasshopper and test with sample inputs provided in `design-algorithm/input`. 

## Data availability

Source data for all figures and the archived version of this code are deposited on Zenodo:
<https://doi.org/10.5281/zenodo.20393900>.

## Citing

If you use this code, please cite the paper:

```
[Paper citation — to be completed on publication]
```

## License

Released under the MIT License — see [LICENSE](LICENSE). No restrictions apply to access or reuse.

## Contact

Tian Chen — <tian.chen@imperial.ac.uk>
