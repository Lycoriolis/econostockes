# Company reactions: system design (draft, 2026-12-21)

Status: **approved by the owner ("Build it", 2026-12-21).** The built version and its predictions
are in the section "Built version".

**Fire was dropped on 2026-12-24** (*owner*: "Drop fire"). Compared with real booms and crashes it did worse than
the same economy without it (`docs/real-life-booms.md`). Every result below that involves fires, hype or heat is
kept as a record of a model that failed that comparison. What replaced it is in `docs/growing-companies.md`.

The owner asked for "system design, research on how possibly can trigger overheating or other
reactions [...] inspired from navier stockes parameters equation". The physics below is standard.
Every economic reading is Claude's proposal unless it is marked *owner*.

## The gap

In `docs/capital-fluid-model.md` a company's depression and heat are set from outside. Capital
arrives and nothing happens to the company. The temperature equation also leaves out compression and
friction heating, and it has no reaction. So nothing can overheat by itself.

## What the full equations offer

    mass       d(rho)/dt + div(rho u) = births - failures
    momentum   rho Du/Dt = - grad(rho T) - rho grad(Phi) + div(stress) - gamma rho u
    energy     rho DT/Dt = - p div u + friction heat + div(kappa grad T) - cooling + REACTION
                            (1)        (2)             (3)                  (4)       (5)

| Term or parameter | Reaction in a fluid | What triggers it | Economic reading | Evidence |
|---|---|---|---|---|
| (1) Compression, `-p div u` | squeezed fluid warms | capital arriving fast | a crowded rush raises tension | none found; only a brief warm-up in the sketch |
| (2) Friction heat, `gamma u^2` | fast flow through a rough pipe warms | high speed | *owner*: "money flowing too fast giving volatility" | our US sector data showed no heating by friction (`docs/fluid-definitions.md`) |
| (3) Conduction `kappa` | heat reaches the neighbours | a hot neighbour, strong links | contagion | debt and weak banks spread trouble between European firms [1] |
| (4) Cooling | heat leaves | time, slack | repaying debt, reserves, supervision | - |
| (5) Reaction | **ignition**: hot burns faster, which makes it hotter | fuel and temperature pass a threshold | speculation and borrowing that feed on themselves | crisis odds about 40% within three years after fast credit and price growth, about 7% in normal times [2]; credit growth predicts crises over 1870-2008 [3] |
| Viscosity `nu(T)` | fluid thickens or thins with heat | temperature | fear freezes trading | small losses can make liquidity vanish suddenly [4] |
| Depth `Phi(rho)` | self-attraction, collapse to a point | mass above a critical value | success attracts more capital: giants | the mechanism is exact in biology: Keller-Segel, critical mass 8 pi [5] |
| Mach number `u / c` | shock wave | flow faster than pressure can warn | a sudden repricing | not researched yet |
| Reynolds number | turbulence | high speed, low viscosity | chaotic markets | **claimed, then refuted** for currency prices (`docs/reports/Fluid economy mapping data and alarms.md`) |

Combustion has been tried on bursty stock prices [6]. The search found no earlier model with
companies as reacting depressions in a Navier-Stokes fluid. That is one search, not proof of novelty.

## Screening: which ones really overheat?

`experiments/fluid/reaction_sketch.py`: one company, no space, nothing fitted, one reaction at a
time. It screens ideas; it is not evidence about economies. Numbers: `results/fluid/reactions.json`.

| Reaction | Peak temperature (outside = 1) | What happens |
|---|---|---|
| none | 1.00 | calm |
| compression | 1.17 | brief warm-up, then calm |
| friction | 1.14 | brief warm-up, then calm |
| crowding (heat above a capacity) | 1.30 | settles warm, with less capital: a brake, not a crisis |
| self-feeding, endless fuel | runs away | burns for ever, capital leaves and never returns |
| **self-feeding, fuel that builds back at a steady rate** | 4.5 | **boom and bust, again and again** |

- **Three states.** Slow fuel is calm, medium fuel gives booms and busts, fast fuel stays hot.
  Halving the time step gives the same number of fires.
- **The self-feeding has to be strong.** Below a sensitivity of about 6 there are no cycles at any
  fuel rate tried. Chemical reactors oscillate for the same reason [7].
- **Calm is when the danger builds.** Fuel grows while temperature is near 1. Economists describe the
  same thing as the volatility paradox: quiet times encourage leverage [8].
- **Heat can spread.** A company that is calm alone catches fire with its neighbour when the link is
  strong (0.5), and not when it is weaker (0.05, 0.2).
- **Fear traps capital.** When heat thickens the fluid, the least capital left in a burning company
  goes from 0.70 to 1.52: it cannot get out.
- **Success feeding success** has a tipping point. Rest level `m = exp(D + a (m - 1))` has no
  solution above `a = 0.159` for `D = 1`: capital piles up without limit.

## Proposed core: two fluids

*Owner*, 2026-12-21: "credit shall have different properties than normal money in the circuit, it's
like a whole different fluid". So the model carries two fluids in the same space, each with its own
density and speed, joined by drag. Engineers do this for gas and liquid sharing a pipe [9].

| Property | Money | Credit | Whose choice |
|---|---|---|---|
| Amount | never created or destroyed | poured in by lending, drained by repayment | *owner*: "not real money"; the flows are Claude's |
| Thickness | thick, slowed by friction | thin | *owner*: lubricant |
| Effect on the other | - | lowers money's friction where it is present | *owner*: lubricant |
| Counts in the flow | yes | yes, "it is volume that moves" | *owner* |
| Counts as real money | yes | no, "not the same as real money" | *owner* |
| Makes a company richer | yes | no, "only helps money move" | *owner* |
| Makes heat | yes, when it rushes in | no | Claude, following from the row above |
| Above a critical temperature | still money | lending stops, the oil is gone | Claude |

    money    d(rho)/dt + div(rho u) = 0
             rho Du/Dt = - grad(rho T) - rho grad(Phi) - gamma rho u / (1 + c)
             + drag * rho * c * (v - u)          (and the opposite push on credit)
    credit   dc/dt + div(c v) = lending(T) - c / repayment time
    hype     dh/dt = (volume rushing in) - h / fade time - burn        burn = k h exp(E (1 - 1/T))
    heat     DT/Dt = ... + q burn - cooling + conduction   (volumetric heat capacity = 1, matching v1)

