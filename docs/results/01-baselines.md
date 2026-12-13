# Baseline models: measured results against the literature

Every measured number below comes from `results/baselines.json`, written by
`uv run python experiments/baselines.py --out results` (seed 0, full mode). `results/` is
git-ignored, so the command regenerates it; the figures in `docs/results/figures/` are copies
of the PNGs it writes. Each run is a single seed, so none of the measured values has an error
bar. Mean wealth is 1.0 in every run, and "top 1%" means the richest 1% of agents.

## Exchange models (`simulate_exchange`)

N = 20,000 agents, seed 0. No saving and uniform saving run 400 sweeps; heterogeneous saving
(lambda_i uniform on [0, 1)) runs 2,000 sweeps.

| Quantity | Literature value | Measured |
|---|---|---|
| No saving: Gini | 0.5 (exponential law, Drăgulescu and Yakovenko 2000) | 0.4971 |
| No saving: top-1% share | not given in the sources used | 0.0555 |
| Uniform saving 0.5: Gini | 0.273 (gamma fit of Patriarca, Chakraborti and Kaski 2004) | 0.2745 |
| Uniform saving 0.5: top-1% share | not given in the sources used | 0.0280 |
| Heterogeneous saving: tail exponent | about 1 (Chatterjee, Chakrabarti and Manna 2004) | Hill estimate 0.981 |
| Heterogeneous saving: Gini | not given in the sources used | 0.7795 |
| Heterogeneous saving: top-1% share | not given in the sources used | 0.4291 |
| Rank mobility, state at 90% of the run vs end: none / uniform / heterogeneous | not given | 0.992 / 0.992 / 0.298 |

The 0.273 value is 6.5625/24, the Gini of a gamma law with shape 4 (the fit at lambda = 0.5),
not a simulation result of that paper. The Hill estimates for the first two cases (3.85 and
6.52 in the JSON) are not tail exponents: those laws are not power laws and the estimate only
reflects the 5% cut-off. They are listed in the JSON and not interpreted here.

![Exchange models](figures/exchange.png)

## Bouchaud-Mézard model (`simulate_bouchaud_mezard`)

N = 20,000 agents, dt = 0.001, 20,000 steps (simulated time 20), seed 0, sigma = 1.
The stationary law is inverse-gamma with mu = 1 + J/sigma^2 (Bouchaud and Mézard 2000, Eq. 7).

| Quantity | Literature value | Measured |
|---|---|---|
| J = 2: tail exponent | mu = 3 | Hill estimate 2.643 |
| J = 2: Gini | not given in the sources used | 0.3720 |
| J = 2: top-1% share | not given | 0.0692 |
| J = 0.5: tail exponent | mu = 1.5 | Hill estimate 1.436 |
| J = 0.5: Gini | not given | 0.6284 |
| J = 0.5: top-1% share | not given | 0.2493 |
| Rank mobility, J = 2 / J = 0.5 | not given | 0.9966 / 0.8994 |

![Bouchaud-Mézard](figures/bouchaud_mezard.png)

## Yard-sale model with redistribution and WAA (`simulate_yardsale`)

chi = 0.05, gamma = 1, seed 0, N = 200 agents, simulated time 400 per run. dt is set per run
to min(0.01, 0.5/(zeta N)^2), which keeps the win probability inside [0, 1]; `clipped_trades`
is 0 in every run. The literature value is the oligarch's share max(0, 1 - chi/zeta)
(Boghosian et al., Physica A 476, Eq. 78 of the arXiv source). Measured: the richest
agent's share of total wealth.

| zeta/chi | dt | Literature share | Measured share | Gini | Hill estimate |
|---|---|---|---|---|---|
| 0 | 0.01 | 0 | 0.0505 | 0.7231 | 2.861 |
| 0.5 | 0.01 | 0 | 0.0878 | 0.7071 | 2.242 |
| 0.8 | 0.0078125 | 0 | 0.0928 | 0.7429 | 1.516 |
| 1.0 | 0.005 | 0 | 0.1060 | 0.7579 | 1.351 |
| 1.25 | 0.0032 | 0.2 | 0.1967 | 0.7633 | 1.119 |
| 2.0 | 0.00125 | 0.5 | 0.4775 | 0.8048 | 1.473 |
| 4.0 | 0.0003125 | 0.75 | 0.7552 | 0.8806 | 1.440 |

The Hill column is not a reliable tail exponent: it uses the top 5% of 200 agents, which is
10 agents, and above zeta/chi = 1 the oligarch is inside that tail.

Rank mobility for these runs is in the JSON (0.852 to 1.036). A value above 1, as at
zeta/chi = 1.25, means the Spearman correlation between the two snapshots is slightly
negative.

![Yard-sale](figures/yardsale.png)

## 1. Where measurement and literature disagree

The likely reasons are my interpretation, not tested facts.

