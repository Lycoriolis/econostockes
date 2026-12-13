# Equation discovery methods (2023–2026) for finding Navier–Stokes-like roles in economic flow data

Scope: methods for discovering governing ODEs/PDEs from data, judged against the target data. That is about 8 nodes (sectors or regions) x about 230 quarterly observations, possibly with monthly series, noisy, on a graph rather than a grid. The goal is to tell inertia (a second-order or momentum-carrying term), pressure-gradient-like forcing, diffusion/viscosity, advection and sources apart.

Source labels: "[verified]" means the item was found in a search result during this research session (Dec 2026). "[from memory, not re-verified]" means it is a well-known reference whose ID was not re-checked this session; the report writer should treat it with a little more caution. Preprints are marked "(preprint)".

---

## 1. Sparse regression (SINDy) family and its successors, including on graphs

### Takeaway
For ~8x230 noisy series, the best-supported starting point is sparse regression over a physically meaningful library. That means the weak form (WSINDy) instead of finite-difference derivatives, plus bagging (E-SINDy) or a Bayesian variant for term-inclusion probabilities, and graph-aware penalties (SINDyG) or the two-phase global/local scheme (Gao & Yan 2022) for the network coupling. Plain SINDy is known to break down on short, noisy economic series, and this has been shown on real economic data.

### Cited Findings

