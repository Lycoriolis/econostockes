# The capital fluid: the owner's model, simulated directly

Date: 2026-12-21. This page was written **before** any run. The idea is the owner's. The equations,
numbers and predictions are Claude's translation of it, open to correction.

## The idea, in the owner's words

> "something like a fluid that moves, then the actors/nodes are actually points of variable
> parameters that have analogy with navier stockes parameters, then by varying these, for example
> depression in one node (maybe equivalent to a well doing company), the capital tends to flow to
> that point, and actually scale up this reasoning" (2026-12-13)

> "simulate companies as some depression/temps raising or wathever, then look at how the capital
> flows, adding money by credit shall be considered as lubricant or some stuff like that, not real
> money" (2026-12-21)

## Translation

| In the fluid | In the economy | Whose choice |
|---|---|---|
| Density `rho` | Capital at a place. The total never changes | owner: capital is the fluid |
| Velocity `u` | Capital on the move | owner |
| Depression `D` of a company | How well it is doing: a dip that pulls capital in | owner |
| Temperature `T` | Agitation around a company: hot capital pushes outwards (`p = rho T`) | owner named heat; this meaning is Claude's |
| Friction `gamma` and viscosity `nu` | What slows capital: paperwork, fear, search, contracts | Claude, from the owner's "viscosity" |
| Credit `l` | A lubricant: divides friction and viscosity by `1 + l`. It adds **no** capital | owner: lubricant, not real money |
| The map | A closed square. Distance = how hard it is to move capital between two companies | Claude |

Real bank lending does create deposits. Here it deliberately does not: that is the owner's assumption.

## Equations

Compressible Navier-Stokes in a closed box, with a friction term:

    d(rho)/dt + div(rho u) = 0
    d(rho u)/dt + div(rho u u) = -grad(rho T) - rho grad(Phi) + div(stress) - gamma rho u
    dT/dt + u . grad T = kappa lap T + (T_target - T) / tau

    Phi = - sum_i D_i exp(-|x - x_i|^2 / 2 s_i^2)      T_target = 1 + sum_i H_i exp(same)
    gamma = gamma0 / (1 + l)       nu = nu0 / (1 + l)

The temperature equation is simplified: it leaves out heating by compression and by friction.
Units are arbitrary. Nothing here is fitted to data, so sizes and times are not dollars and months.

Defaults, fixed before the runs: `gamma0 = 2`, `nu0 = 0.3`, `kappa = 0.1`, `tau = 1`, mean density 1.

## Checks the solver must pass

1. Total capital conserved to rounding error.
2. At rest, one depression gives `rho = C exp(-Phi / T)`, the exact solution.
3. A sound wave travels at the right speed; a shear wave decays at the right rate.
4. Refining the grid does not change the measured results materially.

## Predictions, written before running

- **P1.** Capital flows into a depression and stops when the pile-up balances the pull.
- **P2.** Heat alone pushes capital away; heat on a depression weakens it.
- **P3.** Credit changes how fast capital arrives, not where it ends up.
- **P4.** There is a best amount of credit: too little is slow, too much sloshes, so the settling
  time against credit is U-shaped.
- **P5.** With many companies whose fortunes keep changing, the share of capital in the wrong place
  first falls with credit, then stops falling or rises, while agitation keeps growing.
- **P6.** Removing credit suddenly raises the share of misplaced capital.
- **P7.** When a company fails, its neighbours feel a bigger swing with more credit.

P3 follows from the equations when depressions are fixed (friction vanishes at rest), and P4 is what
any damped oscillator does. They are consequences of the owner's assumptions, not discoveries about
real economies. A prediction that fails gets reported as failed; the defaults do not get changed to
rescue it.

## Results (2026-12-21)

Every number is in `results/fluid/summary.json`, written by `experiments/fluid/export_blog.py`.

| Prediction | Result | Holds? |
|---|---|---|
| P1 | one company, depth 1.5: +91% capital around it, then it stops | yes |
| P2 | heat alone: -33%; equal heat on a depression leaves +4% | yes |
| P3 | same final level at credit 0, 3 and 30; at time 4, 63%, 102% and 134% of it has arrived | yes |
| P4 | settling time 16.7 without credit, 4.0 at credit 2, 154 at credit 100. The best credit is 1, 2 and 5 at friction 1, 2 and 4 | yes |
| P5 | 120 companies, 5 seeds: misplaced capital 4.3% at credit 0, 3.9% at 1, 8.9% at 100; agitation x6.6 | yes |
| P6 | credit withdrawn at time 40, 8 seeds: misplaced capital 4.2% against 5.4% with credit kept (difference -1.12 points, SE 0.06) | **no, the opposite** |
| P7 | neighbours of a failed company peak at +14%, +20% and +24% at credit 0, 3 and 30, and dip to -14% at 30 | yes |

P6 started from credit 10, already past the best amount, so removing it mostly stopped the
sloshing. The model has no bills and no bankruptcy, so it cannot show the usual harm of a crunch.

Checks: capital conserved to 1e-14; the physics tests in `rust/capitalfluid/tests/physics.rs` pass
(8 tests after the 2026-12-24 upgrade from HLL to HLLC + non-isothermal hydrostatic pressure
reconstruction); settling times agree within 0.1 at 48, 72 and 96 cells a side.

### Against the agent economy

These comparisons were **not** in the predictions; they were added after the runs above.

- **A gap let go.** A money pattern of size 0.3 on the 6 x 6 agent grid (10 seeds, shoppers blind to
  price) and a 30% slope in the fluid. The fluid's clock is stretched once so that the no-credit run
  halves at the same month (4.1). Over 24 months the no-credit fluid stays within 12.3 points of the
  agents (rms 6.7). The credit-30 run swings to -70%; the agents never go below -4%. A smooth decay
  is a common shape, so this does not single out a fluid.
- **One well-doing market.** Productivity +40% in one of 36 markets from month 1 (12 seeds). It held
  9.2% above average before the boost and 10.6% on average over months 13 to 60, with a standard
  error of about 6 points a month. **No clear pull.** There is no paired run without the boost.

## Rerun

    cd rust/capitalfluid && cargo test --release && cargo build --release
    # experiments: one, sweep, grid, economy, crunch, failure, release
    target/release/capitalfluid <experiment> ../../results/fluid/<experiment>.json
    cd ../.. && uv run python -m experiments.transport.export_depression --seeds 12 --months 60 \
        --out results/fluid/agents_one_market.json
    uv run python -m experiments.fluid.export_blog --blog ../Lycoriolis.github.io

`agents_release.json` is the wave amplitude of the fresh runs recorded by
`experiments/transport/export_replay.py`.
