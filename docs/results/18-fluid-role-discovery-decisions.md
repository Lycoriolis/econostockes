# Fluid role discovery: controller rulings and owner decisions

This file is the tracked copy of the decision record behind `docs/results/18-fluid-role-discovery.md`
and the discovery code (`src/econostockes/discovery/`). Both cite rulings by number (R1–R48) and
cite owner decisions by date. The record was kept in a work ledger that is not in the repository.
The entries below are copied from it word for word, apart from three changes:
- local machine paths are replaced by repository-relative ones;
- each ruling is split at its dashes into what was decided, why, and the cost if wrong;
- personal details are left out.

A ruling is a call the controller made while building the stage, usually where the plan and the
spec disagreed or said nothing. The spec (`docs/superpowers/specs/2026-12-13-fluid-role-discovery-design.md`)
was binding over the plan. "T1"…"T10" are the build tasks:
- T1 Rust simulator;
- T2 panel and contenders;
- T3 rungs 1–4;
- T4 VARX and nulls;
- T5 spectral and comparison;
- T6 Stage 0;
- T7 real-data role discovery;
- T8 agent-model bank;
- T9 Stage 4 comparison;
- T10 holdout and write-up.

## 1. Rulings

**Unnumbered ruling.**
- Decided: work in place on branch, no separate worktree
- Why: data/raw/ (gitignored Z.1 zip, FRED csv fetched via browser) and .venv exist only in this checkout
- Cost if wrong: none, branch isolates main.

**R1.**
- Decided: simulate_batch takes exogenous arrays per batch (S, g_Y, potential/conductance/strain/temperature inputs as (T,N,k) or (T,N,N) as needed) plus params; free simulation for Criterion B feeds forecast exogenous paths built in Python from t0 info.
- Why: spec §5/§6 Test 3 require t0-only conditioning
- Cost if wrong: interface rework in T1.

**R2.**
- Decided: T1 adds a small pure-NumPy reference integrator (src/econostockes/discovery/reference_sim.py) used only for parity tests on tiny graphs.
- Why: plan mandates parity
- Cost if wrong: one small file.

**R3.**
- Decided: ρ advanced by flows and S/substeps within the quarter; dilution applied once at quarter end as ρ_t = ρ_{t−1} − J_t + S_t − g_t ρ_{t−1}; J_t = quarterly total inflow.
- Why: spec §5 exact identity
- Cost if wrong: none.

**R4.**
- Decided: first target quarter is 1953Q3 for every model (uniform sample): fit 246 quarters, era 1 = 1953Q3–1973Q4 (82). Disclosed in results.
- Why: spec says 247 but data cannot supply spread_{t−1} at 1953Q2
- Cost if wrong: one quarter.

**R5.**
- Decided: gross_turnover = (|FU^A| + |FU^L|)/Y per sector; its vol = std over t−5..t−1.
- Why: spec names it without formula
- Cost if wrong: low.

**R6.**
- Decided: nulls.py implements the spec's surrogates (binding); plan's extras may be added but do not replace them.
- Why: spec binding.
- Cost if wrong: not recorded in the ledger

**R7.**
- Decided: compare.py also implements MMD misspecification distance and predictive log score.
- Why: spec binding.
- Cost if wrong: not recorded in the ledger

**R8.**
- Decided: T6 runs both: synthetic Stage 0 power analysis (recovery rates, τ_min(SNR) grid) AND the plan's CV calibration; all written to frozen_config.json before real-data fit (T7).
- Why: spec binding.
- Cost if wrong: not recorded in the ledger

**R9.**
- Decided: commit frozen_config.json and small JSON verdicts with git add -f; large .npz stays ignored.
- Why: plan gate needs commit
- Cost if wrong: none.