**Weak-form SINDy (WSINDy), Messenger & Bortz**
- WSINDy for ODEs (2020/2021, J. Comput. Phys. / SIAM MMS line). It integrates against test functions instead of differentiating noisy data, recovers "approximately twice the significant digits" of standard SINDy, and needs smaller linear systems — [arXiv 2005.04339](https://arxiv.org/abs/2005.04339v1) [verified]
- WSINDy for PDEs recovers correct models from datasets with "surprisingly large levels of noise", often >10% — [arXiv 2007.02848](https://arxiv.org/pdf/2007.02848) [verified]
- Failure mode (theory, 2022 preprint): the asymptotic consistency analysis shows that above a critical noise level the WSINDy estimator yields spurious terms with probability one. Bounds on that threshold are derived for Gaussian white noise — [arXiv 2211.16000](https://arxiv.org/abs/2211.16000v1) [verified]
- Follow-ups include weak-form modified SINDy (2024) — [arXiv 2410.17838](https://arxiv.org/pdf/2410.17838) [verified, preprint]. A book chapter by Bortz, Messenger & Tran surveys weak-form methods for discovery, parameter estimation and ROMs (year unconfirmed) — [scholar.colorado.edu](https://scholar.colorado.edu/downloads/vx021g533) [verified link, date unknown]
- Code: weak SINDy is built into PySINDy. A pre-release note says a new weak-form implementation cut runtime by at least 10x and deprecated `num_pts_per_domain` — [PySINDy releases](https://www.github.com/dynamicslab/pysindy/releases) [verified]

**Ensemble / bagging SINDy (E-SINDy), Fasel, Kutz, Brunton & Brunton**
- Proc. R. Soc. A 478(2260):20210904 (2022). It bags SINDy over data subsets ("bragging"/bagging) and over library terms ("library bagging"). It reports gains in accuracy and robustness "in extremely noisy and limited data", with scaling similar to SINDy — [arXiv 2111.10992](https://doi.org/10.48550/arXiv.2111.10992) [verified]
- UQ: the ensemble gives inclusion frequencies and coefficient distributions. Library bagging drops terms whose inclusion frequency falls below a tolerance (secondary-source paraphrase; check the paper for the exact criterion) — [PySINDy ensembling tutorial](https://pysindy.readthedocs.io/en/latest/examples/13_ensembling/example.html) [verified]
- Code: `EnsemblingOptimizer` (data and library bagging) in PySINDy 2.0.0-rc1. Earlier 1.x notes say ensembling works with all optimizers and "significantly improv[es] performance on noisy data" — [PySINDy v2.0.0-rc1](https://www.github.com/dynamicslab/pysindy/releases/tag/v2.0.0-rc1) [verified]
- Later variants: E-SINDy combined with peridynamic differential operators (2023) — [arXiv 2303.15631](https://arxiv.org/pdf/2303.15631); parameter-aware E-SINDy for SGS closure (2025) — [arXiv 2508.14085](https://arxiv.org/pdf/2508.14085) [verified, preprints]

**Bayesian SINDy / sparse Bayesian learning (UQ)**
- UQ-SINDy (Hirsh, Barajas-Solano, Kutz, 2022; Proc. R. Soc. A). Sparsifying priors (spike-and-slab, regularized horseshoe) give posteriors on coefficients and term-inclusion probabilities — [arXiv 2107.02107](https://arxiv.org/pdf/2107.02107); [PMC8864363](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8864363/) [verified]
- Bayesian-SINDy (Fung, Fasel, Juniper, 2024 preprint). A Gaussian-approximation Bayesian SINDy, called "rapid" and more robust with limited and noisy data while quantifying parameter uncertainty — [arXiv 2402.15357](https://arxiv.org/abs/2402.15357v2) [verified]
- BINDy (2024 preprint). Reversible-jump MCMC over model structures gives a full posterior over models, argued to be more useful than one sparse model or an ensemble — [arXiv 2408.08062](https://arxiv.org/pdf/2408.08062) [verified]
- Bayesian Generalized Nonlinear Models (Hubin, Jul 2025 preprint). A "basis-free SINDy" with spike-and-slab priors that searches over nonlinear bases, removing the fixed-library limitation, with model uncertainty; demonstrated on 3D SINDy problems — [arXiv 2507.06776](https://arxiv.org/html/2507.06776v2) [verified]

**Robust and economic-data SINDy**
- Li, Li & Lin, Physica A 675 (2025). SINDy on an investment–interest-rate economic system. It reconstructs dynamics under ideal conditions "but its performance degrades when faced with noisy or limited data". SINDy-SR3 and E-SINDy improve accuracy, and Kalman and Savitzky–Golay pre-filtering improve robustness. They also fit the system to real economic data — [RePEc/IDEAS](https://ideas.repec.org/a/eee/phsmap/v675y2025ics0378437125005138.html) [verified]
- ILTS-SINDy (least-trimmed-squares SINDy, 2026 preprint) on the same investment–interest-rate system. Standard SINDy and E-SINDy fit spurious quadratic terms and diverge in finite time on contaminated data; the trimmed-squares version gives an interpretable model directly — [arXiv 2606.28584](https://arxiv.org/pdf/2606.28584) [verified, preprint, status unconfirmed]
- Yazdanpanah & Moaveni, Computational Economics (2025). Transfer entropy combined with SINDyc (SINDy with control) to map interactions among macroeconomic variables — [Southampton eprints](https://eprints.soton.ac.uk/504172) [verified as listed in search; not read in full]
- General SINDy caveat: trajectories that are too short, sampled too infrequently, or that cover a narrow range of initial conditions "may fail to resolve the full dynamics and lead to an incorrect identification" — [arXiv 2607.15077 (SINDy intro for engineering)](https://arxiv.org/pdf/2607.15077) [verified, preprint]

**SINDy-PI (implicit/rational dynamics)**
- SINDy-PI (Kaheman, Kutz, Brunton, Proc. R. Soc. A 2020) handles implicit and rational ODEs/PDEs by parallel implicit sparse regression. It is relevant if economic laws contain ratios such as flow/stock. Known weakness: it is more noise-sensitive than explicit SINDy — [arXiv 2004.02322](https://arxiv.org/abs/2004.02322) [from memory, not re-verified]

**SINDy and symbolic discovery on graphs/networks**
- Gao & Yan, "Autonomous inference of complex network dynamics from incomplete and noisy data", Nature Computational Science 2:160–168 (2022). Two phases: (I) global sparse regression pooled over all nodes to narrow the model space; (II) local fine-tuning of coefficients by "topological sampling". Phase I alone "lacks generative power". It inferred Hindmarsh–Rose, FitzHugh–Nagumo, social-balance and Kuramoto dynamics, and from real data the early H1N1 spreading on the worldwide airline network, with the same form capturing SARS and COVID-19 — [arXiv 2202.04297](https://arxiv.org/abs/2202.04297v2); [Nature CS](https://www.doi.org/10.1038/s43588-022-00217-0) [verified]
- Its model form is the standard network ansatz dx_i/dt = F(x_i) + Σ_j A_ij G(x_i, x_j), which separates a self-dynamics/source term F from a pairwise coupling term G. This is the natural slot for "advection along edges" vs "diffusion (Laplacian) coupling" (inference from the method's ansatz described in the same paper) — [arXiv 2202.04297](https://ar5iv.labs.arxiv.org/html/2202.04297) [verified]
- SINDyG (Basiri & Khanmohammadi, 2024 preprint, revised to v5 in Aug 2025). A connectivity-aware penalty matrix in the sparse regression suppresses spurious interactions between non-adjacent nodes. Directed (asymmetric) adjacency is supported. SINDy's train R² and MSE get worse as the number of nodes grows while SINDyG's hold; tested on Stuart–Landau oscillator and neuronal networks — [arXiv 2409.04463](https://arxiv.org/pdf/2409.04463) [verified]
- Finite Expression Method for network dynamics (2024 preprint). A faster FEX-based symbolic learner for dynamics on complex networks that cites the two-phase approach as its baseline — [arXiv 2401.03092](https://arxiv.org/html/2401.03092v3) [verified]
- ND2 / NDformer (Yu, Ding, Li; Nature Computational Science 2025, DOI 10.1038/s43588-025-00893-8). A GNN+transformer pretrained to emit formula symbols given network structure, so it is library-free symbolic regression for network dynamics. The authors claim it is the first SR method for complex network systems — [PDF](https://fi.ee.tsinghua.edu.cn/~dingjingtao/papers/ND2-NCS-25.pdf) [verified]
- LLC, "Learning Law of Changes" (Hu, Cui, Yang; Nature Communications, 6 Jul 2025, DOI 10.1038/s41467-025-61575-7). Neural dimensionality reduction followed by a pretrained SR model recovers network dynamics equations — [arXiv 2411.06833](https://arxiv.org/pdf/2411.06833); [PMC12228748](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12228748/) [verified]
- Neural Symbolic Regression of Complex Network Dynamics (2024 preprint) — [arXiv 2410.11185](https://arxiv.org/html/2410.11185v1). LLM-guided relational inference with symbolic dynamics, which jointly infers the graph and the equations (2026 preprint) — [arXiv 2604.12806](https://arxiv.org/pdf/2604.12806) [verified, preprints]

**PySINDy status**
- PySINDy 2.0.0 was the first release in "nearly three years". It added new optimizers, feature-library and differentiation improvements, a simplified `SINDy` API and simpler constraints. PyPI lists 2.1.0 as current (date and changelog not seen). Peer-reviewed description: JOSS 2022 ("comprehensive Python package for robust sparse system identification") — [GitHub releases](https://www.github.com/dynamicslab/pysindy/releases); [PyPI](https://pypi.org/project/pysindy/); [JOSS](https://joss.theoj.org/papers/10.21105/joss.03994.pdf) [verified]

### Inferences
- Data budget. 8 nodes x 230 quarters is about 1,840 node-time samples, but only about 230 independent time points for any system-level term, and macro series are strongly autocorrelated. For a node-wise library with K candidate terms, pooling across nodes as in Gao & Yan's Phase I or SINDyG is what makes a library of 10–30 terms feasible. A per-node regression with 30+ terms on 230 points would be badly underdetermined once autocorrelation is accounted for.
- Inertia test in SINDy terms. Fit both a first-order model (dx/dt = f) and a second-order or momentum-augmented model (dx/dt = v, dv/dt = g, or include lagged derivatives). Then compare inclusion probabilities from E-SINDy or Bayesian SINDy and out-of-sample error. A robust second-order term whose inclusion probability stays above about 0.8 under bagging is the evidence that matters. A small in-sample improvement is not.
- Graph-Laplacian terms such as Σ_j A_ij (x_j − x_i) (diffusion/viscosity analogue) and flux-difference terms such as Σ_j A_ij (q_ji − q_ij) or upwind terms (advection analogue) can be put in the library explicitly. That makes "which role does which quantity play" a term-selection question that E-SINDy and Bayesian SINDy can answer with uncertainty.
- Weak form plus quarterly data. Test functions must span several quarters, which smooths out business-cycle-scale features. A monthly series, where available, would let the test-function support stay shorter. The WSINDy noise threshold result implies that with very noisy macro data spurious terms are guaranteed past a point, so "no term found robustly" is a valid outcome to report.

### Gaps
- No benchmark was found that reports SINDy-family recovery rates specifically at ~200 samples with ~10–20% noise on networks. Numbers have to come from the user's own synthetic experiments (the project's own simulator is the natural testbed).
- Exact definitions and thresholds for E-SINDy inclusion probability were not read from the primary paper.
- The PySINDy 2.1.0 changelog and date were not found. It is not confirmed whether Bayesian SINDy (e.g. an SBR optimizer) is now in PySINDy.
- No 2024–2025 Messenger–Bortz review was found. Their newest WSINDy extensions (e.g. weak-form for SDEs or networks) were not verified.

---

## 2. Symbolic regression frontier: PySR, LLM-guided SR, transformer/foundation models, benchmarks

### Takeaway
On noisy real data no symbolic-regression algorithm dominates (SRBench 2.0, 2025). LLM-guided methods (LLM-SR, LaSR) beat classic GP on benchmark recovery but still solve only about 30% of LLM-SRBench problems. Their reliance on domain priors is a double-edged sword for economics, where the "prior" is exactly what is being tested. ODEFormer-style pretrained models are fast and fairly noise-robust but are trained on low-dimensional (1–4D) ODEs, not 8-node graphs.

### Cited Findings
- PySR / SymbolicRegression.jl (Cranmer 2023, preprint). Multi-population evolutionary SR with Pareto-front (complexity vs loss) output and custom operators and constraints. The paper also introduced the EmpiricalBench first-principles dataset — [arXiv 2305.01582](https://arxiv.org/abs/2305.01582) [from memory, not re-verified]
- SRBench 2.0 (Aldeia, de França et al., 2025, "Call for Action", preprint plus GECCO 2025 workshop). 24 datasets in two tracks: black-box (12 PMLB real datasets) and phenomenological/first-principles (from Cranmer 2023, real historical measurements or up to 20% noise). 25 algorithms evaluated, energy consumption added as a metric. Headline: "no single algorithm dominates across all datasets". Raw results are in the `srbench_2025` branch — [arXiv 2505.03977](https://arxiv.org/html/2505.03977v1); [SRBench site](https://cavalab.org/srbench/); [GECCO 2025 slides (NASA NTRS)](https://ntrs.nasa.gov/api/citations/20250004553/downloads/SRBench_GECCO_2025_workshop_v3.pdf) [verified]
- Related critiques: "Current challenges of symbolic regression: optimization, selection, model simplification, and benchmarking" (Dec 2025 preprint) — [arXiv 2512.01682](https://arxiv.org/pdf/2512.01682); fast SR benchmarking (2025 preprint) — [arXiv 2508.14481](https://arxiv.org/pdf/2508.14481) [verified, not read in full]
- LLM-SR (Shojaee et al., ICLR 2025 Oral). Treats equations as Python programs. An LLM proposes equation skeletons from scientific priors, parameters are optimized against data, and evolutionary search iterates. Tested on four problems designed to limit LLM recitation (physics, biology, materials). Code: github.com/deep-symbolic-mathematics/LLM-SR — [ICLR 2025 proceedings](https://proceedings.iclr.cc/paper_files/paper/2025/hash/28df8e730c054c5331855fd4d5403ba9-Abstract-Conference.html); [arXiv 2404.18400](https://arxiv.org/abs/2404.18400v3) [verified]
- LaSR (Grayeli et al., 2024; NeurIPS 2024 per the authors, venue not confirmed in search). Learns a library of textual "concepts" that biases a PySR-style evolutionary search through zero-shot LLM steps. Reported to "substantially outperform" deep and evolutionary SR baselines on Feynman equations, with an LLM-scaling-law discovery case study — [arXiv 2409.09359](https://arxiv.org/html/2409.09359v3) [verified]
- LLM-SRBench (Shojaee et al., ICML 2025 Oral). 239 problems: LSR-Transform (111, transformed known physics, to defeat memorization) and LSR-Synth (128, novel synthetic problems in chemistry, biology, physics and materials). Best system solves 31.5% (Transform) and 28.1% (Synth). GPT-4o symbolic-accuracy judge agrees with humans 94.6% of the time on 130 problems — [arXiv 2504.10415](https://arxiv.org/html/2504.10415v2); [ICML 2025](https://icml.cc/virtual/2025/oral/47220) [verified]
- 2026 LLM-SR successors evaluated on LLM-SRBench (preprints): physics-informed token-regularized policy optimization — [arXiv 2602.10576](https://arxiv.org/pdf/2602.10576); influence-guided SR with granular feedback — [arXiv 2605.29184](https://arxiv.org/pdf/2605.29184) [verified as existing; numbers not extracted]
- ODEFormer (d'Ascoli, Becker, Mathis, Schwaller, Kilbertus; ICLR 2024). The first transformer trained to output multidimensional symbolic ODE systems from a single noisy, irregularly sampled trajectory. Evaluated on Strogatz and the new ODEBench (1–4D systems). Reported to "consistently outperform" existing methods with "substantially improved robustness" to noise and irregular sampling, and faster inference. Test corruption: 5% noise and 50% of points dropped. Code, model and benchmark released — [ICLR 2024 paper](https://proceedings.iclr.cc/paper_files/paper/2024/file/5ed5c3c846f684a54975ad7a2525199f-Paper-Conference.pdf); [arXiv 2310.05573](https://arxiv.org/pdf/2310.05573) [verified]
- Multi-trajectory successor to ODEFormer (MIO, Oct 2025 preprint) — [arXiv 2510.23295](https://arxiv.org/html/2510.23295v1) [verified]
- Neural SR with a diverse prior and post-training alignment (Oct 2026 preprint) — [arXiv 2610.17994](https://arxiv.org/pdf/2610.17994) [verified as existing; not read]

### Inferences
- For an 8-node graph, generic SR (PySR) is best used as a second stage: find the scalar functional forms F and G inside a network ansatz, as in Gao & Yan, LLC and ND2. Running it on the full 8-dimensional state at once would be weak.
- LLM-SR and LaSR will tend to propose textbook economic forms (Cobb–Douglas, Phillips curve, logistic growth, etc.). For a project testing whether fluid analogues exist, that prior is a confound: a "discovered" Navier–Stokes-like form may come from the prompt. If used at all, run prompt ablations with neutral variable names and with and without fluid vocabulary, and report them.
- ODEFormer is cheap to try as a sanity check per node or per aggregate (≤4D). Its pretraining distribution, however, is low-dimensional physics-like ODEs at 5% noise, which is quieter than macro data.

### Gaps
- No per-method SRBench 2.0 numbers for PySR, LLM-SR or ODEFormer on the noisy first-principles track were extracted. They are in the `srbench_2025` results branch.
- No benchmark of LLM-guided SR on real economic or social time series was found.
- No head-to-head of ND2/LLC vs Gao & Yan two-phase vs SINDyG at small sample sizes was found.

---

## 3. Latent-coordinate discovery: SINDy autoencoders, Koopman/DMD, neural operators, PINNs

### Takeaway
Latent-coordinate methods (SINDy autoencoders and Bayesian successors, Koopman autoencoders) are designed for high-dimensional observations such as video or fields. With 8 observed series they are mostly overkill and over-parameterised. The exception is the Bayesian SINDy autoencoder, which explicitly targets low-data, high-noise regimes. PINNs for coefficient identification have well-documented bias and failure on noisy inverse problems, and a classical solver plus optimizer often beats them.

### Cited Findings
- SINDy autoencoder (Champion, Lusch, Kutz, Brunton; PNAS 2019). Jointly learns a coordinate transformation and a sparse SINDy model in the latent space — [arXiv 1904.02107](https://arxiv.org/pdf/1904.02107); [PMC6842598](https://pmc.ncbi.nlm.nih.gov/articles/PMC6842598) [verified]
- Bayesian SINDy autoencoders (Gao & Kutz; Proc. R. Soc. A 2024). Spike-and-slab Gaussian-lasso hierarchical prior with SGLD posterior sampling. They target low-data, high-noise discovery and report better physics discovery "with less data and fewer training epochs" plus valid UQ. Applied to global temperature data, Kolmogorov flow, cylinder-flow video, and pendulum video (estimating g) — [arXiv 2211.10575](https://arxiv.org/pdf/2211.10575); [APS DFD 2024 abstract](https://archive.aps.org/dfd/2024/a12/8) [verified; performance claims are the authors' own]
- Deep delay autoencoders for discovery from partial measurements (Bakarji, Champion, Kutz, Brunton; Proc. R. Soc. A 2023). Time-delay embedding plus autoencoder plus SINDy for the case where only some state variables are observed. This is relevant if hidden "pressure" or "velocity" variables are unobserved — [arXiv 2201.05136](https://arxiv.org/abs/2201.05136) [from memory, not re-verified]
- PINN failure modes. Krishnapriyan et al., NeurIPS 2021: PINN training fails for moderately large convection/reaction coefficients because the loss landscape becomes hard to optimize — [arXiv 2109.01050](https://arxiv.org/abs/2109.01050) [from memory, not re-verified]
- PINNs on noisy inverse problems (2025 preprint). Parameter estimates were "consistently biased", locking into poor PDE solutions. Adaptive loss weights made the physics loss blow up with noisy data. Early stopping is non-trivial. A simple FEM + SLSQP baseline "largely outperforms PINNs" — [arXiv 2509.20191](https://arxiv.org/html/2509.20191v1) [verified]
- Noise-adaptive PINN (naPINN, 2026 preprint). Fitting noisy data at the cost of a biased coefficient "would reproduce the observed field but misidentify the underlying dynamics", and gross outliers introduce persistent bias under squared loss — [arXiv 2602.02547](https://arxiv.org/pdf/2602.02547) [verified]
- PINN joint source and parameter estimation in advection–diffusion (Dec 2025 preprint) — [arXiv 2512.07755](https://arxiv.org/pdf/2512.07755) [verified as existing]. This is the PINN setting closest to the "advection + diffusion + source" decomposition.

### Inferences
- With 8 observed nodes there is no high-dimensional field to compress. Latent discovery matters only if the fluid quantities (e.g. a "velocity" of capital or a "pressure") are not directly observed. Then delay-embedding autoencoders or a Kalman-filter state-space approach would be the relevant tools, and identifiability becomes the central problem (see Section 6).
- PINNs are a poor fit. Graph data are not a continuous domain, the sample is small and noisy, and the documented failure mode (biased coefficients that still fit the data) is exactly what would produce a false "we found viscosity" claim. Classical least squares, or Bayesian inference on a fixed graph ODE, is the safer coefficient-identification route.
- Koopman/DMD (incl. DMD with control) is useful as a linear-baseline benchmark. If a linear Koopman/VAR model forecasts as well as a discovered nonlinear "fluid" model, the fluid structure is not supported by the data.

### Gaps
- No 2023–2026 Koopman/DMD paper aimed at small, noisy network time series was retrieved this session (search budget). Optimized DMD/BOP-DMD and pyDMD are the likely candidates but were not verified.
- No verified 2024–2026 neural-operator inverse-problem paper tailored to graphs with <300 time points was found. Neural operators generally require many trajectories, which this project does not have.

---

## 4. Structure-preserving learning: separating conservative (inertial/Hamiltonian) from dissipative (gradient/Onsager) dynamics

### Takeaway
GENERIC/metriplectic networks, port-(metri)Hamiltonian networks and OnsagerNet and its 2025 identifiable successor (I-OnsagerNet) decompose dynamics into a conservative/antisymmetric part and a dissipative/symmetric-positive part. That is exactly the "inertia vs viscosity" question. They are, however, neural and data-hungry. With 8x230 data the practical analogue is a structured sparse regression that constrains the coefficient matrix into antisymmetric plus negative-semidefinite parts. Identifiability, which I-OnsagerNet specifically addresses, is the key caveat.

### Cited Findings
- OnsagerNet (Yu, Tian, E, Li; Phys. Rev. Fluids 6:114402, 2021). Neural ODEs structured by a generalized Onsager principle: dx/dt = −(M + W)∇V + f, with a symmetric positive-semidefinite dissipative M, an antisymmetric conservative W, a free energy V and external forces f. Learned models are stable and interpretable — [arXiv 2009.02327](https://arxiv.org/pdf/2009.02327) [verified]
- Stochastic OnsagerNet ("Constructing custom thermodynamics using deep learning", 2023; Nature Computational Science 2024 per the authors). Learns closed thermodynamic descriptions of stochastic dissipative systems from microscopic trajectories, demonstrated on polymer stretching — [arXiv 2308.04119](https://arxiv.org/pdf/2308.04119) [verified; venue from memory]
- I-OnsagerNet (Zhu, Soh, Pavliotis, Li; Oct 2025 preprint, v2 Nov 2025). "Identifiable learning of dissipative dynamics". It represents any SDE with a unique invariant distribution, and its decomposition components (dissipative vs conservative) are uniquely determined — [arXiv 2510.24160](https://arxiv.org/html/2510.24160v1) [verified]
- Metriplectic bracket learning (Lee, Trask, Stinis, 2021). Parameterizes dissipative brackets with unknown model form and generalizes better than black-box or penalty approaches — [arXiv 2106.12619](https://ar5iv.labs.arxiv.org/html/2106.12619) [verified]
- GFINNs (Zhang, Shin, Karniadakis): GENERIC-formalism-informed NNs that preserve the GENERIC structure exactly — cited in [arXiv 2510.15069 (ML for nonlinear waves review, 2025)](https://arxiv.org/pdf/2510.15069) [verified via review]
- Port-metriplectic neural networks (Hernández, Badías, Chinesta, Cueto; Comput. Mech. 2023). They modify port-Hamiltonian structure to satisfy thermodynamics by construction, for open interacting subsystems (piecewise learning per subsystem). This matches the "8 open sub-economies exchanging flows" picture — [arXiv 2211.01873](https://arxiv.org/pdf/2211.01873); [Comput. Mech.](https://link.springer.com/doi/10.1007/s00466-023-02296-w) [verified]
- 2024 Comput. Mech. follow-up in the thermodynamics-informed GNN line — [s00466-024-02508-x](https://link.springer.com/article/10.1007/s00466-024-02508-x) [verified as existing; content not read]
- N-GINNs (nonlinear GENERIC with non-quadratic dissipation potentials, 2026 preprint) — [arXiv 2605.09058](https://arxiv.org/html/2605.09058v1) [verified, venue unconfirmed]
- Port-Hamiltonian neural networks for time-dependent and forced systems (Desai et al., Phys. Rev. E 2021) — [arXiv 2107.08024](https://arxiv.org/abs/2107.08024) [from memory, not re-verified]
- Structure-preserving SINDy (2021 preprint): a sparse-regression analogue that builds structure constraints into SINDy — [arXiv 2109.05364](https://arxiv.org/pdf/2109.05364) [verified as existing]

### Inferences
- Inertia test. Inertia implies a conserved or slowly-decaying "momentum" variable and oscillatory or overshooting responses, i.e. a non-zero antisymmetric/conservative part W (or second-order dynamics). Pure gradient/Onsager dynamics (W = 0, dissipative M only) relaxes monotonically toward a potential minimum. Comparing a W=0 model against a W≠0 model, by out-of-sample error and Bayesian evidence, is a direct, principled test of "does the economy have inertia".
- With 8 nodes, a linear-in-coefficients version is feasible: dx/dt = (W − M)∇V(x) + s(t), with W antisymmetric and M = L_graph (Laplacian, PSD) or a learned PSD matrix. This can be fit with constrained least squares or Bayesian regression. It sidesteps the data hunger of the neural versions while keeping the conservative/dissipative split.
- Identifiability caveat. Without I-OnsagerNet-type constraints, the split into conservative and dissipative parts is not unique (the same vector field admits many decompositions). Any claim about "economic viscosity" must state which normalisation was imposed.

### Gaps
- No 2023–2026 application of OnsagerNet, GENERIC or port-Hamiltonian learning to economic or financial data was found.
- Minimum data requirements for I-OnsagerNet and GFINN were not extracted. They are likely far above 230 points per node, but this was not verified.
- No verified 2024–2025 paper combining port-Hamiltonian and GENERIC structure on graphs with very small data was found.

---

## 5. Data-driven dimensional analysis and dimensionless groups

### Takeaway
Dimensionless learning (Xie et al. 2022), BuckiNet (Bakarji et al. 2022) and the information-theoretic IT-π (Yuan & Lozano-Durán, Nature Communications 2025) can find the controlling dimensionless groups (Reynolds-number analogues) from scarce data. IT-π also gives a model-free lower bound on achievable prediction error. For economics, units must be assigned first (currency, time, persons, goods), which is itself a modelling decision.

### Cited Findings
- Xie, Samaei, Guo, Liu, Gan, "Data-driven discovery of dimensionless numbers and governing laws from scarce measurements", Nature Communications 13:7562 (2022). Embeds dimensional invariance in a two-level ML scheme to find dominant dimensionless numbers and scaling laws from limited data — [Nature Comms](https://www.nature.com/articles/s41467-022-35084-w); [PMC9729234](https://pmc.ncbi.nlm.nih.gov/articles/PMC9729234); [arXiv 2111.03583](https://arxiv.org/abs/2111.03583v1) [verified]
- IT-π (Yuan & Lozano-Durán, "Dimensionless learning based on information", Nature Communications 16:9171, 2025; arXiv v3 29 Sep 2025). Model-free and based on the irreducible-error theorem. It picks the dimensionless variables that share the most information with the output and gives a bound on the minimum predictive error achievable by any model, which defines "model efficiency". It also notes Buckingham-π does not determine groups uniquely, and groups chosen for one model can bias others. Applications: supersonic turbulence, drag on smooth and rough surfaces, MHD generators, laser–metal interaction — [arXiv 2504.03927](https://arxiv.org/abs/2504.03927v3); [MIT AeroAstro](https://aeroastro.mit.edu/news-impact/dimensionless-learning-based-on-information); [Caltech news](https://aerospace.caltech.edu/news/a-unit-free-shortcut-to-better-science) [verified]
- BuckiNet / "Dimensionally consistent learning with Buckingham Pi" (Bakarji, Callaham, Brunton, Kutz; Nature Computational Science 2022). Three approaches (constrained optimization, SINDy-based, and BuckiNet NN) to find dimensionless groups when governing equations are unknown — [arXiv 2202.04643](https://arxiv.org/abs/2202.04643) [from memory, not re-verified]

### Inferences
- An economic "Reynolds number" would be a ratio of inertial transport (flow rate x stock / time scale) to diffusive smoothing (Laplacian coupling). If the data are in currency, quarters and possibly persons, Buckingham-π gives only a few groups. IT-π could then rank candidate ratios (e.g. velocity of money x network distance / adjustment time) by predictive information. Its error bound is a useful "ceiling" check: if even the best group carries little information about future flows, no fluid law will forecast well.
- Information-theoretic estimators need enough samples for mutual-information estimation. With ~230 quarterly points, only 1–2 input groups can be ranked reliably. This is an inference from general MI estimation behaviour; it was not verified for IT-π specifically.

### Gaps
- No application of data-driven dimensional analysis to economic data was found.
- IT-π sample-size requirements were not extracted from the paper.

---

## 6. Model selection, validation and identifiability for discovered equations

### Takeaway
The validated toolkit for small, noisy data is: stability selection (PDE-STRIDE) or bagging inclusion probabilities, information criteria (AIC/BIC) over the Pareto front, Bayesian posterior inclusion probabilities, and true out-of-sample, simulation-based (not one-step) validation. Recent work stresses that SR model selection and simplification remain open problems, and that discovered models can fit yet diverge in simulation.

### Cited Findings
- Stability selection, PDE-STRIDE (Maddu, Cheeseman, Sbalzarini, Müller; Proc. R. Soc. A 478:20210916, 2022). Stability selection gives an interpretable inclusion criterion for each term, removes manual tuning of the sparsity parameter, and improves noise robustness. It works with LASSO, IHT, HTP or STRidge; best empirically with de-biased IHT (IHT-d). Benchmarks: 1D Burgers, 2D vorticity transport, 3D reaction–diffusion. Real-data case: a reaction–diffusion–flow PDE for PAR proteins learned from C. elegans fluorescence microscopy — [arXiv 1907.07810](https://arxiv.org/pdf/1907.07810); [PMC9199075](https://pmc.ncbi.nlm.nih.gov/articles/PMC9199075) [verified]
- Physics-constrained open-form PDE learning (2023 preprint) argues that further stability evaluation of discovered candidates is needed — [arXiv 2309.07672](https://arxiv.org/pdf/2309.07672) [verified]
- Information criteria for SINDy (Mangan, Kutz, Brunton, Proctor; Proc. R. Soc. A 2017). AIC/BIC computed over the sparsity path, evaluated on simulated out-of-sample trajectories, rank candidate models — [arXiv 1701.01773](https://arxiv.org/abs/1701.01773) [from memory, not re-verified]
- Bayesian model posteriors (UQ-SINDy, BINDy, Hubin 2025) give posterior inclusion probabilities and model probabilities, an alternative to ad-hoc thresholds — [arXiv 2107.02107](https://arxiv.org/pdf/2107.02107); [arXiv 2408.08062](https://arxiv.org/pdf/2408.08062); [arXiv 2507.06776](https://arxiv.org/html/2507.06776v2) [verified]
- Simulation divergence as a failure mode. On contaminated economic data, SINDy and E-SINDy models included spurious quadratic terms and diverged in finite time when integrated forward — [arXiv 2606.28584](https://arxiv.org/pdf/2606.28584) [verified, preprint]
- SR selection and simplification are named open challenges in the 2025 review "Current challenges of symbolic regression: optimization, selection, model simplification, and benchmarking" — [arXiv 2512.01682](https://arxiv.org/pdf/2512.01682) [verified]
- Ill-posedness. Coefficient identification is typically ill-posed: the parameter-to-observable map may be non-invertible or severely ill-conditioned, and the data are sparse and noisy — [arXiv 2509.20191 and related review via search](https://arxiv.org/html/2509.20191v1) [verified as summarised in search; general statement]
- Identifiability of conservative/dissipative splits is addressed explicitly by I-OnsagerNet's uniqueness result — [arXiv 2510.24160](https://arxiv.org/html/2510.24160v1) [verified]
- Network inference: Gao & Yan show that a regression-selected model (Phase I) can fit locally but lack "generative power" (it fails when simulated). This motivates validating discovered network laws by forward simulation — [arXiv 2202.04297](https://ar5iv.labs.arxiv.org/html/2202.04297) [verified]

### Inferences
Suggested validation protocol for the ~8x230 setting (synthesised from the above, not from a single source):
1. Synthetic recovery first. Generate data from the project's own agent-based simulator, and from known graph-fluid models with planted inertia, diffusion and advection, at the real data's length (230 quarters), sampling rate and noise. Measure the term-recovery rate (true/false positives) of each pipeline before touching real data. This calibrates which conclusions the real data can support at all.
2. Fit using WSINDy or E-SINDy with a graph-structured library, run Gao & Yan-style pooled regression, then do local refinement.
3. Select terms by stability selection or bagging inclusion probability above a pre-registered threshold, and cross-check with Bayesian posterior inclusion.
4. Rank the surviving models with AIC/BIC on multi-step simulated trajectories, not one-step derivative fits.
5. Validate on a time-blocked holdout (e.g. the last 40 quarters). Compare against baselines: AR/VAR, linear DMD/Koopman, and a first-order-only (no inertia) model. Report the "no fluid structure" null explicitly.
6. Check robustness across monthly vs quarterly aggregation and across pre-filtering choices (Savitzky–Golay, Kalman, as in Li et al. 2025).
7. For the inertia question specifically: compare models with W = 0 and W ≠ 0 (Onsager split), or first-order vs second-order, using Bayes factors or held-out likelihood. State the identifiability normalisation used.

Additional inferences:
- With ~230 strongly autocorrelated points, the effective sample size is much smaller than 230. Information criteria will over-select unless corrected (e.g. block bootstrap for stability selection).
- Structural breaks (2008, 2020) are a source of non-stationarity that sparse-regression methods treat as dynamics. Fitting with a regime indicator as a control input (SINDyc) or excluding break windows should be part of the robustness checks.

### Gaps
- No paper was found that quantifies false-discovery rates of SINDy-family methods on autocorrelated, economically sized samples (~200 points).
- No standard "identifiability test" for sparse discovered network ODEs at this scale was found, beyond profile likelihood and bootstrap approaches from general system identification (not searched this session).
- Krishnapriyan 2021 and Mangan 2017 specifics were cited from memory and were not re-verified this session.
