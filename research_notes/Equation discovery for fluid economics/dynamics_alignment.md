# Learning correspondences ("transpositions") between dynamical systems: methods catalogue for mapping fluid terms onto economic flows

Scope: methods from 2019 to 2026 (mostly 2023 to 2026) that learn maps between two dynamical systems, or between data and a target equation class, while keeping the dynamics. Each one is judged on whether it could work for this project: an **8-node sector network** (Fed Z.1), quarterly, about 225 steps since 1970 and about 300 since 1952 (see `docs/fluid-definitions.md`). In that data a Darcy-type, overdamped law fits better than Navier–Stokes momentum. "Preprint" means the work has no peer-reviewed venue that I could confirm. Items marked *[background, not re-verified this session]* come from prior knowledge, not from a source fetched here.

---

## Q1. Koopman / DMD approaches to compare or align dynamical systems (DSA, Koopman spectra, conjugacy)

### Takeaway
Koopman-based comparison is the most mature off-the-shelf way to score "how fluid-like" an observed system is against a simulator. DSA has pip-installable code and works on short, low-dimensional series because it fits a linear operator on delay embeddings. The 2026 critique (CSA) shows that DSA's orthogonal alignment is neither necessary nor sufficient for topological conjugacy. A DSA score is therefore a similarity measure, not a proof of equivalence. Eigenvalue matching (Redman et al.) is the cheapest conjugacy test and the most robust to small samples.

