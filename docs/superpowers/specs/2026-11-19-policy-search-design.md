# Stage 7 design: policy search

Date: 2026-11-19. Status: draft for approval. Parent documents: `docs/foundation.md` (sections 5
and 8), `docs/roadmap.md` (stage 7), and the results of stages 2b, 5 and 6.

Tags: **[decided]** you said it. **[proposal]** my call.

## 1. Intent

The project's original question **[decided]**: which settings make the economy dynamic and
efficient, and what do they cost each other? The answer is a trade-off frontier, not one winning
number (foundation section 8, roadmap stage 7).

## 2. Decisions so far

- **Objectives** **[decided]**: output per head (efficient), employment and mobility over three
  months (dynamic). Inequality, concentration and price volatility are reported for every point
  but not optimised, as the foundation keeps inequality as a state variable.
- **Dials** **[decided]**: the stage 2b policy levers plus the system mix (share of new firms that
  are co-ops or state firms) and the bailout chance. Returns to scale stay fixed at 1: technology
  is not a policy.
- **Co-ops** **[decided]**: two searches, one with co-ops allowed and one without, reported side by
  side, because co-ops' advantages in this model are largely built into their rules.

## 3. Goals, non-goals, anti-goals

**Goals**

1. Which dials matter at all for the three objectives (sensitivity study).
2. The frontier of settings that no other setting beats on all three objectives, in each of the
   two searches.
3. Whether the frontier survives fresh seeds and changed definitions of the objectives.
4. A demonstration that the search machinery recovers a known answer before it is trusted.

**Non-goals**

- A learning or time-varying policy-maker (roadmap: only if the static search suggests it is
  worthwhile).
- Inflation (stage 3, not built).
- Changing any model rule; the search only turns existing dials.

**Anti-goals**

- An objective that hides its own choice: no single score is reported as "the answer".
- A frontier point reported from the seeds it was found on: every frontier point is re-run on
  fresh seeds before it is reported.
- Reading a mechanical advantage as a policy finding (co-ops; labour share without owners).

## 4. The search space **[proposal]** for the ranges

| Dial | Range | Notes |
|---|---|---|
| Income tax rate | 0 to 0.5 | flat part |
| Progressivity | 0 to 0.4 | top rate minus flat rate, above 500 coins a month |
| Wealth tax rate | 0 to 0.02 a month | no exemption |
| Welfare target | all / unemployed | categorical |
| Estate tax rate | 0 to 1 | deaths always on at 1/480 a month |
| Co-op share of new firms | 0 to 1 | only in the search with co-ops |
| State share of new firms | 0 to 0.2 | |
| Bailout chance | 0 to 1 | acts only when state firms exist |

Everything else stays at the stage 6 defaults.

## 5. Measures, fixed before any run

- **Output per head**: goods sold per agent per month, mean over kept months.
- **Employment**: 1 − unemployed share, mean over kept months.
- **Mobility**: 1 − rank correlation of agents' money three months apart, mean over kept months.
- **Reported, not optimised**: Gini and top-1% share of money just before the welfare payout;
  median local Herfindahl index and share of markets above 1,800; price volatility (sd over mean
  of the monthly price); tax take; state and co-op employment shares; money held by firms and the
  treasury.
- **Domination**: a setting dominates another if it is at least as good on all three objectives
  and better on one by more than the larger of the two settings' seed sds (so noise does not
  create false domination).

## 6. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| 1 | Space-filling sample of the dials (Latin hypercube), keep the non-dominated points, refine around them, re-run the frontier on fresh seeds | Simple, transparent, no new dependency, parallel | **Chosen [proposal]** |
| 2 | Evolutionary multi-objective search (NSGA-II style) | Better frontier coverage per run; more code to get right, harder to explain, noisy objectives make selection fragile | Rejected for now |
| 3 | Gradient-based search through a smoothed model | Fast in principle; the model is discrete and noisy, smoothing changes it | Rejected |

## 7. Steps

1. **Known answer.** Use the same sampling and frontier code to find the yard-sale oligarchy
   threshold from stage 1 (oligarch share rises from 0 above ζ/χ = 1): the machinery must locate
   the transition between ratios 1 and 1.25.
2. **Sensitivity.** 200 Latin-hypercube points per search, 3 seeds each, 1,000 agents, 10 markets,
   15 years with 5 discarded. For each objective, the rank correlation and standardised
   regression coefficient of each dial, with seed spread.
3. **Frontier.** The non-dominated points of step 2, then 100 more points sampled near them, and
   the non-dominated set of all.
4. **Fresh seeds.** Every frontier point re-run at full size (2,000 agents, 25 years, 5 new seeds);
   points that lose their place are reported as such.
5. **Changed definitions.** The frontier recomputed with mobility over one and six months, and
   with employment replaced by unemployment duration where available, to see which conclusions
   survive.
6. **Report.** Both frontiers side by side; which dials move along each; what each point costs in
   inequality and concentration; the mechanical caveats.

Runtime estimate **[proposal]**: about 20 minutes per search on 8 workers, plus about 30 minutes
for the fresh-seed re-runs.

## 8. Known limits

- The search sees only what the model contains: no inflation, one good, Wright's firm churn, state
  firms that cannot cover their wages as designed.
- Static settings only; no policy that changes over time.
- A frontier found by sampling can miss narrow regions; refinement reduces but does not remove
  this.
