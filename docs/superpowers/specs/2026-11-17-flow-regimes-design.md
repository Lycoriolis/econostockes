# Stage 5 design: flow regimes and carrying capacity

Date: 2026-11-17. Status: approved in conversation. Parent documents: `docs/foundation.md`
(section 6.4), `docs/roadmap.md` (stage 5).

Tags: **[decided]** you said it. **[proposal]** my call.

## 1. Intent

Test the project's central claim **[decided]**: each market has a carrying capacity, and the
flow through it relative to that capacity decides whether money stagnates, flows smoothly, or
turns volatile.

## 2. What a diagnostic already showed

Twenty markets, 4,000 agents, three seeds, 20 years after 5 discarded, not stored. It compared
markets that naturally receive more or less spending.

- Month to month, a 10% rise in a market's spending goes with an 11% rise in its price and no
  change in its output that month; output follows slightly the next month.
- Across markets, output rises about 1.17% per 1% more spending, so markets with more spending
  per resident have lower prices (correlation −0.6 to −0.8).
- Price volatility is high everywhere (30% to 75%) and highest where trade is thinnest.
- Unemployment is slightly lower where spending is higher.

Within the natural range, low flow is the volatile end and high flow the smooth one, the reverse
of half the hypothesis. What happens far outside that range is unknown.

## 3. Goals, non-goals, anti-goals

**Goals**

1. A way to push spending toward or away from a chosen market without creating money.
2. The response of a market to a sustained push: how far price moves at once, how far output
   follows, how long it takes, and what happens on release.
3. The behaviour of a market across a wide range of loads, at a well-connected market and at a
   dead end.
4. Whether volatility is a small-numbers effect of thin markets.
5. What sets capacity: how far hiring reaches, how mobile people are.
6. Whether the shape of the graph changes economy-wide volatility.
7. A verdict, exactly one of: three regimes as hypothesised; regimes exist but differently;
   no regime structure.

**Non-goals**

- Policies as regime movers (the levers exist; using them here is left for stage 7).
- Returns analysis. Money creation. Changing the shopping rule.
- A formal derivation of a viscosity (the optional side track stays optional).

**Anti-goals**

- Fitting the hypothesis to the data by redefining "stagnant", "smooth" and "volatile" after
  seeing results. The measures in section 5 are fixed before the runs.
- Reading a regime boundary from one seed.

## 4. Approach

**[proposal]** One sensible way, four layers:

1. **A demand dial**: a per-market multiplier on how likely shoppers are to choose it, all ones
   by default, changeable between months. With it off the economy is bit-identical.
2. **Pure response measures**, tested on hand-made series with known answers.
3. **One experiment script** with six experiments, run in parallel across seeds.
4. **A report** with the verdict.

Rejected: injecting new money into a market (that is stage 3 and confounds load with money
supply); reading regimes only from natural variation (the range is too narrow, a factor of
about 2.5 in spending per resident).

## 5. Measures, fixed in advance

For a market over a window of months:

- **Load**: spending received per resident, relative to the economy-wide mean.
- **Stagnation indicators**: unemployed share of residents; output per resident; share of months
  with no price.
- **Volatility indicators**: standard deviation over mean of the monthly price; the same for
  output.
- **Immediate capacity**: how much the price moves, in proportion, when spending moves, within
  the month.
- **Adaptive capacity**: how much output has moved, in proportion to spending, after a sustained
  push; and the time for output to cover half of that.
- **Spare labour**: unemployed share in the market and its neighbours.

A regime boundary is claimed only where an indicator changes by more than the spread across
seeds between adjacent loads, in every seed's direction.

## 6. Experiments

A. **Natural variation.** The diagnostic, stored: 20 markets, 5 seeds.
B. **Shock.** Double the demand for one market for two years, then release; against an
   identically seeded run without the push. At the best-connected market and at the least.
C. **Load sweep.** Hold one market at an eighth to eight times normal demand.
D. **Thin markets.** 50 to 800 people per market.
E. **Capacity drivers.** The shock repeated under three settings each of hiring reach and
   mobility.
F. **Structure.** Ring, random, complete and hub-and-spoke graphs; and four price sensitivities,
   to place the stage 2a oscillation on the same volatility measure.

## 7. Known limits

- The dial acts on shoppers' choices, so a "load" here is demand diverted from neighbours, not
  new demand. A market's neighbours lose what it gains.
- A treated run and its control diverge by chance as well as by the push; responses are averages
  over seeds, with spread.
- Whole coins and a single good remain.