### Cited Findings
- **Dynamical Similarity Analysis (DSA).** Ostrow, Eisen, Kozachkov, Fiete, "Beyond Geometry: Comparing the Temporal Structure of Computation in Neural Circuits with Dynamical Similarity Analysis", NeurIPS 2023, arXiv:2306.10168. It has two steps: (1) fit a high-dimensional linear system (Koopman approximation) to the nonlinear dynamics; (2) compare two systems with a Procrustes variant that accounts for how vector fields change under orthogonal transformation. It separates conjugate from non-conjugate RNNs where geometric measures (CKA, Procrustes on states) fail. — [arXiv](https://arxiv.org/abs/2306.10168); [NeurIPS 2023 PDF](https://proceedings.nips.cc/paper_files/paper/2023/file/6ac807c9b296964409b277369e55621a-Paper-Conference.pdf)
  - It uses delay embeddings plus Koopman theory and is optimised by gradient descent over the Cayley transform of arbitrary matrices. — [NeurIPS slides](https://neurips.cc/media/neurips-2023/Slides/72697.pdf)
  - Theory: for normal dynamics matrices, DSA equals the 2-Wasserstein distance between the eigenvalues of A_x and A_y. — [NeurIPS supplement](https://proceedings.nips.cc/paper_files/paper/2023/file/6ac807c9b296964409b277369e55621a-Supplemental-Conference.pdf)
  - Code: github.com/mitchellostrow/DSA, `pip install dsa-metric`. — [GitHub](https://github.com/mitchellostrow/dsa)
- **Fast DSA** (Behrad, Ostrow, Fakharian, Fiete, Beste, Safavi; arXiv:2511.22828, Nov 2025, v2 Apr 2026; preprint). A faster variant that keeps DSA's accuracy, built for large-scale comparisons and framed as Koopman operator alignment. — [arXiv](https://arxiv.org/abs/2511.22828v1)
- **InputDSA** (arXiv:2510.25943, Oct 2025; preprint; Ostrow among the authors). Separates the effect of external inputs from recurrent dynamics before comparing. This matters for an economy driven by exogenous shocks such as policy rates and oil. — [arXiv HTML](https://arxiv.org/html/2510.25943v2)
- DSA has been used alongside CKA and Procrustes to track compositional dynamics as they develop in RNNs (arXiv:2410.24070). — [arXiv PDF](https://arxiv.org/pdf/2410.24070)
- **Critique: Conjugacy-based Similarity Analysis (CSA).** Godara, Tay, Mattar, "Beyond DSA: Conjugacy-based Comparison of Dynamical Systems", arXiv:2607.04493, Jul 2026 (preprint; no code linked). It shows conjugate systems that need a *non-orthogonal* basis-transfer matrix, which DSA cannot represent, and non-conjugate systems with orthogonally equivalent Koopman operators, which DSA cannot tell apart. CSA restricts alignments to those induced by candidate state-space bijections. It proves the fitted alignment is the finite-data projection of the composition operator of that bijection. — [arXiv](https://arxiv.org/abs/2607.04493)
- **Koopman eigenvalues as a test for topological conjugacy.** Redman, Bello-Rivas, Fonoberova, Mohr, Kevrekidis, Mezić, "Identifying Equivalent Training Dynamics", NeurIPS 2024 spotlight, arXiv:2302.09160. Conjugacies are historically hard to compute; Koopman theory lets them be identified from data by comparing Koopman eigenvalues. Validated on the known equivalence between online mirror descent and online gradient descent. — [arXiv](https://arxiv.org/abs/2302.09160v2); [NeurIPS PDF](https://papers.nips.cc/paper_files/paper/2024/file/2a07348a6a7b2c208ab5cb1ee0e78ab5-Paper-Conference.pdf)
- **DFORM** (Chen, Vedovati, Braver, Ching et al., arXiv:2512.18566; Neural Computation 2026, 38(6):1006–1061). Learns a *nonlinear* diffeomorphic coordinate transform between the state spaces of two models so that trajectories align "maximally one-to-one". It tests topological equivalence, gives a graded similarity even between topologically distinct systems, and locates invariant manifolds and limit cycles. No formal guarantees are stated in the abstract. Code: github.com/rq-Chen/DFORM_stable. — [arXiv](https://arxiv.org/abs/2512.18566)

### Inferences
- **Fit to 8 nodes × ~225 quarters: good for DSA and Koopman eigenvalue comparison.** A DMD/Koopman fit on an 8-dimensional delay embedding (e.g. 8 nodes × 4 lags = 32 dimensions) with ~220 samples is well posed at low rank (≈5–15). DFORM, which trains a neural diffeomorphism, is riskier at this sample size.
- **The project's finding of no inertia matters here.** An overdamped (Darcy) system has real, negative Koopman eigenvalues, so the data already says the spectrum is purely relaxational. A Navier–Stokes or shallow-water simulator with inertia or waves has complex eigenvalue pairs. Eigenvalue-distribution matching (2-Wasserstein over spectra, which DSA reduces to for normal matrices) would therefore *directly* reject the momentum model and favour diffusion/Darcy. That is a cheap, interpretable "show none do" test for the inertial term.
- How quality is measured in this family: a DSA distance (Procrustes over vector fields), Wasserstein distance between eigenvalue sets, or DFORM alignment error. **None gives a p-value on its own.** A null must be built from surrogates (IAAFT, block bootstrap) and from alternative simulators.
- Identifiability: DSA is invariant only up to orthogonal changes of basis, and per CSA that is the wrong group for conjugacy. Eigenvalues are true conjugacy invariants, but they discard *which economic variable* plays which role. On their own they cannot answer "which feature is pressure".

### Gaps
- No public code was found for CSA (arXiv:2607.04493).
- No paper found that applies DSA or Koopman-spectrum conjugacy tests to macro-financial or flow-of-funds data.
- The finite-sample behaviour of DSA with fewer than ~300 time steps is not quantified in the sources read. An in-project simulation study would be needed.
- Mezić's theory linking Koopman spectra to state-space geometry and conjugacy (J. Nonlinear Sci., 2020) is *[background, not re-verified this session]*.

---

## Q2. Learning conjugacies / coordinate transforms into a target normal form or known model class (conjugacy nets, normal-form autoencoders, SINDy autoencoders)

### Takeaway
This family turns "the economy behaves like fluid model X" into a constrained autoencoder: encode the economic data into latent coordinates, force the latent dynamics to follow a fixed target equation (or a sparse library restricted to fluid terms), and decode back. The constraint is what makes the map meaningful. Every published example uses thousands of samples from clean simulations, so on ~225 noisy quarters the autoencoder must be tiny (linear or near-linear encoder) or strongly regularised.

### Cited Findings
- **Deep learning of conjugate mappings.** Bramburger, Brunton, Kutz, Physica D (2021/2022, DOI 10.1016/j.physd.2021.133008), arXiv:2104.01874. A neural network learns an invertible coordinate change that conjugates a system's Poincaré map to a simpler chaotic map. Enforcing topological conjugacy is described as "the critical neural network regularization". Tested on Rössler, Lorenz and Kuramoto–Sivashinsky. — [arXiv](https://arxiv.org/abs/2104.01874v2)
- Follow-up: "An Improved Autoencoder Conjugacy Network to Learn Chaotic Maps", arXiv:2507.09835 (preprint; details not read). — [arXiv PDF](https://arxiv.org/pdf/2507.09835)
- **Normal-form autoencoders.** Kalia, Brunton, Meijer, Brune, Kutz, arXiv:2106.05102 (2021). The autoencoder forces the latent variable to obey a given bifurcation normal form (Hopf, pitchfork, transcritical, saddle-node), which makes it learn the coordinate transform. Center-manifold theory guarantees such normal forms exist. I could not confirm a journal version. — [arXiv](https://arxiv.org/abs/2106.05102v1)
- **SINDy autoencoder.** Champion, Lusch, Kutz, Brunton, PNAS 2019, arXiv:1904.02107. Jointly learns coordinates and a sparse model from a library, with reconstruction loss + SINDy loss + L1 on coefficients. — [arXiv](https://arxiv.org/pdf/1904.02107)
- **Deep delay autoencoders for partial measurements**, arXiv:2201.05136 (2022). Learns parsimonious closed-form models when only some variables are observed. The search summary credited this to Kaptanoglu et al.; to my knowledge it is Bakarji, Champion, Kutz, Brunton (Proc. R. Soc. A 2023). Check before citing. — [arXiv](https://arxiv.org/abs/2201.05136v1)
- **Bayesian SINDy autoencoder** (Gao & Kutz, arXiv:2211.10575). Uses a Bayesian sparsity prior and gives uncertainty estimates on the discovered coordinates and equations; shown on real video data. — [arXiv](https://arxiv.org/pdf/2211.10575)
- Robust SINDy autoencoder with a noise-separating front network, arXiv:2604.04829 (2026 preprint; Lorenz only). — [arXiv PDF](https://arxiv.org/pdf/2604.04829)
- PySINDy supports custom libraries, which makes a library restricted to fluid terms possible, and lists PDE extensions. Code: PySINDy (arXiv:2004.08424). — [arXiv](https://arxiv.org/pdf/2004.08424)
- No source found proves identifiability of SINDy-autoencoder latent coordinates. The search confirmed only empirical results. — [search summary over arXiv:1904.02107, 2211.10575](https://arxiv.org/abs/2211.10575v1)

### Inferences
- **Most direct use for "which economic feature behaves like each fluid term": a constrained library on a graph.** Fix the library to the terms of a network fluid model: graph-Laplacian diffusion of a potential (Darcy/pressure), conductance-weighted flux, an advective term, a nonlinear momentum term, and source/sink terms. Then let a *sparse, near-linear* encoder choose which Z.1 variables (or combinations) serve as density, potential and conductance. The L1 pattern of the encoder answers "which feature is which term". A term whose coefficient goes to zero under cross-validation is the "show none do" outcome for that term.
- With ~225 × 8 observations, a deep encoder will overfit. A linear or monotone one-layer encoder per node, shared across nodes (weight tying is a graph prior), keeps parameters in the tens. Bayesian SINDy (Gao & Kutz) is the most suitable variant because it gives posterior inclusion probabilities per term.
- How quality is measured in these papers: reconstruction error, error of the latent derivative against library predictions, forecast error, and recovery of known coefficients on synthetic data. None reports formal identifiability, so the map is unique at best up to the symmetries of the target equation (e.g. scaling of potential versus conductance in Darcy's law, which is non-identifiable without a normalisation).
- Normal-form autoencoders target *local bifurcation* behaviour. They suit questions like "is there a Hopf onset near crises" more than mapping full PDE terms; the project found no oscillation (real AR(2) roots), which argues against Hopf-type normal forms.

### Gaps
- Sample-size requirements are not stated in any of these papers. All demonstrations use long simulated trajectories.
- No example found of a SINDy autoencoder on graph-structured economic or flow-of-funds data.

---

## Q3. Optimal transport / contrastive alignment between time series of different systems; causal representation learning with identifiability

### Takeaway
Gromov-Wasserstein methods can align series that live in *incomparable* spaces (fluid simulator states and economic variables) using only each system's internal distance structure. That is the right tool for a correspondence between variables when no shared coordinates exist. The identifiability literature (iVAE-type, temporal CRL such as IDOL, and Yao et al. 2024 linking CRL to mechanistic ODEs) gives conditions under which learned latent coordinates are unique up to permutation and elementwise transforms. Those conditions usually need auxiliary variables or regime changes and many samples.

### Cited Findings
- **Gromov DTW: aligning time series on incomparable spaces.** Cohen, Luise, Terenin, Amos, Deisenroth, arXiv:2006.12648 (AISTATS 2021 per the PMLR PDF). Extends DTW to series in different spaces by comparing each series' internal distance structure instead of requiring shared coordinates. — [arXiv](https://arxiv.org/pdf/2006.12648); [PMLR copy](https://discovery-pp.ucl.ac.uk/10126869/12/Deisenroth_cohen21a.pdf)
- **Gromov-Wasserstein transfer operators** (Beier, arXiv:2301.12880). Estimates dynamical systems from entropy-regularised GW transport plans when only initial and final states are known. — [arXiv](https://arxiv.org/abs/2301.12880)
- **GW_τ for biological trajectories of different dimensions** (Kravtsova, Dawes et al., Bull. Math. Biol. 2023). A scalable GW-based distance reduced to a 1-D Wasserstein problem, with software. — [Springer](https://link.springer.com/article/10.1007/s11538-023-01175-y)
- **Phase spaces of phase spaces (PSoPS)** (Topel, arXiv:2609.07019, Sep 2026; preprint). Combines delay embedding, dimension reduction and OT barycenters to relate macroeconomic series. Reports an effective macro dimension of about 7.3 and Phillips/Okun/Solow relations as roughly 2-D sub-attractors. Directed coupling between concept barycenters makes the price of money and productivity net sources and credit and output sinks. IAAFT surrogates remove 36–43% of the dimension, read as evidence of nonlinearity. Corpus: 281,536 series. Code: github.com/maxtopel/phase-space-of-phase-spaces; data: doi:10.5281/zenodo.22602656. — [arXiv](https://arxiv.org/abs/2609.07019)
- Dynamic generalized GW transport (arXiv:2609.20008, 2026 preprint; aimed at spatial transcriptomics). — [arXiv PDF](https://arxiv.org/pdf/2609.20008)
- **Causal representation learning (CRL) meets dynamical systems.** Yao, Muller, Locatello, "Marrying Causal Representation Learning with Dynamical Systems for Science", NeurIPS 2024, arXiv:2405.13888. Treats estimating ODE parameters as a latent-variable identification problem, so identifiable CRL methods apply. Uses differentiable solvers; learns trajectory-specific parameters. Tested on a wind simulator and real climate data. Code: github.com/CausalLearningAI/crl-dynamical-systems. — [arXiv](https://arxiv.org/abs/2405.13888v3); [NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2024/hash/83eb339ed42297658fa24b5cec939285-Abstract.html)
- **IDOL** (Li et al., "On the Identification of Temporally Causal Representation with Instantaneous Dependence", ICLR 2025, arXiv:2405.15325). Component-wise identifiability of latent temporal processes assuming only *sparse* time-delayed and instantaneous influences. It recovers the Markov equivalence class of the latent graph and beats TDRL, PCL and TCL on MCC. The authors report failure on dense latent graphs, at the boundary of the theory. — [arXiv](https://arxiv.org/abs/2405.15325v3)
- iVAE (Khemakhem, Kingma, Monti, Hyvärinen, AISTATS 2020, arXiv:1907.04809) gives identifiability up to permutation and elementwise transforms when an observed auxiliary variable modulates the latent prior *[background, not re-verified this session]*. — [arXiv](https://arxiv.org/abs/1907.04809)

### Inferences
- **Fit to 8 nodes × ~225 steps.** GW alignment is cheap and needs no training: it compares two distance matrices (e.g. 225×225). It can run on the real economy versus a simulated fluid on the same 8-node graph. The output is a soft correspondence between time points or variables plus a scalar GW discrepancy, and the discrepancy can be tested against surrogates. Of everything in this catalogue, this is the most sample-efficient tool for "is there *any* structure-preserving correspondence".
- GW is invariant to isometries of each space. A GW match shows the two systems share metric geometry, not that their dynamics are conjugate. Pair it with a dynamics test (Q1).
- PSoPS is the closest published precedent for OT-based geometry of the macroeconomy, but it is a single-author preprint from 2026 with an enormous corpus. Its directed source/sink reading supports the project's "sources and sinks dominate" finding in spirit, but neither the method nor its claims have been independently checked.
- **What identifiability theory offers the project.** Most CRL results need (a) an auxiliary variable or regime index that shifts the latent distribution (iVAE), (b) sparse latent graphs (IDOL), or (c) multiple trajectories sharing some parameters (Yao et al.). The economy offers (a) through *regimes* (pre/post 1970, stress episodes, Fed policy eras) and (b) through *network sparsity* (sectors interact through a known bilateral matrix). This could in principle make "fluid coordinates" unique up to elementwise rescaling. Sample needs are not stated in the read sources; MCC experiments typically use thousands of samples, so expect weak identification at N≈225.
- Contrastive alignment (e.g. InfoNCE between windows of simulator and real data) was not found applied across physical and economic domains. In principle it can be built on the same temporal-contrastive logic as TCL/PCL, but it would need simulated pairs with known correspondence to train.

### Gaps
- No source found applies GW or contrastive alignment between a *physical PDE simulator* and *economic* data, apart from the PSoPS preprint, which aligns economic series with each other.
- No sample-complexity results for IDOL or iVAE at a few hundred time steps were found.
- TDRL (Yao et al., NeurIPS 2022) and CaRiNG were not separately fetched. IDOL is said to report TDRL assuming conditional independence with no instantaneous links.

---

## Q4. Simulation-based inference (NPE) to fit physical or agent-based simulators to real data, and model comparison between simulators

### Takeaway
SBI is the most rigorous route to "fit a fluid simulator and an alternative to the same 8-sector data and compare them". Economic ABMs have already been calibrated with NPE at modest simulation budgets (Dyer et al. JEDC 2024). The weak point is **misspecification**: every candidate (fluid, Darcy, VAR) is wrong, and amortised posteriors and evidence estimates can be badly miscalibrated under misspecification unless diagnostics and self-consistency losses are used.

### Cited Findings
- **Black-box Bayesian inference for economic ABMs.** Dyer, Cannon, Farmer, Schmon, J. Econ. Dyn. & Control 2024, arXiv:2202.00625. NPE and neural ratio estimation recover approximate ground-truth posteriors better than traditional methods with simulation budgets "orders of magnitude lower"; simulation-based calibration (SBC) checks the amortised estimators. Benchmark includes Brock–Hommes. — [arXiv](https://arxiv.org/abs/2202.00625v1); [Oxford ORA](https://ora.ox.ac.uk/objects/uuid:957f169d-f93f-41e5-9ed0-ed68b1ecd0f5)
- **Calibrating ABMs to microdata with graph neural networks** (Dyer et al., arXiv:2206.07570). Temporal GNNs as learned summary statistics that take network-structured data directly. — [arXiv PDF](https://arxiv.org/pdf/2206.07570v1.pdf)
- SBI4ABM applied to a labour-market ABM on job-transition networks (Lopes Alves, arXiv:2602.15572, 2026 preprint). — [arXiv HTML](https://arxiv.org/html/2602.15572v2)
- Double-Flow NPE for ABMs, benchmarked on Brock–Hommes (arXiv:2610.35442, 2026 preprint). — [arXiv PDF](https://arxiv.org/pdf/2610.35442)
- **sbi toolkit.** Boelts, Deistler et al., "sbi reloaded", JOSS 10(108):7754, 2025 (arXiv:2411.17337). PyTorch; NPE/NLE/NRE, diagnostics, defaults; github.com/sbi-dev/sbi. — [JOSS](https://joss.theoj.org/papers/10.21105/joss.07754)
- **Misspecification detection** (Schmitt et al., arXiv:2112.08866). BayesFlow posteriors match MCMC when the model is well specified but diverge under misspecification. An MMD-based measure in the learned summary space detects this without supervision. — [arXiv](https://arxiv.org/abs/2112.08866v2)
- **Amortised model comparison under misspecification** (Kucharský et al., arXiv:2508.20614 / 2512.14308, 2025 preprints). Across 2 synthetic and 2 real case studies, estimating marginal likelihoods *through approximate parameter posteriors* consistently beat methods that approximate evidence or model probabilities directly. They recommend self-consistency training on the empirical data. — [arXiv HTML](https://arxiv.org/html/2508.20614); [arXiv](https://arxiv.org/pdf/2512.14308)

### Inferences
- **Fit to 8 nodes × ~225 steps: yes, as long as the parameter count is small.** NPE needs many *simulations* (cheap: an 8-node network ODE runs in milliseconds), not many *observations*. One real dataset of 225 quarters is the usual SBI setting. The bottleneck is summary statistics. Hand-crafted ones are a strong default at this size: the project's relaxation times, sign of the Darcy coefficient, spectra, AUROC-type stress statistics and DSA distances. A temporal GNN embedding (Dyer et al. 2022) could replace them but would add training variance.
- **Model comparison design.** Candidates: (M1) network Navier–Stokes/shallow-water with inertia; (M2) Darcy/diffusion with sources; (M3) a linear VAR or random-walk null; (M4) the project's agent-based model. Use posterior-based evidence estimates (per Kucharský et al.), report MMD misspecification scores for each (Schmitt et al.), and run SBC. If every model is flagged as misspecified, that is itself evidence for the "show none do" branch.
- How quality is measured: SBC rank histograms (calibration), posterior predictive checks, MMD misspecification distance, and posterior model probabilities or Bayes factors. Identifiability shows up as posterior shape: flat or ridged posteriors flag non-identified fluid parameters (e.g. viscosity versus inertia when inertia is near zero).

### Gaps
- No source found applies SBI to a *fluid or PDE-on-graph* model of financial flows.
- No source gives explicit simulation budgets for 5–15-parameter network models; Dyer et al. say only "orders of magnitude lower" than traditional methods.
- The latest version of the Kucharský et al. preprints was not checked; two arXiv IDs exist with similar titles.

---

## Q5. Graph neural ODEs / message-passing models with interpretable edge and node functions (Cranmer et al. 2020 and successors): reading off a flow law per edge

### Takeaway
The "GNN, then symbolic regression on messages" recipe has matured into dedicated network-dynamics discovery systems (LLC, Nat. Commun. 2025; ND², Nat. Comput. Sci. 2025). They split each node's derivative into a self term and a sum of pairwise interaction terms, which is exactly the structure of a network fluid law (node storage plus edge flux). With 8 nodes there are only 8×7 = 56 directed edges, so the edge function has few training examples. It should be a small parametric family (Darcy versus quadratic drag versus advection) more than a free neural net.

### Cited Findings
- **Cranmer et al.**, "Discovering Symbolic Models from Deep Learning with Inductive Biases", NeurIPS 2020, arXiv:2006.11287. Trains a GNN with sparse latent messages, then runs symbolic regression on the learned message and node functions. Recovered force laws and Hamiltonians and found a new formula for dark-matter concentration. The extracted symbolic expressions generalised out of distribution *better than the GNN itself*. — [arXiv](https://arxiv.org/abs/2006.11287v2); [NeurIPS](https://proceedings.neurips.cc/paper/2020/hash/c9f2f917078bd2db12f23c3b413d9cba-Abstract.html)
- **LLC (Learning Law of Changes).** Hu, Cui, Yang, "Learning interpretable network dynamics via universal neural symbolic regression", Nature Communications, July 2025 (DOI 10.1038/s41467-025-61575-7). Model: dX_i/dt = Q_self(X_i) + Σ_j A_ij Q_inter(X_i, X_j). Two neural nets are fitted to numerical derivatives, then a pretrained transformer symbolic regressor converts each into an equation, with BFGS constant refinement. This reduces an (N·d)-variate problem to a d-variate and a 2d-variate one. Noise tested at SNR 70 to 40 dB (phase noise worst); robust to deleted edges, and self dynamics are unaffected by missing edges. Metrics: adjusted R², normalised Euclidean distance on trajectories and derivatives, term recall/precision. Real data: COVID-19 spread on the airline network, pedestrian flow. Code on Code Ocean, 10.24433/CO.3947449.v2. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12228748/)
- **ND² (Neural Discovery of Network Dynamics).** Yu, Ding, Li, "Discovering network dynamics with neural symbolic regression", Nature Computational Science 2025 (DOI 10.1038/s43588-025-00893-8). Guided symbolic search with NDformer, a GNN+transformer pretrained to predict formula symbols from network structure. Recovered ground-truth formulas exactly on synthetic benchmarks; applied to two natural systems and one social system with no established dynamics. A News & Views commentary appeared in Jan 2026. — [PDF (authors' site)](https://fi.ee.tsinghua.edu.cn/~dingjingtao/papers/ND2-NCS-25.pdf); [commentary summary](https://comdig.cssociety.org/2026/02/14/discovering-network-dynamics-with-neural-symbolic-regression/)
- Related preprint: "Neural Symbolic Regression of Complex Network Dynamics" (arXiv:2410.11185). — [arXiv HTML](https://arxiv.org/html/2410.11185v1)
- I found no 2023–2026 paper that extends Cranmer et al. specifically on edge messages. The search surfaced only the original. — [arXiv](https://arxiv.org/abs/2006.11287v2)

### Inferences
- **Most interpretable route for this project.** The LLC decomposition maps one-to-one onto fluid terms on a graph:
  - Q_self(X_i) ↔ node storage, relaxation and sources (holding gains, new credit);
  - Q_inter(X_i, X_j) ↔ edge flux. Darcy predicts Q_inter = c_ij (φ_j − φ_i) with conductance c (here 1/spread). Momentum or Navier–Stokes predicts a dependence on edge flow history (inertia) and quadratic drag.
  
  Fit the decomposition, then test which symbolic family the learned Q_inter matches. "None" is the outcome where the symbolic fit is no better than a linear-VAR edge term.
- **Sample size: tight but workable if constrained.** 225 quarters × 56 directed edges gives ~12,600 edge samples, but they are strongly correlated. Numerical derivatives from quarterly data are noisy (LLC was tested only down to SNR 40 dB). Weak-form or integral losses would help more than finite differences: fit by integrating the ODE over one or more quarters rather than differentiating. A known sector-to-sector network A_ij (the Z.1 from-whom-to-whom matrices) should be imposed, not learned.
- Identifiability caveat: the split into self and interaction terms is unique only up to terms that depend on X_i alone. Any f(X_i)·deg(i) can move between Q_self and Q_inter. With 8 nodes and similar degrees this ambiguity is real. It can be fixed by requiring Q_inter(x, x) = 0 (no flux between equal potentials), which is physically natural for Darcy and fluid laws.
- Tooling: PySR (Cranmer's symbolic regression library) is the usual back end for the Cranmer recipe; it is not re-verified here.

### Gaps
- Code for ND² was not located in the sources read.
- No study found that uses these methods on networks with fewer than ~10 nodes and a few hundred time steps; the reported benchmarks use larger networks and simulated data.

---

## Q6. Combined architecture: "find the economic features that behave like each fluid term, or show none do"

### Takeaway
No published method does the whole job, but the ingredients fit together into a four-stage design that is feasible at 8 nodes × ~225 quarters:

1. a **sparse, constrained encoder** from Z.1 variables to fluid fields;
2. a **graph self/interaction decomposition with a library limited to fluid terms**;
3. **spectral and conjugacy tests** against a simulator;
4. **SBI model comparison with misspecification checks**, plus surrogate nulls that make "none do" a testable outcome rather than a failure to fit.

Everything below is my synthesis (inference), not a published method.

### Cited Findings (ingredients and their sources)
- Constrained latent coordinates with a target equation class: SINDy autoencoder ([arXiv:1904.02107](https://arxiv.org/pdf/1904.02107)); conjugacy-as-regulariser ([arXiv:2104.01874](https://arxiv.org/abs/2104.01874v2)); normal-form constraint ([arXiv:2106.05102](https://arxiv.org/abs/2106.05102v1)); Bayesian inclusion probabilities ([arXiv:2211.10575](https://arxiv.org/pdf/2211.10575)).
- Node/edge decomposition with symbolic read-out: [Cranmer et al. 2020](https://arxiv.org/abs/2006.11287v2); [LLC 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12228748/); [ND² 2025](https://fi.ee.tsinghua.edu.cn/~dingjingtao/papers/ND2-NCS-25.pdf).
- Dynamics-level comparison and conjugacy: [DSA](https://github.com/mitchellostrow/dsa); [InputDSA](https://arxiv.org/html/2510.25943v2); [Koopman eigenvalues](https://arxiv.org/abs/2302.09160v2); with the [CSA critique](https://arxiv.org/abs/2607.04493).
- Correspondence across incomparable spaces: [Gromov-DTW](https://arxiv.org/pdf/2006.12648); [PSoPS](https://arxiv.org/abs/2609.07019).
- Identifiability via regimes and sparsity: [Yao et al. 2024](https://arxiv.org/abs/2405.13888v3); [IDOL](https://arxiv.org/abs/2405.15325v3).
- Fitting and model comparison under misspecification: [Dyer et al. 2024](https://arxiv.org/abs/2202.00625v1); [sbi](https://joss.theoj.org/papers/10.21105/joss.07754); [Schmitt et al.](https://arxiv.org/abs/2112.08866v2); [Kucharský et al.](https://arxiv.org/html/2508.20614).

### Inferences (proposed architecture)
1. **Encoder (which feature plays which role).** For each sector i, define fluid fields by a sparse, shared linear (or monotone) map from a small candidate set of Z.1 and market variables:
   - density ρ_i ← {assets/GDP, liabilities/GDP, net worth/GDP};
   - potential φ_i ← {net debt, profit share, spread, yields, …};
   - conductance c_ij ← {1/spread, bilateral exposure}.
   
   Use group-lasso or Bayesian spike-and-slab over candidates. The posterior inclusion probabilities are the answer to "which feature behaves like each term".
2. **Dynamics on the fixed Z.1 graph.**

   dρ_i/dt = S_i(·) + Σ_j A_ij Q(ρ, φ, c; θ)_ij

   Q comes from a nested library: {Darcy c(φ_j−φ_i)} ⊂ {+ advection} ⊂ {+ inertia (2nd-order / flow memory)} ⊂ {+ quadratic drag / nonlinear advection (Navier–Stokes-like)}. Fit with an integral (weak-form) loss over quarters. Impose Q(x, x)=0 to fix the self/edge ambiguity. Fall back to a small neural Q_inter followed by symbolic regression (LLC/Cranmer) to catch laws outside the library.
3. **"None do" tests.**
   - (a) Ablation: drop each fluid term and compare out-of-sample (rolling-origin) error against a VAR(1)/VAR(2) baseline with the same parameter count.
   - (b) Surrogates: refit on IAAFT and sector-shuffled data. A term's inclusion probability must exceed its surrogate distribution.
   - (c) Spectral test: Koopman/DSA eigenvalues of the real data versus the fitted fluid simulator versus surrogates. Complex eigenvalue pairs are required for the inertial or wave terms, and the project's real AR(2) roots predict they will be absent.
4. **SBI layer (comparing models).** Wrap M1–M4 (Q4) as simulators. Use NPE with hand-crafted summaries (relaxation times, Darcy coefficient, spectrum, DSA distance to the data). Compare models through posterior-based evidence. Report SBC and MMD misspecification flags.
5. **Identifiability levers.**
   - Regime indices (pre/post-1970, stress episodes, policy eras) act as the iVAE auxiliary variable.
   - Known network sparsity serves as the IDOL-style assumption.
   - Fix a gauge (e.g. normalise φ to unit variance, set one sector's potential to 0), since Darcy's law is invariant to φ→aφ+b paired with c→c/a.
   - Report results as equivalence classes when a symmetry remains.

- **Honest sample-size verdict.** Stages 2–4 use well under 50 parameters and are feasible at 225×8. Stage 1 is feasible only with a short candidate list (≤ ~5 candidates per field). Deep conjugacy nets, DFORM and CRL-style identifiable VAEs are *not* realistic at this size except on simulated data used to validate the pipeline. Before touching real data, the pipeline should first be run on synthetic data generated by the project's own agent model and a network shallow-water model at matched length and noise, to measure recovery.

### Gaps
- No published architecture combines constrained encoding, a graph fluid library and SBI model comparison. The design above is untested.
- No sources quantify how many quarters are needed to tell Darcy from momentum laws on an 8-node graph. A power analysis via simulation is required.