The simulator today uses one credit number for the whole economy at a time. Here credit is
a substance: it has a place, it moves, it can run out in one spot and not in another.

**The closest real fluid is superfluid helium.** It is described as two mixed fluids, one viscous and
one with no viscosity, and the frictionless part disappears above a critical temperature [10]. The
economic counterpart is a lending freeze: new loans to large US borrowers fell 47% in the last
quarter of 2008 [11].

**Debt and hype, both.** The owner answered "both?" to "what is the fuel", then said credit "only
helps money move". Read together: **hype is the fuel, and credit is what lets money rush in fast enough
to make a lot of it.** Hype fades by itself, so slow money never piles up enough to burn. This also
keeps the owner's older idea, "money flowing too fast". In 140 years of data from 17 countries, bubbles
fed by credit were followed by deeper recessions and slower recoveries [12].

An earlier draft let credit itself burn. The owner's answer rules that out.

### What the sketch shows

`experiments/fluid/oil_only_sketch.py`: one company, no space, nothing fitted. The company gets good
news and money comes. Credit does nothing except speed money up. It has **no** space, no speed of its
own for credit, and no neighbours. Numbers: `results/fluid/oil_only.json`.

- **Credit alone decides whether the same good news ends in a fire.** Peak temperature 1.38 at credit
  1 and 2.09 at credit 2 (2.78 at 4, 3.29 at 8). Half the time step gives the same picture.
- **Faster in, faster out.** At credit 4 money rises from 2.72 to 3.56, then falls to 1.61, below where
  it started. At credit 1 it never falls below its start, and 20 time units after the news it holds
  more (4.13 against 3.63).
- **It depends on the hype.** If money rushing in makes half as much hype or less, no credit up to 16
  starts a fire. If it makes twice as much, every credit level does, zero included. Small news (0.1,
  0.25) never starts one either. The interesting range is in between, and nothing yet says where a
  real economy sits.
- **No endless cycles.** One piece of news gives one fire. Repeated crises need repeated news, or
  neighbours that set each other off.
- **A lending freeze traps money.** Pulling credit out when the company is hot makes the fall much
  smaller (least money 2.49 instead of 1.61 at credit 4): without oil, money cannot flee. In a full
  economy the same freeze should also stop money reaching healthy companies. Not tested.

| Event | Trigger |
|---|---|
| Overheating | good news, and enough credit for money to rush in faster than hype fades |
| Flight of capital | hot money expands and leaves (already in the model) |
| Lending freeze | temperature above the critical value |
| Failure | too hot for too long, or too little money left: the dip disappears |
| Contagion | heat conducted to neighbours, plus the wave of escaping money |
| Recovery | hype is burnt, the company cools, lending restarts, money returns |

Left out of the first version: turbulence, shocks and self-attraction. Each would be added alone
later, so its effect can be seen.

## Alternatives

1. **Two fluids, credit as pure oil, hype as fuel (recommended).** Follows the owner's answers. Fires
   come from good news meeting too much credit.
2. **Crowding only.** Heat above a carrying capacity. Simpler and close to the owner's *portance*,
   but it calms the economy and gives no crisis.
3. **Self-attraction.** Success deepens the dip. Good for giants, but it runs away and needs another
   mechanism to stop it.

## How it could fail

Predictions to write down before building, each able to fail:

- With 120 companies, fires come in clusters rather than independently.
- With the same news, more credit gives more fires.
- Credit piling up in one place warns of a crisis earlier than temperature does.
- The sizes of crises are uneven: many small, few large.

## Built version: choices and predictions, written before the first run

Code: `rust/capitalfluid/src/react.rs`. Everything in this table is Claude's choice and was fixed
before running. Reaction numbers are those of the one-company sketch, not tuned again.

| Piece | Rule | Values |
|---|---|---|
| Credit | a volume with its own density and speed, in the same units as money; same pull, same temperature; ten times thinner than money | friction 0.2, viscosity 0.03 |
| Push between the two | equal and opposite, so the flow as a whole gains nothing from it | 1 x money x credit x speed difference |
| Lending | the same everywhere; repaid over a fixed time; `credit` = average level without a freeze | repayment time 10 |
| Oil | friction and viscosity of money divided by `1 + local credit` | - |
| Hype | one number per company; grows when the volume around it rises, money and credit together; fades | 1 per unit of volume, fade time 2 |
| Burn | `0.05 h exp(12 (1 - 1/T))`, each unit of hype heats the company by 4 | cooling time 1, conduction 0.1 |
| Fire | the company's temperature rises above 1.5 | - |
| Lending freeze | above 1.5 lending stops and credit is called back | call time 1 |
| Failure | its **real money** falls below half its own average of the last 10 time units: the dip disappears | - |
| Birth | 10 time units after a failure, a new dip of depth 0 in an empty, calm place | - |
| News | each company gets a new fortune at random moments, on average every 10 time units; same mean (0.8) and spread (0.4) as before, but sudden | - |

Changed before the first run, on the owner's correction: "it is volume that moves, so it counts in the
flow, it just is not the same as real money" (2026-12-21). An earlier line here had credit weightless.
Total flow counts both fluids; wealth, failure and misplaced capital count real money only.