- **Yard-sale, zeta/chi at or below 1.** The literature share is 0, but the richest of 200
  agents holds 0.05 to 0.11. Likely reason: the literature value is for many agents and small
  dt, while 200 agents leave a richest agent that is well above the 0.005 average share
  just from fluctuations; near zeta/chi = 1 slow relaxation and a single seed add to it. I did
  not test either explanation (no run with different N or seed).
- **Yard-sale, zeta/chi at or above 1.25.** Agreement is within 0.03 (0.197 vs 0.200,
  0.478 vs 0.500, 0.755 vs 0.750) with `clipped_trades` at 0. A separate diagnostic run
  (`yardsale.clipping_diagnostic`: 500 agents, chi = 0.05, zeta = 0.1, dt = 0.01, 20,000
  sweeps) clipped 13,981 trades and left the richest agent with 0.287 of the wealth against
  the predicted 0.5. So at dt = 0.01 the oligarch's share fell well short of the prediction
  while clipping occurred; whether clipping caused the shortfall was not isolated (no run
  at that size with a smaller dt). Single seed, so I cannot say how much of the 0.022 shortfall at zeta/chi = 2 is noise.
- **Bouchaud-Mézard Hill estimates.** 2.643 vs 3 and 1.436 vs 1.5 are both below mu. Likely
  reason: the Hill estimate uses the top 5% of 20,000 agents, and an inverse-gamma law is only
  asymptotically a power law, so a 5% tail still contains the bend of the distribution. The
  measured values do not tell the two cases apart from that bias; I did not vary the tail
  fraction.
- **Exchange, no and uniform saving.** Gini 0.4971 vs 0.5 and 0.2745 vs 0.273 agree to
  within 0.003; no disagreement to explain.
- **Exchange, heterogeneous saving.** The Hill estimate 0.981 agrees with "about 1". I
  did not measure how quickly this model converges, and I measured only one run of 2,000 sweeps and one tail
  fraction, so the agreement does not show the exponent has converged. The top-1% share
  0.4291 and rank mobility 0.298 show that wealth is both concentrated and persistent in
  this run; I did not test why.

## 2. What Step 1 of Tasks 4 and 5 found in the papers

**Task 4 (Bouchaud-Mézard, cond-mat/0002374).** The check was made through a summarised
mirror of the paper (an ar5iv page read through a summarising fetch), not the PDF. Reported:
Eq. 3 is dW_i/dt = eta_i W_i + J (Wbar - W_i) with Gaussian noise of variance 2 sigma^2, read in
the Stratonovich sense; Eq. 5 normalises by the mean; Eq. 7 is the inverse-gamma law with
mu = 1 + J/sigma^2. Converting to Ito, the extra sigma^2 w cancels the -sigma^2 w drift,
giving dw = J(1 - w)dt + sqrt(2) sigma w dW, which is the implemented rule. The noise
correlator <eta^2> = 2 sigma^2 dt was inferred, not quoted. No correction to
`docs/foundation.md` section 6.2 was found.

**Task 5 (yard-sale, Physica A 476).** The check was made on the arXiv LaTeX source, not the
journal text, so the equation numbers (Eq. 31, 62, 78) are counts of numbered environments in the arXiv
source and the journal numbering may differ. The stake sqrt(gamma dt) min(w, x), the
normalisation of the bias by mean wealth (not total), and the redistribution term all matched the
plan. The paper's tau is called chi in this package, following the later paper.
Not read: the published journal version.

**Correction to the plan.** The "Oligarchy as a phase transition" Physica A 476 paper is
arXiv:1511.00770. arXiv:1604.02370 is a different paper, on the Affine Wealth Model; it restates
the extended yard-sale rule in its Eqs. 1-2 and cites the Physica A paper. `docs/foundation.md`
cites 1511.00770 (v2) for this paper, so no change is needed there; any plan text that sends
the reader to 1604.02370 for it should be corrected.

**Run-parameter change.** Task 5 reported that with dt = 0.01 the bias probability was clipped,
so the share could not be tested. The diagnostic run (500 agents, dt = 0.01, zeta/chi = 2)
measured 13,981 clipped trades and an oligarch share of 0.287 against the predicted 0.5. This
report therefore uses 200 agents and dt = min(0.01, 0.5/(zeta N)^2) for the sweep rather than
1,000 agents at dt = 0.01.

## 3. What the J = 0.5 run shows about second-order statistics

With J = 0.5 and sigma = 1, mu = 1.5, so the mean is finite and the variance is not. In this
run only first-moment quantities were computed or are stable to report: the Gini (0.6284), the
top-1% share (0.2493, versus 0.0692 at J = 2) and the Hill estimate (1.436). I did not compute the
sample variance or any other second moment, and ran one seed only, so this run has no
number for how unstable such a statistic would be. What it does show is limited: at the same sigma, lowering J from 2 to 0.5 raises the top-1%
share from 0.0692 to 0.2493. That sample variances of this model do not converge with N is a
property of mu < 2 from the theory, not something these runs measured. Checking it needs the
sample variance at several N and seeds, which this experiment does not do.