**R10.**
- Decided: ABM bank runs in background, alone, with timings checked on a small pilot first; n_runs may drop to 200 (plan's lower bound) if the pilot shows >3 h.
- Why: memory rule on hot laptop.
- Cost if wrong: not recorded in the ledger

**R11.**
- Decided: write docs/results/18-fluid-role-discovery.md.
- Why: repo convention.
- Cost if wrong: not recorded in the ledger

**R12.**
- Decided: STOP before executing run_holdout; ask owner.
- Why: single-shot, cannot be undone.
- Cost if wrong: not recorded in the ledger

**R13.**
- Decided: record 8-sector split + corporate sub-panel as exploratory appendix (never in frozen 8-sector verdict) as provisional, flagged for owner in final report.
- Why: not recorded separately in the ledger
- Cost if wrong: not recorded in the ledger

**R14.**
- Decided: merge Phase 0 into T1 (toolchain: maturin/PyO3 build, sbi/torch probe) and T2 (Z.1/FRED inventory)
- Why: Phase 0 has no code of its own and is a prerequisite of each
- Cost if wrong: none.

**R15.**
- Decided: φ and c are frozen at start-of-quarter values (ρ_{t−1}, X_{t−1}) for all substeps
- Why: spec §5 defines φ_{i,t−1}, Q_ij from t−1 values
- Cost if wrong: small sim change. Sent to implementer before review.

**R16.**
- Decided: keep main window 1953Q3–2014Q4 (246) with definitions unchanged. Each contender carries its first valid quarter; values before it are NaN (never zero-padded). Rung 1 (φ, c) uses only contenders valid from 1953Q3. The T slot and rung 2 (strain) are fitted on the quarters where their contenders exist (turnover_vol 1954Q1+, strain 1956Q1+), nested rung-1-vs-rung-2 comparisons on that common sample; shortened era 1 disclosed
- Why: spec §11 (no zero-padding; late series as secondary) and §5 definitions
- Cost if wrong: rung 2 and T judged on 236/242 quarters instead of 246.

**R17.**
- Decided: w_ij = 1 primary, with a weights argument; FWTW download and topology check deferred to a secondary check after the main fit (spec §11: late-starting FWTW only as secondary topology check)
- Why: not recorded separately in the ledger
- Cost if wrong: conductance topology untested in the main verdict.

**R18.**
- Decided: fix now — move load_z1/load_fred/SECTORS/ROOT into the package (src/econostockes/discovery/z1io.py); ns_checks.py re-imports them with behaviour unchanged (relaxes my "don't touch ns_checks" only to a re-import); also filter FRED dates to the requested range before averaging (minor 2) and move the data-free holdout-guard test out of the data skip (minor 1)
- Why: layering + holdout hygiene
- Cost if wrong: one small refactor.

**R19.**
- Decided: fix round 1 also takes the load-bearing minors: rung4 must raise if inv_spread control absent; weights consistency (fit.py baseline vs contenders' built-in w; temperature weights = rung-1 weights); s_hat units/docstring; identify_roles era winners from the same model as bag winners, separate thresholds for inclusion vs winner share; κ recovery test; edge guards (block_len≤0, n_folds<2, short era); and the proposed split of fit.py into core/rungs/roles before later tasks import it
- Why: all feed Stage 0 or the real verdicts
- Cost if wrong: larger fix diff.

**R20.**
- Decided: two-slot identifiability — a contender with a stable winner across bags and eras is "identified" in that slot (spec §11: unstable winners → not identified); the brief's literal "planted in two slots ⇒ not identified" is superseded
- Why: spec binding
- Cost if wrong: none.

**R21.**
- Decided: VARX uses S_{i,t−1}, not S_{i,t}
- Why: S_t = ΔN_t/Y + J_t contains J_t by construction, and S_t is not t0-information
- Cost if wrong: none.

**R22.**
- Decided: lag selection by equation-wise EBIC; γ is a Stage 0 frozen argument constrained > 0 (dense BIC under-selects, γ=0 over-selects on synthetic)
- Why: not recorded separately in the ledger
- Cost if wrong: Stage 0 one more frozen value.

**R23.**
- Decided: detrended phase surrogates keep trends and sector means (spec's "detrended" surrogates; conservative)
- Why: spec binding, not an owner call.
- Cost if wrong: not recorded in the ledger

**R24.**
- Decided: Criterion B primary target = J (the flow the fluid law predicts); rho score reported as secondary only
- Why: ρ̂ error = J error + S-forecast error + g error, and the S (revaluation) forecast error is common to all models and dominates, so ρ scores cannot separate models well; not a leak
- Cost if wrong: ρ under-weighted.

**R25.**
- Decided: allow a mixed-span phase block, randomised on its common span (latest first valid quarter), earlier rows NaN; default block for real contenders = all X in one block
- Why: matches R16 (late contenders fitted on their common range) and R6
- Cost if wrong: surrogates for rungs using late contenders cover 236–242 quarters.

**R26.**
- Decided: the ABC stop rule (final acceptance rate) is a Stage 0 frozen argument; T5's post-hoc change is accepted ONLY as disclosed method-validation on synthetic data and must be reported in the results doc as such
- Why: not recorded separately in the ledger
- Cost if wrong: an over-tuned validation; the real run is unaffected because Stage 0 freezes before real data.

**R27.**
- Decided: MMD low power (wrong model never outside q95 in T5 synthetic) is a finding, not a bug to tune: report it; Stage 0 power analysis must measure MMD power and the results doc must say if Criterion A's MMD leg is underpowered. OWNER NOTE: raise at the end.
- Why: not recorded separately in the ledger
- Cost if wrong: not recorded in the ledger

**R28.**
- Decided: out-of-support proposals count as rejected (weight 0, counted, not simulated); add bounded-prior analytic test.
- Why: not recorded separately in the ledger
- Cost if wrong: not recorded in the ledger

**R29.**
- Decided: the stop rule min_acceptance=0.005 is kept as the candidate but its gate is re-run on pre-declared fresh seeds and fresh θ (not used in any diagnostic); the result is reported whatever it is; if the gate fails it is marked xfail(strict) with the observed values
- Why: never re-tuned
- Cost if wrong: the gate may honestly fail, which is a finding for Stage 0/owner.

**R30.**
- Decided: bank evidence uses exact k/n_bank acceptance; record distinct bank rows within ε per generation; a min_bank_hits argument (Stage 0 freezes) flags/refuses generations below it.
- Why: not recorded separately in the ledger
- Cost if wrong: not recorded in the ledger

**R31.**
- Decided: summaries entering the M1–M4 comparison must be sector-label free (permutation-invariant, e.g. sorted per-sector quantities), so M4 needs 8 nodes but no Z.1 labels (spec §9)
- Why: not recorded separately in the ledger
- Cost if wrong: loses which-sector information in Criterion A.

**R32.**
- Decided: summaries use input-blind DMD eigenvalues (M4 has no Z.1 inputs); InputDSA stays in the Stage 3 spectral check on M1–M3
- Why: accepted spec deviation, disclosed.
- Cost if wrong: not recorded in the ledger

**R33.**
- Decided: M3 (VARX, dozens of coefficients) enters ABC/model comparison as a bank: summaries from simulations at its fitted coefficients with residual-bootstrap parameter draws
- Why: same bank path as M4. OWNER NOTE: asymmetry (M1/M2 get ABC posteriors; M3/M4 enter as banks).
- Cost if wrong: not recorded in the ledger

**R34.**
- Decided: the "predictive log score" in Criterion A is a Gaussian synthetic likelihood on J summaries (the only form M4 can take); forecast-density scoring for M1–M3 stays in forecast.py (CRPS, Criterion B). OWNER NOTE.
- Why: not recorded separately in the ledger
- Cost if wrong: not recorded in the ledger

**R35.**
- Decided: Stage 0 split — 0a (T6: synthetic power analysis + real-window CV) frozen before T7; 0b (M4-dependent ABC/MMD/bank settings) implemented as a pre-declared procedure in T6, run unchanged after T8 and before T9's real-data comparison, synthetic + bank only
- Why: spec Stage 0 includes the agent bank but T8 comes after T6
- Cost if wrong: 0b frozen after real fit (T7) was seen; mitigated by committing the procedure first.

**R36.**
- Decided: Stage 0 rerun (Task 6 round 2): synthetic discrepancy enters along the all-ones direction only (equal share per sector, i.e. perfectly correlated), so 1⊥ is uncontaminated; LS fits are invariant to the 1-component (predictions lie in 1⊥). Gate re-stated: signal vs discrepancy's 1⊥ component (0 by construction) → report; detectability then comes from the power sweeps. Old no-go kept in config and report as "gate_v1 (independent-errors reading): no-go, margin 0.246". Disclosed as an owner decision made after seeing the result.
- Why: not recorded separately in the ledger
- Cost if wrong: not recorded in the ledger

**R37.**
- Decided: residual noise coloured to match the real fit-window residual persistence (circular block bootstrap of real rung-1 residuals with the PW block length, or an AR fit matching it) instead of AR(0.21)
- Why: spec deviation disclosed in spec — AR(0.21) gives b≈4 vs real b≈23, so power was optimistic.
- Cost if wrong: not recorded in the ledger

**R38.**
- Decided: grids at an edge are extended one step beyond the edge before the rerun, disclosed (VARX lag sets add (1,2,4,8); exog p up to 8; DMDc d up to 6; γ add 2.0; l1_c extended downward to where conductance contenders enter, incl. 0.001 and 0.0005)
- Why: CV on the fit window only; extending a grid whose optimum sits on its edge is standard and pre-fit.
- Cost if wrong: not recorded in the ledger

**R39.**
- Decided: implement paired one-SE: for each cell c, d_k = L_k(c) − L_k(best), SE_c = sd(d, ddof=1)/√K; c is in band if mean(d) ≤ SE_c; among in-band cells choose the simplest (largest l1_phi + l1_c, same declared tie order). Pre-declare + commit before rerun; rerun the sweeps (~1.2 h, alone). Keep the unpaired result as "selection_v1 (unpaired one-SE): (l1_phi 1.0, l1_c 0.2), empty rung-1 fit" beside it in config and report. Disclosed as post-hoc owner decision after seeing a degenerate band. If the paired rule still selects an empty model, report that honestly and stop for the owner. Seeds stay common-random-numbers across SNR (M-2), declared as such; rates reported with binomial CIs.
- Why: not recorded separately in the ledger
- Cost if wrong: one more ~1.2 h rerun.

**R40.**
- Decided: after the paired one-SE rule picks the simplest in-band cell c*, form its plateau: in-band cells with the same l1_phi whose real CV fits are identical to c* (same active set in every fold AND fold losses equal within rtol 1e-9); choose the member with the smallest l1_c. Same treatment for any other penalty axis that is a plateau at c* (report which). Fix _plateau to use this tolerance/active-set test (I-1). Disclose in POST_HOC_CHANGES that R39 and R40 were decided after the config recorded the real rung-1 active set (I-2), and stop recording real active sets in Stage 0 output going forward (keep only emptiness and counts)
- Why: the existing committed record stays as history. Keep the round-3 selection as "selection_v2 (paired one-SE, simplest tie-break): (0.05, 0.2)". Pre-declare + commit before rerun; rerun sweeps alone.
- Cost if wrong: another ~1.2 h rerun; real fit unchanged by construction.

**R41.**
- Decided: verdict vocabulary follows the spec anti-goal: "absent" only when the failing test's power was measured ≥ 0.8 (today: leverage_ratio, inv_spread via test 1); otherwise "fails gate: test k (power unmeasured)" with passing tests shown beside it; T test 2 marked "uninformative (zero power by construction)"; circulation "not identified (collinear with intercepts on this support)" flagged like the Dirichlet null.
- Why: spec §3 binding; brief error was mine
- Cost if wrong: labels only, no rerun.

**R42.**
- Decided: matched-complexity VARX for test 3: for each fluid model under test, k_fluid = its number of estimated mean parameters; among the frozen Stage 0 VARX grid settings (lag sets × γ), fit each on the fit window and take the one whose non-zero mean-parameter count is closest to k_fluid (ties: fewer parameters, then shorter max lag). Rule declared in fit_design and committed BEFORE rerunning test 3; the CV-best VARX result reported beside as "test3_varx_cvbest", disclosed post-hoc (owner decision after seeing the result). Strict rule unchanged.
- Why: not recorded separately in the ledger
- Cost if wrong: test 3 rerun only.

**R43.**
- Decided: no further VARX change
- Why: under the owner's strict rule every fluid model already fails test 3 against the random walk alone (J RMSE h=2,4, n.s.), so the VARX choice cannot change any verdict; disclose that the frozen grid's smallest VARX (24 params) is ~2× k_fluid and that test 3 is decided by the RW. OWNER NOTE for the write-up.
- Cost if wrong: write-up nuance only.

**R44.**
- Decided: M4 J_k = quarterly net money received by node k (inter-node flows − taxes + welfare + public wages/purchases at k), / run's 4-quarter total spending; treasury = 9th (slack) node; burn-in declared from a pilot; 246 quarters positional; LHS over parameters existing experiments vary; seeds by row index (enlargeable to 500); 8 held-out runs on a separate seed stream for Stage 0b; >10% failures → stop. Stage 0b runs at the start of T9 (it needs T9's model definitions), before any real-data comparison.
- Why: spec silent on mapping; owner chose spatial nodes
- Cost if wrong: bank rebuild.

**R45.**
- Decided: burn-in 360 months, declared + committed before a fresh pilot; burn-in check unchanged (same rule, same thresholds); if the fresh pilot still fails, stop and report (no further change). Disclosed as post-hoc (decided after the 120-month pilot). Old pilot json kept as history. Also document (no code change) what MonthRecord.spent vs flows[SPENDING] differ by.
- Why: not recorded separately in the ledger
- Cost if wrong: hides the model's early drift; ~1.2 h build.

**R46.**
- Decided: Stage 4 M3 = the R42 matched VARX (spec 'matched VARX'), entered as a bank per R33 with M4-equal size; M1 enters as gated (near-trivial) per owner decision; ABC priors for M1/M2 declared + committed before Stage 0b; Stage 0b runs unchanged, fills frozen_config 0b section (0a byte-identical) before any real comparison. T9 brief written (task-9-brief.md).
- Why: not recorded separately in the ledger
- Cost if wrong: Stage 4 rerun.

**R47.**
- Decided: InputDSA distances and Dirichlet/null p-values listed by the plan for stage4_abc_fit.json are not required for Task 9
- Why: the spec does not name them and the brief's Criterion A list (ABC, MMD, log score) governs; Dirichlet surrogates and the spectral check ran in Stage 3 (T7)
- Cost if wrong: an extra Stage 4 output to add before the holdout; carried as OWNER NOTE.

**R48.**
- Decided: zero refit; Criterion B rolling origins 2014Q4..2026Q3-h conditioned on t0, frozen exogenous forecaster; slices by target quarter; Criterion A holdout = posterior-predictive/bank draws over 47 qtrs from the 2014Q4 state (M4: last 47 qtrs of bank rows), envelope recomputed at length 47 by the same procedure, no new ABC; role stability and InputDSA descriptive; rehearsal on 2003Q2-2014Q4 with allow_holdout=False before the single real run; rerun allowed only if it crashed before any score was written
- Why: spec says "rolling forecasting ... conditionally from t0" and "holdout summary vector" without lengths
- Cost if wrong: holdout scored under a rule the owner did not intend, disclosed and not rerun.

## 2. Owner decisions

The wording is the ledger's own. Two decisions dated 2026-12-13 are recorded in the spec rather
than the ledger, and are quoted from there. "After a result" means the decision was taken after
the owner had seen a result of this stage that bears on it.

| date | decision (as recorded) | after a result? |
|---|---|---|
| 2026-12-13 | Spec §6 Stage 4: "Criterion B covers Z.1-native models only (`M1`, `M2`, `M3`, random walk) [owner, 2026-12-13]." Against M4, "beats the agent model" is decided by Criterion A alone. | No: taken at design time, before any fit |
| 2026-12-13 | Spec §6 Stage 3, test 4: "the `\|t\| ≤ 1.96` allowance for `1953–73` was set after seeing `t = −1.61` for corporate net borrowing in `1953–69`. Strict same-sign consistency across all three eras is reported beside it as a sensitivity check." | Yes: after an exploratory result (t = −1.61) |
| 2026-12-15 | OWNER DECISION 2026-12-15: "Slack is a node" — the slack is a real unmeasured counterpart, not measurement error inside sector J's. Spec updated (ed78dbd). | Yes: after the Stage 0 gate came out no-go (T6). The old gate is kept beside it as gate_v1 (R36) |
| 2026-12-15 | OWNER DECISION [2026-12-15]: "Paired one-SE" — penalty selection uses the one-SE rule with SE taken from each cell's fold-wise loss difference vs the best cell (paired), replacing the unpaired SE that the 1953–63 fold (MSE 1.15) inflated so all 63 cells sat in the band. | Yes: after the Stage 0a-2 result (the unpaired rule selected an empty Darcy fit) |
| 2026-12-15 | OWNER DECISION [2026-12-15]: "Smallest tied penalty" — when cells give the identical real fit, take the smallest penalty. | Yes: after the Stage 0 output had recorded which real terms the rung-1 fit selects (spec §6 Stage 0) |
| 2026-12-15 | OWNER DECISIONS [2026-12-15]: test-3 VARX = "Matched size"; test-3 rule = "Keep the strict rule" (point estimates, CRPS and RMSE, every h, both baselines). | Yes: after T7's first real verdicts (the questions were raised by the T7 review) |
| 2026-12-15 | OWNER DECISION [2026-12-15]: continue to Stage 4 as planned (M1 = gated model, nearly empty; M2 carries the Darcy law). | Yes: after T7's verdicts (no rung passed the gate) |
| 2026-12-15 | OWNER DECISION [2026-12-15]: agent model enters as "8 spatial nodes". | No result of the agent bank existed yet: taken before the bank was built (T8), after T7's verdicts |
| 2026-12-15 | OWNER DECISION [2026-12-15]: "30-year burn-in". | Yes: after the 120-month pilot failed its settling check. See the erratum in section 4: the re-cut table showing that 30 years passes was in view |
| 2026-12-16 | Owner [2026-12-16]: "Run holdout as is" (500-row banks, frozen settings, failed 0b adequacy and one-generation ABC disclosed as limits) and "Yes, run it" (Task 8 drift check on the 200 new bank rows before the holdout, reported as is). | Yes: after the fit-window Stage 4 results (T9). Before any holdout data was read |

One further item was not answered by the owner. The spec's §12 toggles (the sector split and the corporate sub-panel) got no explicit answer; the controller recommended them as an exploratory appendix and the owner raised no objection (R13). Neither was run.

## 3. Ledger lines that carry an OWNER NOTE

- OWNER NOTE: cross-slot winners compare φ flux shares and c flux shares, which are not on a common scale (balanced synthetic world names φ though c planted larger in raw units). Raise in final report.
- Ruling R27: MMD low power (wrong model never outside q95 in T5 synthetic) is a finding, not a bug to tune: report it; Stage 0 power analysis must measure MMD power and the results doc must say if Criterion A's MMD leg is underpowered. OWNER NOTE: raise at the end.
- OWNER NOTE: summaries redefined after first failed run (DMD eig real/|imag|; RMS lag-0 correlation; sd fallback) — disclosed; frozen at Stage 0.
- Ruling R33: M3 (VARX, dozens of coefficients) enters ABC/model comparison as a bank: summaries from simulations at its fitted coefficients with residual-bootstrap parameter draws — same bank path as M4. OWNER NOTE: asymmetry (M1/M2 get ABC posteriors; M3/M4 enter as banks).
- Ruling R34: the "predictive log score" in Criterion A is a Gaussian synthetic likelihood on J summaries (the only form M4 can take); forecast-density scoring for M1–M3 stays in forecast.py (CRPS, Criterion B). OWNER NOTE.
- OWNER NOTE: in-sample posterior predictives use the data twice while M4's bank does not → fit-window Criterion A favours fitted models (documented realism.py:26-27).
- OWNER NOTE: fresh-seed gate P(M3)=0.806 — thin margin; 300-row bank caps ε≈3 (bank models cannot be resolved at the ε where simulators separate) → Stage 0 must size the M4/M3 banks against ε; MMD never flags the wrong model.
- Ruling R43: no further VARX change — under the owner's strict rule every fluid model already fails test 3 against the random walk alone (J RMSE h=2,4, n.s.), so the VARX choice cannot change any verdict; disclose that the frozen grid's smallest VARX (24 params) is ~2× k_fluid and that test 3 is decided by the RW. OWNER NOTE for the write-up. — cost if wrong: write-up nuance only.
- Ruling R47: InputDSA distances and Dirichlet/null p-values listed by the plan for stage4_abc_fit.json are not required for Task 9 — the spec does not name them and the brief's Criterion A list (ABC, MMD, log score) governs; Dirichlet surrogates and the spectral check ran in Stage 3 (T7) — cost if wrong: an extra Stage 4 output to add before the holdout; carried as OWNER NOTE.

The OWNER NOTEs carried into the holdout output are listed in `holdout_design.OWNER_NOTES` and in section 7 of `docs/results/18-fluid-role-discovery.md`.

## 4. Erratum and drift check

- ERRATUM (T8 committed results/discovery/abm_bank_meta.json and abm_bank_pilot.json at 6854ebe/ee2606a): their POST_HOC text "was not seen to pass before it was set" is wrong — the 120-month pilot's data, re-cut in round 1, showed a 30-year burn-in would pass the failing rows (1.16 and 1.37 sd), and the owner chose 360 months with that table in view.
- Drift check (owner request): new rows 5/200 above 1.5 sd (null expects 0.14), worst row 307 -2.44 sd = -2.4% change; first 300 reproduce T8 (9/300, row 119 -21%); |corr with dials| <= 0.19. Committed e417332.