Heating by compression and by friction is still left out: alone, both only gave a brief warm-up.

- **R1.** One company, one piece of good news (+0.5): no fire at low credit, fire above some credit.
- **R2.** Where there is a fire at high credit, money ends its fall below where it started.
- **R3.** With 120 companies and the same news, more credit gives more fires.
- **R4.** Fires cluster: a company is more likely to catch fire just after a near neighbour than chance
  says.
- **R5.** Credit around a company warns of its fire earlier than its temperature does.
- **R6.** Crises are uneven: many small, few large.
- **R7.** The lending freeze reduces failures of burning companies but leaves more money in the wrong
  place across the economy.

If the default hype gives no fires, that is reported, and the hype sweep shows where they begin.

## Results (2026-12-22)

Runs: `rust/capitalfluid/src/bin/react.rs`. Tests: `experiments/fluid/react_report.py`, whose rules were
written before the 120-company results were read. Numbers: `results/fluid/react/summary.json`. Five
economies per credit level, 120 companies, 120 time units, the first 20 ignored. No default was changed.

| Credit | Fires | Companies on fire at once* | Failures | Money in the wrong place |
|---|---|---|---|---|
| 0 | 0 | 0% | 0 | 3.7% |
| 0.5 | 39 | 1% | 0.2 | 3.8% |
| 1 | 235 | 8% | 1.8 | 5.1% |
| 2 | 459 | 25% | 5.8 | 6.4% |
| 4 | 444 | 42% | 10 | 7.8% |
| 8 | 335 | 57% | 16 | 12.2% |
| 16 | 232 | 70% | 80 | 21.9% |

*Added after reading the results, because a company that never cools counts as one fire.

| Prediction | Result | Holds? |
|---|---|---|
| R1 | the same news gives no fire at credit 1 and a fire at credit 2; more hype lowers the threshold | yes |
| R2 | at credit 4 money falls from 1.98 to 0.47; true for every fire set off by the news | yes |
| R3 | fires rise up to credit 2, then fall, because companies stop cooling between fires | **partly** |
| R4 | linked fires are 1.6 to 4.2 times what chance gives, at every credit level | yes |
| R5 | two time units ahead, credit does not warn at credit 0.5 to 2 (0.32 to 0.45, where 0.5 is a coin toss), barely at 4 (0.58), better at 8 and 16 (0.67, 0.73) | **mostly no** |
| R6 | at credit 1 and 2 the largest crisis has 18 and 23 fires (chance: 9 and 13) and half the fires that start a group stay alone; from credit 8 no different from chance | partly |
| R7 | without the freeze 96% to 98% of companies burn for ever, and 5 to 6 points **more** money is misplaced | **no, the opposite** |

- **The lending freeze is what puts fires out.** It turns one endless blaze into separate fires. It also
  brings failures (there are almost none without it), because money then leaves and comes back.
- **R5 matters for the predictive-maintenance aim.** The best early sign found is not credit. At credit 8
  and 16 the companies about to burn are the cold ones that hold little money (temperature 0.24 and
  0.16, so reversed 0.76 and 0.84). That was seen afterwards and needs its own test.
- **Lending drags real money along.** Credit is poured in evenly and streams to good companies, so even
  a calm company holds more real money than its pull alone would keep (1.98 against 1.68 at credit 4).
  This comes from the lending rule, which is Claude's choice.
- **At extreme settings companies ignite without news** (6 of 42 one-company runs, all at credit 4 or
  more with hype 2 or more). At the default hype this never happens.

Checks: real money conserved to 1e-14; 11 physics tests pass; the one-company results agree at 48, 72
and 96 cells a side. The 120-company map uses the coarsest of these cell sizes and was not refined.
Nothing is fitted to data, so "credit 2" is not a real-world amount.

    cd rust/capitalfluid && cargo test --release && cargo build --release && cd ../..
    # one-company: grid, control, refine; per seed 0-4: economy, freeze; seed 0: hype
    rust/capitalfluid/target/release/react economy results/fluid/react/economy_0.json 0
    uv run python -m experiments.fluid.react_report

## Looking for the warning sign: rules, written before the runs (2026-12-22)

- **Question.** Among companies that are not on fire now, which will catch fire between 2 and 5 time
  units from now? Looked at every 2 time units, from t = 20, at credit 1, 2, 4 and 8.
- **Readings.** Money, credit, temperature, hype, depth (how well it is doing), the temperature of
  neighbours within 2.5, the *gap* (money its pull should hold minus what it holds), and the change in
  money and in credit over the last 2 time units.
- **Choosing.** Seeds 0 to 4 only: the best single reading, one direction for all credit levels, and one
  combined score (logistic regression, the same weights at every credit level).
- **Testing.** Once, on seeds 5 to 9, never used before.
- **Judged by** the chance that a company about to burn scores higher than one that is not (0.5 = coin
  toss), and by how many fires are caught when watching the 10% with the highest score.
- **Useful means** at least 0.70 and at least twice the fires a random 10% would catch, at every credit
  level. Anything less is reported as not good enough.
- News is random and cannot be foreseen, so no sign can be perfect.

### Outcome: no sign says which company burns next

Script: `experiments/fluid/warning_sign.py`. Numbers: `warning_tested.json`, `triggers.json`.
Chosen on seeds 0 to 4: low depth (the companies doing worst), and a combined score. Tested once on
seeds 5 to 9. The bar was 0.70 and 20% caught, at every credit level.

| Credit | Low depth | Combined | Fires caught watching the top 10% (combined) |
|---|---|---|---|
| 1 | 0.62 | 0.65 | 20% |
| 2 | 0.59 | 0.61 | 16% |
| 4 | 0.57 | 0.58 | 13% |
| 8 | 0.55 | 0.55 | 12% |

