# Fluid definitions for US sectors, adapted to the evidence

Date: 2026-12-13. Status: **my proposal**, adapted from the research
(`docs/reports/Fluid economy mapping data and alarms.md`) and two rounds of checks on US data
(`experiments/realdata/ns_checks.py`, `experiments/realdata/ns_definitions.py`). Not yet
confirmed by the owner, whose hypothesis is a fluid model of capital with Navier–Stokes-like
parameters projected onto finance, judged against real data, able to find anomalies.

Data: Fed Z.1 financial accounts (current release, to 2026 Q3) and the Baa minus 10-year Treasury
spread (FRED BAA and GS10, quarterly means). Nodes: eight sectors (households; nonfinancial
corporate; nonfinancial noncorporate; federal government; state and local; banks; other
financial incl. the Fed; rest of the world). Everything is scaled by GDP over the last four
quarters unless said.

## What the first meanings got wrong

Tested first under Navier–Stokes meanings (pressure = net debt, friction = spread rising with
flow, heat = swings in flow, inertia), on 1952–2026 and 1970–2026:

- **No inertia.** 60–70% of a sector's flow deviation is gone the next quarter; no sector's flow
  swings back and forth (AR(2) roots real in 7 of 8, negligible in the 8th).
- **Net debt does not push flow out.** Indebted sectors keep borrowing (−0.007, t −2.5 from 1952;
  t −1.5 from 1970).
- **Friction falls as flow rises.** Businesses borrow more when spreads are low (t −3.4, t −2.1):
  not Newtonian stress, which rises with flow.
- **No carrying-capacity effect, no turbulence threshold, no heating by friction** once the size
  of flows is controlled for.
- **Not a closed fluid.** Flows are only 20–40% of stock changes for households, companies,
  other financial firms and the rest of the world; the rest is price changes.

## Adapted definitions

The core changes from a momentum law (Navier–Stokes) to a **Darcy law with sources**: flow is a
potential difference over a resistance, it settles within quarters, and value enters and leaves
through holding gains and new credit. This is the law the data and the research support; it is
also what the agent model found ("seepage with memory").

| Term | Adapted definition | Measured from | Evidence (1970 on unless said) | Status |
|---|---|---|---|---|
| Flow law | Darcy-type: flow = potential difference / resistance, overdamped, plus sources | Z.1 | No inertia; flows relax within quarters | Supported |
| Density | A sector's financial assets / GDP | Z.1 levels | A stock | Measured |
| Flow | Net lending / GDP; business debt incurred / GDP | Z.1 transactions | Sums to zero up to the Fed's own discrepancy (about 3% of GDP a quarter) | Measured |
| Resistance (your viscosity / carrying capacity) | The Baa spread; conductance = 1 / spread | FRED | Business borrowing rises with conductance (+0.054, t +2.9); not in 1953-on data (t −1.1) | Supported since 1970 only |
| Depression | A low potential that draws funds: for business, the profit share of GDP | Z.1 | Borrowing rises with last quarter's profit share (+0.23, t +1.4; t +1.7 from 1953) | Weak |
| Darcy product | depression × conductance drives business borrowing | Z.1, FRED | +0.59, t +3.6, fits as well with one parameter fewer (rss 0.125 vs 0.122); t +0.5 from 1953 | Supported since 1970 only |
| Relaxation time | Quarters for a flow to lose 63% of a deviation | AR(1) of net lending | 0.5–2.4 quarters for 6 sectors; 10 for noncorporate business (a smoothed series) | Supported |
| Sources and sinks | Holding gains and new credit | Z.1 revaluations | Households' gains and other changes are about 7× their net lending (1,137 vs 158 bn a quarter) | Dominant term |
| Compressibility | Price change per unit inflow | Z.1 revaluations | +1.5, not significant (t 1.0) with a crude test; published careful estimate about 5 | Open |
| Heat | Agitation of a flow relative to the sector's own size (log std of the change in net lending / own assets) | Z.1 | Persists (0.86); spreads weakly (+0.04, t 1.6; t 3.1 from 1953) | Weak |
| Strain (what an anomaly is made of) | Private liabilities / GDP rising over three years | Z.1 | Warns of stress within 12 quarters, AUROC 0.64 (1990 on), vs 0.31 for the first "pressure" (net debt) and 0.74 for the spread level itself | Some signal |
| Turbulence | Dropped for now | — | No threshold found | Not supported |

Stress here means the spread in its top tenth; since 1970 that marks about six episodes (1975,
1982–83, 2001–03, 2008–12, 2015–16, 2020). The windows overlap, so the AUROCs rest on few
independent events and carry wide uncertainty. Nothing here was fitted out of sample yet.

## Open

- The owner's own meanings for depression and heat, which may differ from these.
- Compressibility needs a proper identification (flows driven by something other than prices).
- Strain needs the full early-warning protocol from the report (recursive, vintages, logit and
  credit-gap baselines) before any claim.
- Whether there is a faster timescale (inside a quarter) where inertia lives: needs monthly or
  daily data (bank lending H.8, payments).