**Not good enough.** The earlier clue (cold companies with little money) also vanished once companies
still cooling from a fire were left out: temperature scores 0.49 to 0.56.

**Why** (looked at after the test failed, same on both sets of seeds): 54% to 65% of fires start within
2 time units of good news, against about 11% of random moments. The news is random in this model, so a
sign two units ahead has little to find. This follows from Claude's rule for news, and says nothing
about whether real crises can be foreseen.

**What can be measured is how dry the forest is.** When a calm company gets big good news (depth up by
more than 0.3), it burns within 3 time units in 0% of cases without credit, then 44%, 79%, 92% and 95%
at credit 1, 2, 4 and 8 (new seeds). At a given credit level the size of the news tells which ones
burn (0.82 to 0.85). So the danger can be known in advance, but not the date or the name.

## Preventing fires: rules, written before the runs (2026-12-22)

- **Prevention** (Claude's rule, approved by the owner with "Test prevention"): when a company's hype
  passes a level, lending stops around it and credit there is called back, before any fire. The existing
  freeze on burning companies stays.
- **Settings tried:** hype level 0.1, 0.2 or 0.4; call time 1 (as in the freeze) or 0.25.
- **Fair opponent:** the same economy without prevention but with less credit everywhere, matched to the
  same average credit actually present (interpolated between runs at credit 0, 0.5, 1, 2 and 4).
- **Measured:** the average share of companies on fire; the money *delivered* (how much a calm company
  gains in the 2 time units after big good news, depth up by more than 0.3); misplaced money; failures.
- **Choosing:** seeds 0 and 1, credit 2 and 4 together: the setting with the lowest share on fire among
  those delivering at least as much as the fair opponent; if none does, the one that delivers most.
- **Testing:** once, on seeds 10 to 14, never used before.
- **Prevention works if**, at credit 2 and at credit 4, it at least halves the share on fire of the fair
  opponent and delivers no less money.

Changed after the one-company check and before any economy was run: called-back credit leaves a hole,
new credit streams into it and drags real money along, so a protected company can end with far more
than its pull should hold (9.8 against about 2.2 at credit 8). *Delivered* therefore stops counting at
what the pull should hold, and prevention must also **leave no more money misplaced** than the fair
opponent. The choice among settings uses the same three measures.

### Outcome: works at moderate credit, not enough at high credit

Script: `experiments/fluid/prevention.py`. Numbers: `results/fluid/react/prevention_tested.json`.
Chosen on seeds 0 and 1: act at hype 0.2, call time 1. Tested once on seeds 10 to 14. The fair opponent
has less credit everywhere and the same average credit.

| | Companies on fire | Money delivered in 2 time units | Misplaced | Failures |
|---|---|---|---|---|
| **Credit 2**, prevention | **7%** | **0.23** | 5.5% | 0.6 |
| fair opponent | 25% | -0.07 | 6.4% | 4.9 |
| **Credit 4**, prevention | 35% | 0.17 | 6.8% | 0 |
| fair opponent | 42% | -0.06 | 8.0% | 9.2 |
| No credit at all | 0% | 0.20 | 3.8% | 0 |

- **By the rule written beforehand, prevention does not pass**: it had to halve the fires at both levels.
  It does at credit 2 (from 25% to 7%) and not at credit 4 (42% to 35%). Delivery and misplaced money
  pass at both.
- **Acting earlier stops nearly all fires** (hype 0.1: 0% to 1% on fire, seeds 0 and 1), but protected
  companies overfill and more money ends up misplaced than in the fair opponent, so it was not chosen.
- **Credit earns little in this model.** With no credit nothing burns, less money is misplaced, and
  delivery is 0.20. Credit 2 with prevention delivers 0.23, about 13% more. Without prevention, credit
  makes delivery worse, because the money flees. A model where credit is mostly harm may be missing
  something that makes credit worth having: here nothing is lost while good companies wait for money.

## Giving credit a job: chances that do not wait (rules written before the runs, 2026-12-22)

The article names this as the next step. The owner asked to "keep refining further"; **the rule and every
number below are Claude's proposal**, still to be confirmed by the owner.

- **The gap.** Until now a good company could wait for money for ever and lose nothing.
- **The rule.** Good news is an offer. The dip deepens at once (the promise attracts money), but the
  company keeps its new depth only if enough money comes before the chance closes. If not, the dip goes
  back to what it was.
- **Enough** means half of the money still missing when the news came, compared with what the new pull
  should hold. A company that already has enough seizes its chance at once.
- **News during an open chance** replaces it. That chance counts as neither seized nor missed. A company
  that fails during its chance has missed it.
- **How long a chance lasts:** 1, 1.5 or 3 time units. Chosen after a look at saved runs (seeds 0 and 1),
  where chances did not exist but the arrival of money could be timed:

| Credit | Half the money came within 1 | within 1.5 | within 3 |
|---|---|---|---|
| 0 | 10% | 36% | 83% |
| 0.5 | 18% | 61% | 87% |
| 1 | 29% | 67% | 74% |
| 2 | 30% | 45% | 53% |
| 4 | 21% | 27% | 45% |

- **Output** (new measure): for each living company, its depth without any open offer, times the money it
  holds, counting no more than its pull should hold; summed over companies. Idle money makes nothing,
  and money that flees a fire makes nothing.
- **Runs:** credit 0, 0.5, 1, 2 and 4, and prevention (hype 0.2, call time 1, unchanged) at credit 2 and 4.
- **Choosing:** seeds 0 and 1 give the best credit level for each length of chance. **Testing:** once, on
  seeds 15 to 19, never used before. The first 20 time units are ignored.

Predictions. The table above was already known, so C1 and C2 are weak tests; C3 to C5 are real ones.

- **C1.** With chances of 1.5, the best credit level is 0.5 or 1, and at least 15 points more of the big
  chances (depth up by more than 0.3) are seized than without credit.
- **C2.** With chances of 3, credit adds less than 10 points at any level.
- **C3.** With chances of 1 and 1.5, the chosen credit gives at least 5% more output than no credit, fires
  included, on every test seed.
- **C4.** At credit 4 output is below that of no credit for every length of chance.
- **C5.** Prevention at credit 2 gives more output than the best credit level without prevention, for
  chances of 1 and 1.5.

### Outcome: a little credit pays, when chances are short

Script: `experiments/fluid/chances.py`. Numbers: `results/fluid/react/chances_tested.json`. Best credit for
output, chosen on seeds 0 and 1: 1 for chances of 1, 0.5 for chances of 1.5, none for chances of 3. Tested
once on seeds 15 to 19.

| Chance lasts | Credit | Big chances seized | Output | Companies on fire |
|---|---|---|---|---|
| 1 | 0 | 4% | 0.42 | 0% |
| | **1** | 33% | **0.64** | 12% |
| | 2 | 22% | 0.55 | 30% |
| | 4 | 16% | 0.50 | 47% |
| | 2, prevention | 41% | **0.72** | 9% |
| 1.5 | 0 | 37% | 0.68 | 0% |
| | **0.5** | 74% | **0.87** | 1% |
| | 2 | 33% | 0.62 | 27% |
| | 4 | 26% | 0.59 | 45% |
| | 2, prevention | 72% | 0.86 | 8% |
| 3 | **0** | 92% | **0.93** | 0% |
| | 0.5 | 90% | 0.93 | 1% |
| | 2 | 52% | 0.71 | 26% |
| | 4 | 53% | 0.74 | 45% |

| Prediction | Result | Holds? |
|---|---|---|
| C1 | best credit 0.5, 38 points more big chances seized | yes |
| C2 | with chances of 3, credit never adds: from -2 to -40 points | yes |
| C3 | 53% more output (44% to 60% by seed) for chances of 1, 28% (26% to 30%) for 1.5 | yes |
| C4 | credit 4 loses 14% and 21% for chances of 1.5 and 3, but **gains 20%** for chances of 1 | **no** |
| C5 | prevention at credit 2 beats the best plain credit by 12% for chances of 1, but not for 1.5 (-1%, seeds on both sides) | **no** |

- **Credit now has a job: beating the clock.** The shorter the chance, the more credit is worth having, and
  the more fire is worth accepting for it (1% of companies burning at 1.5, 12% at 1). When companies can
  wait, the best amount of credit is none.
- **The sweet spot is back**, at the scale of a whole economy. It had vanished when nothing was lost by
  waiting.
- **Prevention lets an economy carry more credit.** At credit 2 it gives 30%, 38% and 26% more output than
  the same credit without it. Against the *best* amount of plain credit it wins only when chances are very
  short.
- **How much of this is built in?** The rule makes slow money costly, so some gain from credit was to be
  expected. That it stops at a small amount was not built in: it comes from the fires.
- **Not tested:** other values of *enough*, other lengths, other spreads of news, a finer grid. How long real
  chances last, compared with how fast real money moves, is unknown.
- With chances of 3 and no credit, one fire appeared in one of the five economies.

Checks: with the rule off, the recorded map comes out byte for byte the same; money is conserved to 1e-14;
14 physics tests pass.

    # per seed: 0 and 1 to choose, 15 to 19 to test
    rust/capitalfluid/target/release/react chance results/fluid/react/chance_0.json 0
    uv run python -m experiments.fluid.chances choose
    uv run python -m experiments.fluid.chances test

## Technical audit, PDE fixes, and controlled ablations (2026-12-24)

Post-hoc technical review of `rust/capitalfluid/` and `experiments/fluid/` (original pre-registered
runs above left untouched). Summary JSON: `results/fluid/react/audit_summary.json`, generated by
`uv run python -m experiments.fluid.audit_report`.

### Solver fixes implemented and verified (18/18 Rust physics tests pass)

1. **HLLC + non-isothermal hydrostatic pressure reconstruction (`src/lib.rs`):** Replaced HLL with
   HLLC (preserving stationary contacts `u = 0, rho*T = const` to `< 1e-11` instead of diffusing
   them at acoustic speed) and switched hydrostatic reconstruction to pressure `p = rho*T` with
   midpoint face temperature `0.5*(T_l + T_q)`, giving verified 2nd-order hydrostatic accuracy under
   combined `(Phi(x), T(x))` gradients (`tests/physics.rs`).
2. **Strang splitting and interior/ghost hygiene (`src/react.rs`):** Wrapped fluid transport with
   symmetric `push + lend` half-steps, mirrored `money.temp` and `c.rho` before coupling and
   credit transport, restricted `push` and `lend` to interior cells, guarded `hot.max(1e-6)`, and
   kept `react()` once per balanced step so rectified `(volume - f.volume).max(0)` does not turn
   mid-step split offsets into spurious hype.
3. **Equation documentation alignment:** Both v1 and v2 integrate `DT/Dt = kappa lap T + (T_target - T)/tau + q*burn`
   (volumetric heat capacity = 1, omitting `1/rho`) and interphase drag `drag * rho * c * (v - u)`.
   The equations in "Proposed core" above are corrected to match the code.

### Controlled ablations and verification results

**1. Fixed PDE numerics vs. saved Dec 21 runs (seed 0, 120 firms, `n = 115`):**
`share_on_fire` matches within ~1 point (`0.0% / 6.4% / 22.0% / 38.6%` vs. `0.0% / 6.6% / 22.7% / 39.8%`
at credit `0, 1, 2, 4`) and `misplaced` within `0.04` points (`3.31% / 4.64% / 6.25% / 7.62%` vs.
`3.31% / 4.67% / 6.26% / 7.58%`).

**2. 120-company 1.5x grid refinement (seed 0, credit 2, `n = 115` vs. `n = 172`):**

| Grid `n` (`dx`) | Fires | On fire | Misplaced | Failures | Cluster ratio (`p`) | Largest crisis |
|---|---:|---:|---:|---:|---:|---:|
| `115` (`0.209`) | `407` | `21.99%` | `6.25%` | `3` | `2.41x` (`0.0033`) | `17` |
| `172` (`0.140`) | `406` | `21.67%` | `6.23%` | `4` | `2.55x` (`0.0033`) | `16` |

Closes the earlier "120-company map was not refined" gap cleanly.

**3. Uniform-lending money pump (`equilibrium_lending` switch):**
Under flat lending (`tgt = r.credit`), a calm economy (`news = 0`) develops a steady-state inward
credit current that drags real money above Boltzmann equilibrium (`M0 = 1.676` at credit `0` ->
`1.976` at credit `4` -> `2.249` at credit `8` -> `2.638` and still rising to `2.906` at credit
`16`). Targeting the Boltzmann profile `c_eq ∝ exp(-Phi)` (same global average `r.credit`) keeps
calm money exact (`1.6756` across credit `0..16`, `maxT = 1.0000`). On the 120-company economy
(seed 0), equilibrium lending leaves fire rates essentially unchanged (`7.1% / 22.5% / 39.4%` at
credit `1, 2, 4`), while on one company at credit `4`, `money` starts at `1.676` and ends at
`1.988` (`+18.7%` vs. `+32.3%` without credit — clarifying that Figure 4's `+4%` came from
normalizing by the drag-inflated `1.976` baseline). Transient post-fire drag pumping still lifts
final money at extreme credit (`3.13` at credit `8`, `5.97` at credit `16`) as surrounding credit
refills the post-freeze vacuum.

**4. Credit as fuel vs. pure lubricant (`money_only_hype` switch):**
In the built rules (`volume = f.money + f.credit`), credit volume supplies `64.2%` of accumulated
hype before ignition at credit `2` and `75.7%` at credit `4`. Setting `money_only_hype = true`
(with `equilibrium_lending = true`):
- **Single company (`+0.5` news):** at `hype = 1` and `hype = 2`, **zero fires** occur up to
  credit `16` (`maxT = 1.053` and `1.313`). At `hype = 4`, even credit `0` ignites (`maxT = 1.882`
  at credit `0`, rising to `4.228` at credit `16`).
- **120-company economy (seed 0, `hype = 1`):** fires collapse by `98–99.9%` (`1` fire / `0.01%` on
  fire at credit `2`, `15` fires / `0.56%` at credit `4`), and misplaced capital drops to `3.03%` at
  credit `2` (beating `3.31%` at credit `0`). At `hype = 4`, pure lubrication does amplify fires
  (`23.9%` on fire at credit `0` -> `66.2%` at credit `2` -> `72.1%` at credit `4`).
- **Conclusion:** At the built defaults (`hype = 1`), fires are primarily driven by credit volume
  feeding hype directly, not solely by credit lubricating real money.

**5. Zero-kernel-overlap contagion (`size = 0.32`, `apart = 2.0`, `n = 192`, `L = 32`):**
In the original geometry (`size = 0.6`, `apart = 1.4`), each firm's `3*size = 1.8` heating kernel
overlaps neighbors (`0.506` Gaussian weight at the midpoint), bypassing PDE conduction. With
strictly zero shared grid cells (`2 * 3 * 0.32 = 1.92 < 2.0`, neighbors in `[2.0, 2.5]` still
tested under `NEAR = 2.5`), spatial fire clustering survives at moderate credit (`1.85x`,
`p = 0.050` at credit `1`; `1.63x` flat / `1.60x` eq-lending, `p = 0.0033` at credit `2`), and
weakens at credit `4` (`1.37x`, `p = 0.0066` flat; `1.18x`, `p = 0.076` eq-lending). Real PDE
contagion is present, but kernel overlap inflated the original `1.6–4.2x` clustering strength.

**6. Prevention interpolation clamp (`experiments/fluid/prevention.py audit`):**
In the Dec 22 run, `credit = 4` with prevention held slightly more average credit (`1.888`) than
unprevented `credit = 4` (`1.843`), so `np.interp` silently clamped at the right edge of `less`
(`[0, 0.5, 1, 2, 4]`). Adding `credit = 6, 8` on the exact same test seeds (`10..14`,
`audit_less_high_*.json`, `clamped_seeds = 0`) shifts the Credit 4 fair opponent from `41.9%` to
`42.7%` on fire (`misplaced`: `7.96%` -> `8.13%`, `failures`: `9.20` -> `9.46`). Prevention
(`35.0%` on fire) still fails the halving bar (`halves_fire: false`).

    # Rerun audit checks
    rust/capitalfluid/target/release/react audit_one results/fluid/react/audit_one.json
    rust/capitalfluid/target/release/react audit_economy results/fluid/react/audit_economy_0.json 0
    rust/capitalfluid/target/release/react audit_refine results/fluid/react/audit_refine_0.json 0
    rust/capitalfluid/target/release/react audit_no_overlap results/fluid/react/audit_no_overlap_0.json 0
    for s in 10 11 12 13 14; do
        rust/capitalfluid/target/release/react audit_less_high results/fluid/react/audit_less_high_${s}.json $s
    done
    uv run python -m experiments.fluid.prevention audit
    uv run python -m experiments.fluid.audit_report

## Credit as pure oil (rules written before the runs, 2026-12-24)

**Owner's decision, 2026-12-24:** asked what creates hype when it rushes into a company, the owner chose
**"Only real money"**. Until now credit's own volume also made hype: that was Claude's reading of "it is
volume that moves, so it counts in the flow", and the audit above shows it caused most of the fires.
"A little credit pays, when chances are short" rests on those fires, so it is tested again.

- **Hype:** only real money rushing in (`money_only_hype`).
- **Lending** *(Claude's choice)*: lenders aim for more credit where companies pull more
  (`equilibrium_lending`), so that credit does not change where calm money rests. This fits the owner's
  "only helps money move". Uniform lending, as before, is run beside it at credit 1 and 4.
- **Unchanged:** all other settings, the closing chances (1, 1.5 and 3), "enough" = half, the measures.
- **Credit:** 0, 0.5, 1, 2, 4, 8 and 16. The range goes higher than before because the fires that
  stopped it may be gone.
- **Beside it:** hype four times stronger, chances of 1, credit 0, 1, 4 and 16. The audit found that real
  money alone can then start fires.
- **Choosing:** the best credit for each length of chance on seeds 0 and 1. **Testing:** once, on seeds 20
  to 24, never used before. The first 20 time units are ignored.
- The recorded runs keep their rule: the default settings do not change.

Known before writing this: in the audit (seed 0, no closing chances) this rule leaves 0.01% of companies
on fire at credit 2 and 0.56% at credit 4. So O1 is a weak test.

- **O1.** Less than 2% of companies on fire for every credit up to 4.
- **O2.** With chances of 1 and 1.5, the best credit is 2 or more (it was 1 and 0.5).
- **O3.** With chances of 1 and 1.5, the chosen credit gives at least 53% and 28% more output than none,
  that is, no less than under the old rule.
- **O4.** There is still too much of a good thing: with chances of 1 and 1.5, credit 16 gives at least 5%
  less output than the chosen credit, because money sloshes.
- **O5.** With chances of 3, no credit level gives 5% more output than none.
- **O6.** With hype four times stronger and chances of 1, credit 4 gives less output than credit 1.

### Outcome (seeds 20 to 24, run once, 2026-12-24)

Chosen on seeds 0 and 1: credit 4 for chances of 1, credit 2 for 1.5 and 3. Numbers in
`results/fluid/react/oil_tested.json`, written by `experiments/fluid/oil.py`.

| Prediction | Result | Holds? |
|---|---|---|
| O1 | at credit 4, 2.2% on fire with chances of 1, 2.1% with 1.5, 1.9% with 3; below 1% up to credit 2 | **no, just missed** |
| O2 | best credit 4 for chances of 1, 2 for 1.5 | yes |
| O3 | +93% for chances of 1 (seeds +83% to +102%), +40% for 1.5 (+36% to +42%) | yes |
| O4 | credit 16 gives 43% and 41% less than the chosen credit | yes |
| O5 | with chances of 3, credit 1 and 2 give +5.4% | **no, just missed** |
| O6 | with strong hype, credit 4 gives 5.9% more than credit 1, in all five seeds | **no, the opposite** |

- **Credit 2 or 4 for chances of 1?** Close: +90% against +93%, and seed 21 prefers 2. Credit 4 has four
  times the fires (2.2% against 0.5% of companies).
- **Strong hype cancels the gain.** With chances of 1, output is 0.39, 0.37 and 0.39 at credit 0, 1 and 4,
  with 42%, 61% and 77% of companies on fire. Credit pays only while hype stays mild.
- **Lending style.** Even lending gives about the same output at credit 1, but 9% less at credit 4 with
  chances of 1 (5% less with 1.5), and two to three times the fires.
- **Why too much credit hurts is not shown here.** At credit 16 money is in the wrong place (27% against
  5% at credit 4) and 11% of companies burn. O4 blamed sloshing; the momentum test below checks that.
- The new code gives byte-identical output to the old one at full momentum (`film`, seed 10).

## Does momentum matter? (rules written before the runs, 2026-12-24)

What separates Navier-Stokes from simple spreading is momentum: money keeps going because it was already
moving. The owner agreed to test it ("Yes, test it"). **The test is Claude's design.**

- **How.** Both fluids keep only a share `m` of their momentum, and everything else stays the same. This
  needs no new solver: `m a = F` with less `m` is the same equation on a faster clock, so frictions,
  viscosity and all waiting times are rescaled (`Params::with_inertia`, `Rules::on_clock`).
- **A tenth, not zero.** Zero cannot be run this way, and less momentum costs more computing. With `m` =
  0.1, a push is forgotten after 0.05 time units without credit, 0.25 at credit 4 and 0.85 at credit 16,
  against 0.5, 2.5 and 8.5 with full momentum. The small box also runs at a hundredth.
- **Small box** (one company, credit as a dial, as in Figure 3): settling time at twelve amounts of credit.
- **Economy** (120 companies, pure oil rule, chances of 1): credit 0, 1, 4 and 16, then credit 0, 1 and 4
  with hype four times stronger. Same seeds, companies and news as the pure oil test (20 to 24), so every
  run has a twin with full momentum.

Predictions. M1 and M2 follow from the physics of a damped spring; M3 to M5 are open.

- **M1.** In the small box the best amount of credit grows as momentum shrinks: from about 2 to at least 5
  at a tenth and at least 20 at a hundredth.
- **M2.** Without credit, the small box settles within 10% of the same time at every `m`.
- **M3.** At credit 0 and 1, output changes by less than 5%.
- **M4.** At credit 16, output is at least 5% higher with a tenth of the momentum: no more sloshing.
- **M5.** With strong hype, credit 4 has at least a third fewer companies on fire with a tenth of the
  momentum, because money no longer overshoots.

**Known limit, measured before the runs.** With little momentum the grid itself spreads money a little.
Against the exact fading rate of a small wave, on the grid used here, money spreads 1% (wide wave) to 7%
(narrow, about the width of a company's pull) too fast at `m` = 0.1, and 9% (wide) at 0.01. On a grid twice
as fine this falls to 1% and 2%. So a change of a few percent at credit 0 or 1 is not to be trusted without
a finer run.

**What decides.** Momentum adds nothing to the economy if, at normal hype, output changes by less than 5%
at credit 0, 1 and 4 and the best of the four credit levels stays the same. Then a simpler model of
spreading would do for the results about companies. Otherwise it matters, and the difference is what to
look for in real data.

### Outcome (seeds 20 to 24, run once, 2026-12-24)

Numbers in `results/fluid/react/momentum_tested.json`, written by `experiments/fluid/momentum.py`.

| Prediction | Result | Holds? |
|---|---|---|
| M1 | small box: best credit 2 with full momentum, 8 at a tenth, 35 at a hundredth | yes |
| M2 | small box without credit: 16.7, 17.2 and 17.1 | yes |
| M3 | with a tenth of the momentum, output +9% at credit 0 and +32% at credit 1 | **no** |
| M4 | at credit 16, -10% (seeds -28% to +5%) | **no, the opposite on average** |
| M5 | strong hype, credit 4: 4% fewer companies on fire | **no** |

By the rule above, **momentum matters**: output changes by 9%, 32% and 8% at credit 0, 1 and 4, and the best
of the four levels moves from credit 4 to credit 1. All of this waits for the finer grid below.

### Follow-up checks (rules written after those results, before these runs)

These are chosen because of what came out, so they explain; they are not fresh predictions.

- **Finer grid.** Chances of 1, credit 0, 1 and 4, both momentum levels, seeds 20 and 21, with cells 1.5
  times smaller. The change at a credit level is trusted if, on the finer grid, it has the same sign in both
  seeds, averages at least 5%, and keeps at least half of its size on the usual grid (same two seeds).
- **No hype.** Credit 1, 4 and 16 with hype off, both momentum levels, all five seeds. If credit 16 still
  gives at least 5% less than credit 4 with no fires, sloshing or something else hurts, not fire. If a tenth
  of the momentum then removes most of that loss, it is sloshing.
- **Long chances.** Chances of 3, credit 0 and 2, a tenth of the momentum, seeds 20 to 22. If output changes
  by less than 5%, momentum matters mainly by making money late for short chances.

## Open, for the owner

1. **What does a failure do to the capital?** Until the owner says otherwise, all of it escapes to the
   others, which keeps "the total never changes".
2. **Is a chance that closes the right job for credit?** Claude's proposal, tested above. If so, how long
   should chances last, and is half of the missing money the right bar?

Decided: credit cannot fill a company, it only helps money move (*owner*, 2026-12-21). Banking differs
here: a new loan also creates a deposit that can be spent [13]. The article should say so.

## Sources

1. Kalemli-Ozcan, Laeven, Moreno, [Debt Overhang, Rollover Risk, and Corporate Investment](https://www.nber.org/papers/w24555.pdf)
2. Greenwood, Hanson, Shleifer, Sorensen, [Predictable Financial Crises](https://www.nber.org/papers/w27396)
3. Schularick, Taylor, [Credit Booms Gone Bust](https://www.nber.org/papers/w15512)
4. Brunnermeier, Pedersen, [Market Liquidity and Funding Liquidity](https://www.nber.org/papers/w12939.pdf)
5. [The parabolic-parabolic Keller-Segel model in R2](https://arxiv.org/pdf/0712.3169)
6. Tannous, Fessant, [Combustion Models in Finance](https://arxiv.org/abs/physics/0101042)
7. [Thermal instability and runaway criteria](https://ar5iv.arxiv.org/html/1202.5550); [Frank-Kamenetskii theory](https://en.wikipedia.org/wiki/Frank-Kamenetskii_theory)
8. Brunnermeier, Sannikov, [A Macroeconomic Model with a Financial Sector](https://bfi.uchicago.edu/wp-content/uploads/BFI_2012-010.pdf)
9. [Two-fluid model for two-phase flow](https://www.osti.gov/biblio/6291573)
10. [Two Fluid Model](https://digital.csic.es/bitstream/10261/259850/1/Two-Fluid_Model.pdf) of superfluid helium
11. Ivashina, Scharfstein, [Bank lending during the financial crisis of 2008](https://econpapers.repec.org/RePEc:eee:jfinec:v:97:y:2010:i:3:p:319-338)
12. Jorda, Schularick, Taylor, [Leveraged Bubbles](https://www.nber.org/papers/w21486)
13. Bank of England, [Money creation in the modern economy](https://www.bankofengland.co.uk/quarterly-bulletin/2014/q1/money-creation-in-the-modern-economy)

Read on 2026-12-22 for the article: the published abstracts of 2, 11 and 12 (2 and 12 through
[RePEc](https://ideas.repec.org/a/bla/jfinan/v77y2022i2p863-921.html) and
[RePEc](https://ideas.repec.org/p/nbr/nberwo/21486.html), because nber.org refuses automated reading)
and the relevant passages of 13. The article cites only 2, 12 and 13, for what their abstracts or those
passages say. The others were read as search extracts: read them properly before citing them.

## The article (2026-12-22)

`experiments/fluid/export_react_blog.py` writes six of its figures from the results above; the sixth,
`econostockes-clock` (Figure 9), shows the change in output of the chances test, averaged over seeds 15 to 19. The map is
seed 10 with credit 0 and 2, recorded from t = 20 to 60 by `react film`; its fires are the same as in the
tested run. The moment shown is the one closest to the recording's average share on fire.

    rust/capitalfluid/target/release/react film results/fluid/react/film.json 10
    uv run python -m experiments.fluid.export_react_blog --blog ../Lycoriolis.github.io
