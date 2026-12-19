# Economic systems: capitalism, co-ops, state ownership and a mixed economy

Every measured number below comes from `results/systems.json`, written by
`uv run python experiments/systems.py --out results` (seed 0, full mode: `quick` is false in
every experiment; 115 runs on 8 worker processes, wall time 604.4 s, stored in
`results/systems_timing.json`), or, for the calibration of the mixed preset, from
`results/calibrate_mixed.json`, written by `experiments/calibrate_mixed.py`. `results/` is
git-ignored, so the commands regenerate it; the figures in `docs/results/figures/` with a `06-`
prefix are copies of the PNGs `systems.py` writes. Where a number is not a field of the JSON but
is computed from its fields, the text says "computed" and gives the method.

"a ± b" is the mean and sample standard deviation (ddof 1) over five seeds, as stored. "[x to
y]" is the range of the per-seed values. Comparisons between systems are **paired by seed**: the
per-seed difference or ratio is computed first, then its mean and sd are given. A difference
**exceeds the seed spread** when it is larger than the larger of the two settings' seed sds, and
"n of 5 seeds" counts the seeds whose own difference has the sign of the mean. Explanations are
labelled **tested** (a run in this document isolates the cause), **likely** or **consistent
with** (not isolated). The values stored as `null` are measures that do not exist in a system
(for example the exit hazard of co-ops in a capitalist economy, or bailout coverage where no
state firm ever ran short); no measure that exists is null.

## 1. Runs and method

**One class of rules, four presets.** A firm is a head and its staff, and has a type fixed at
founding: capitalist (Wright's firm, owner keeps the residual), worker co-op (members share the
residual equally after a 20% retention into the co-op's reserve, no firing, pay floats), or
state-owned (a randomly chosen manager who also works, a fixed state wage 10% above the mean
capitalist wage, revenue to the firm's account, 80% of each month's surplus to the treasury,
which pays it out as welfare). The system decides the type of each new firm through
`firm_type_weights`. The parameters and their evidence are in
`docs/reports/Economic system parameters for ABM.md` (the "proposed parameter set" and the scorecard
section); the values used are the design's core set:

| | Capitalism | Co-op | State | Mixed |
|---|---|---|---|---|
| Founding weights (cap., co-op, state) | (1, 0, 0) | (0, 1, 0) | (0, 0, 1) | (0.9984, 0, 0.0016) |
| Hiring | cash (Wright) | open admission | up to 1.2 × last month's revenue ÷ state wage | cash; state firms as in State |
| Survival | ends with its last worker | dissolves after 6 months below half the mean wage with an empty reserve; members quit at 0.04 a month | bailout chance 0.95 when short of cash; not bailed out, it sheds staff | as Capitalism and State |
| Productivity | 1 | 1 | 0.8 | 1 and 0.8 |
| Policy | none | none (also run with a 2% monthly wealth tax) | none | 30% income tax, welfare to the unemployed |

The evidence basis, from the report: the co-op rules follow Craig & Pencavel, Burdín & Dean and
Pérotin (co-ops adjust pay, not jobs; they are no smaller); the bailout chance 0.95 is derived
from Hsieh & Song's state exit of under 1% a year against 12–13% for private firms (1 − σ ≈ the
exit ratio); the state productivity 0.8 with 20% overstaffing was chosen to give about 0.67 of
private labour productivity, inside the 0.60–0.75 target; the state wage premium is evidence
for sign only (IMF); the mixed economy's tax rate is derived to give a tax take near the OECD
average of 34% of output.

**Calibration decisions taken before these runs** (design, section 3): a state firm's hiring
limit is set on last month's revenue rather than its cash, because monthly payouts left most
state firms unable to hire; the treasury keeps back up to 5% of the total money stock as a
bailout reserve and pays out the rest; the mixed preset's founding weight is calibrated so that
state firms end near 5% of employment (section 2, Mixed); co-ops are reported with and without a
2% monthly wealth tax, because without it their reserves hold over a third of all money; and
the capitalist firm exit rate inherited from Wright is reported as a property of the anchor,
not changed.

**Model and windows.** 2,000 agents, 10 markets on a random graph of density 0.3, defaults
otherwise; 25 years per run, the first 5 discarded, so every measure covers 240 months. Money was
conserved in every run (`money_conserved`).

**Seeds and pairing** (stored in `phases.notes.generators`). The graph of seed index s comes from
`default_rng([0, 0, s])` and is shared by every setting of every experiment: the five graphs have
12, 17, 11, 9 and 12 edges, and their hubs (most neighbours) 6, 5, 4, 3 and 4 neighbours
(computed from the stored degrees). The economy draws from `default_rng([0, experiment + 1,
setting, s])`. Seed s of two settings therefore shares the graph, not the random stream. A
shocked run and its control share both. The soft-budget experiment's capitalist reference is the
capitalism preset run of the same seed.

**Experiments.**

| | Settings | Runs |
|---|---|---|
| Presets | capitalism, co-op, co-op with wealth tax, state, mixed | 5 × 5 |
| Shock | demand doubled at the hub, months 120 to 143, under capitalism and co-ops, each against a control | 2 × 5 × 2 |
| Monopoly | capitalism with scale exponent ρ = 1.0, 1.1, 1.2, 1.3 × hire rule cash or marginal revenue | 8 × 5 |
| Soft budget | state preset with bailout chance 0, 0.25, 0.5, 0.75, 0.95, 1 | 6 × 5 |
| Phases | indicators from all the runs above; boundary rule on the monopoly and soft-budget families | none of its own |

Two settings repeat a preset with a different random stream and serve as a measure of run-to-run
noise: monopoly at ρ = 1.0 with cash hiring is the capitalism preset (share of markets above HHI
1,800: 0.2576 ± 0.0253 against 0.2546 ± 0.0188), and soft budget at 0.95 is the state preset
(state firm exit hazard 0.3222 ± 0.0068 against 0.3251 ± 0.0023).

## 2. The four systems against their scorecards

![Presets: unemployment, Gini before payout, labour income share, firm exit hazard and median local HHI, with the scorecard bands](figures/06-presets.png)

Targets, values and sources are those of the report's scorecard, stored in each preset's
`targets`. "Not measured" means the runs do not record the quantity. **Accounting** marks a
result that follows from the rules by construction rather than from behaviour.

### Capitalism (absolute)

| Target | Source | Target value | Measured | Inside? |
|---|---|---|---|---|
| Wage share (wages / revenue) | ILO/OECD 2015; ILO WESO 2024 | 0.55–0.66 | 0.5451 ± 0.0027 [0.5421 to 0.5493] | outside, just below, in 5 of 5 seeds |
| Profit share | Foley & Michl via Wright 2005 | 0.25–0.45 | 0.4549 ± 0.0027 (computed: 1 − wage share; owners receive all revenue not paid as wages) | outside, just above |
| Firm size CCDF exponent | Axtell 2001 | 1.0–1.1 | 1.320 ± 0.075 [1.246 to 1.444] | outside (thinner tail) |
| Monthly firm exit hazard | BLS TED 2024; Knaup & Piazza 2007; Decker et al. 2014 (converted in the report) | 0.0069–0.0115 | 0.2281 ± 0.0011 | far outside: 20 to 33 times the band (computed) |
| Class shares (model benchmark) | Wright 2005 | 71% workers, 12% owners, 17% unemployed | workers 0.6217 ± 0.0055, capitalists 0.1289 ± 0.0036, unemployed 0.2494 ± 0.0022 | owners inside; unemployment outside |
| Growth-rate shape; survival curves; ln output on ln size; 90–10 TFP | Axtell 2016; BLS; Knaup & Piazza; Decker et al.; Basu & Fernald; Syverson | — | not measured (output is linear in staff at ρ = 1 and no firm-level productivity spread exists, so the last two hold or are absent by construction) | — |
| Local-market HHI | 2023 Merger Guidelines | report | median 1,117 ± 64; share of market-months above 1,800: 0.2546 ± 0.0188; above 1,000: 0.5725 ± 0.0327; leader turnover not measured | — |

The wage and profit shares sit at the edge of their bands, as in Wright, whose wage interval was
chosen to give them. The exit hazard is the anchor's known property (section 7).

### Co-ops (relative to capitalism, paired by seed)

| Target | Source | Target value | Measured | Inside? |
|---|---|---|---|---|
| Response to demand shock | Craig & Pencavel 1992; Pérotin 2015 | income per member falls, headcount near flat | see section 3: the experiment applied a positive shock, which the target does not cover | not tested |
| Volatility vs capitalist | Burdín & Dean 2009 | employment lower, pay higher | not measured | — |
| Dissolution hazard ratio | Burdín 2013 | 0.71–0.75 | 0.0284 ± 0.0015 (computed per seed; co-op 0.006473 ± 0.000329 a month, capitalist 0.2281) | outside, far below; rule-driven (below) |
| Mean and median size ratio | Pérotin 2015 | ≥ 1 | mean 0.924 ± 0.042 [0.872 to 0.967], below 1 in 5 of 5 seeds; median 2 in both, ratio 1 (computed) | mean outside; median at the bound |
| Within-firm top/bottom income | Mondragon | ≤ 3 | 1: members get equal shares | accounting |
| Member share of workforce | Pérotin 2015 | ≥ 0.75 | 1: co-ops hire no non-members | accounting |

Other measures, co-op minus capitalism per seed (computed): unemployment 0.0525 ± 0.0006 against
0.2494, a difference of −0.1969 ± 0.0020; output per head 0.9996 against 0.8524, ratio 1.173 ±
0.005; Gini before payout 0.3118 ± 0.0007 against 0.7330 ± 0.0049; top-1% share 0.0343 against
0.2714; 6-month mobility 0.9678 ± 0.0016 against 0.8409 ± 0.0041. All are in 5 of 5 seeds and
far beyond the seed spread. The local-market measures are the exception: the share of
market-months above HHI 1,800 is higher under co-ops, 0.3865 ± 0.0678 against 0.2546 ± 0.0188
(+0.132 ± 0.066, 5 of 5 seeds), while the largest firm's share of employment is lower, 0.0600
against 0.1010 (5 of 5).

**Rule-driven, likely mechanical.** Three of these gaps follow largely from the co-op rules
rather than from behaviour, and are not evidence on how co-ops perform. *Unemployment* near 0.05
follows from open admission with no cash condition and no firing: a co-op job ends only by a
quit or by the co-op's dissolution, and any unemployed person who draws a co-op head joins.
*The exit hazard* is low because a co-op ends only by dissolution after 6 months in a row below
the income floor with its reserve spent, or when it loses its last other member, which in these
runs only a death or a firing could do and neither occurs (no deaths without a policy; co-ops
never fire); a quit leaves a one-person co-op. *The Gini and top-1% gap* partly reflects where
money is counted: members get equal shares, and co-op cash (0.3702 of all money, below), state
firm cash and the treasury belong to no agent and are left out of the agent Gini and top-1%
share, while under capitalism the equivalent capital is in owners' pockets and counted.

**Labour income share 0.9993 ± 0.0002 is accounting.** It counts wages plus member income over
the value of goods sold. With no private owners, everything sold reaches members as income,
apart from what the reserve holds back while it grows and what leaks to the treasury; the
co-op's wage share (wages over revenue) is exactly 0 because members are paid no wage. Neither
says anything about how co-ops behave.

**The co-op exit hazard is rule-driven.** The co-op hazard, 0.006473 ± 0.000329 a month
[0.006183 to 0.006930], is set by the dissolution rule above, so its nearness to the empirical
band for capitalist firms (0.0069–0.0115) is not a sign of realism. The ratio to the model's
capitalists is tiny also because the capitalist hazard is inflated (section 7), not because
co-ops are shown to be unusually durable.

**Reserves and the wealth tax.** Without tax, co-op reserves hold 0.3702 ± 0.0011 of all money
(`firm_cash_share`). A 2% monthly wealth tax lowers this by 0.0475 ± 0.0012 (computed, 5 of 5
seeds) to 0.3227 ± 0.0011, takes 0.0526 ± 0.0001 of output in tax, and halves the exit hazard
(0.003215 ± 0.000058). It also shrinks firms (mean size 3.320 ± 0.081 against 4.457 ± 0.141) and
markets deconcentrate (share above 1,800: 0.0356 ± 0.0284). Inequality barely moves (Gini
0.3111 ± 0.0008 against 0.3118). Labour income share 0.9783 ± 0.0002 is again accounting.

### State (relative to capitalism, paired by seed)

| Target | Source | Target value | Measured | Inside? |
|---|---|---|---|---|
| Exit rate (soft budget) | Hsieh & Song 2015 | far below private (< 1% vs 12–13% a year) | ratio 1.425 ± 0.016 (computed; state 0.3251 ± 0.0023 a month, capitalist 0.2281) | outside: above, not below |
| Labour productivity vs private | Hsieh & Song 2015; World Bank 10820 | 0.60–0.75 | 0.513 ± 0.003 [0.511 to 0.519] (computed: goods per worker, state preset over capitalism preset) | outside, below |
| Profit margin vs private | World Bank 10820 | 6.3–7.8 pp lower | not measured | — |
| Excess employment; wage per worker | Hsieh & Song; IMF WP/17/221 | 10–40%; pay above private | set by parameters (hiring up to 1.2 × revenue ÷ wage; wage 10% above the mean) | imposed, not an outcome |
| Entry rate vs private | Hsieh & Song 2015 | ~0.28× | not measured | — |
| Productivity gap with competition | Mühlenkamp 2013 | larger with competing sellers | no competing sellers in this preset; see Mixed | — |

The state economy is a poor economy in these runs: unemployment 0.4223 ± 0.0019 against 0.2494
(+0.1729 ± 0.0028, 5 of 5 seeds), output per head 0.5688 ± 0.0030, 0.667 ± 0.003 of
capitalism's (computed). State firms are small (mean size 2.317 ± 0.031) and end often. Two
readings, neither isolated:

- *The reserve (consistent with, untested).* Bailouts cover only 0.2442 ± 0.0016 of what state
  firms are short, because the reserve binds (section 5). But the whole sweep from a hard budget
  to full bailouts lowers unemployment by 0.0609 ± 0.0014 (computed per seed, section 5), 0.352
  ± 0.005 of the state economy's gap to capitalism (computed per seed, sweep change over the
  state preset's difference from capitalism), and a larger reserve was not run.
- *The design (consistent with, untested).* A fixed state wage of 55 coins, 10% above the mean
  of the capitalist wage interval (50), is paid out of output at productivity 0.8; 80% of each
  month's surplus leaves for the treasury, so a firm builds little buffer; firm cash is not
  pooled, so 0.1860 ± 0.0020 of all money sits in state firm cash at month end (`firm_cash_share`) while other state firms are
  short, against 0.0549 ± 0.0002 in the treasury (`treasury_share`); and hiring follows last
  month's revenue, so a firm that sold little stops hiring. State revenue per person working is
  about 52.9 ± 0.4 coins a month (computed, approximate: wages paid, as below, over the labour
  income share, over people working), below the state wage.

The scale of the shortfall (computed from stored values, approximate). The shortfall is 44,976 ±
165 coins a month (bailouts over coverage, per seed). The wage due is approximated as people
working in state firms, managers included ((1 − unemployment) × 2,000 = 1,155 ± 4), times the
state wage, 63,546 ± 209 coins a month: every agent is activated once a month on average and a
manager pays the whole roll at each activation, but the roll is counted at month end, so this is
an estimate. On it, the shortfall is 0.708 ± 0.002 of the wage due, bailouts 0.173 ± 0.001, and
the coins left unpaid (shortfall minus bailouts, 33,996 ± 190 a month) 0.535 ± 0.002: about half
of the state wages due are not paid. Unpaid staff stay employed (a short firm pays what it has,
possibly 0, and fires only when refused a bailout, and then only down to the overstaffed
number its cash pays), so the unemployment rate understates joblessness in pay terms.

The productivity ratio is below the target although the parameters were set to give about 0.67.
Likely reasons, not isolated: tiny firms that often end lose their unfinished fraction of output
(dropped when a firm ends), and the manager is counted as a worker. Section 5 shows the ratio
rises with the bailout chance, consistent with firm endings being part of it.

**Labour income share 0.4839 ± 0.0046** (wages over the value of goods sold) is below
capitalism's 0.5451. It is not a measure of what workers get: the rest of state revenue goes to
the treasury and back out as welfare, 0.5163 ± 0.0045 of output, and the two add to 1.000 ±
0.0003 (computed). With no private owner, everything sold returns to people as wages or as the
treasury's payout; this is accounting, as for co-ops. Inequality is lower than under capitalism
(Gini before payout 0.5237 ± 0.0012, top-1% share 0.0561 ± 0.0002) and 6-month mobility higher
(0.9692 ± 0.0017).

Class shares are not comparable with capitalism's: every state manager heads a firm and is
counted with the capitalists, 0.2494 ± 0.0025 of agents.

### Mixed (capitalism with a small state sector and the stage 2b fiscal envelope)

| Target | Source | Target value | Measured | Inside? |
|---|---|---|---|---|
| Tax / output | OECD 2025 | 0.18–0.45, centre 0.34 | 0.3352 ± 0.0009 (wage tax 0.1430, profit tax 0.1922 of revenue) | inside; the tax rate was derived to give it |
| Social transfers / output | OECD social spending | 0.15–0.30 | 0.3224 ± 0.0035 | outside, just above |
| SOE share of employment | IMF WP/17/221 | 0.005–0.08 | 0.0604 ± 0.0188 [0.0327 to 0.0816] | inside on the mean; one seed above 0.08 |
| Volatility vs capitalism | Dosi et al. 2012 | lower at similar growth | not measured | — |

Transfers exceed the target because the treasury pays out everything above its reserve: tax
receipts and state firm payouts all go to the unemployed.

Against capitalism (computed, per seed): unemployment +0.0123 ± 0.0044 (5 of 5), output per head
0.900 ± 0.003 of capitalism's, Gini before payout 0.6111 ± 0.0026 against 0.7330, top-1% share
0.1471 ± 0.0049 against 0.2714, 6-month mobility +0.0239 ± 0.0045. Markets are much less
concentrated: share above HHI 1,800 0.0513 ± 0.0137 against 0.2546 (5 of 5), median HHI 552 ±
37. Capitalist firms in the mixed economy exit more often than in pure capitalism (0.2768 ±
0.0015 against 0.2281, +0.0487 ± 0.0013, 5 of 5).

**Consistent with a working soft budget in the mixed economy (no hard-budget mixed run).** Here
state firms are few, bailouts cover 0.9802 ± 0.0066 of their shortfall, and their exit hazard is
0.0206 ± 0.0053 a month, 0.074 ± 0.019 of the capitalist firms' in the same economy (computed per
seed, [0.057 to 0.103]). Coverage near 0.98 is not the reserve alone: the 30% income tax is paid
into the treasury at each wage payment during the month, where bailouts can draw on it. The
evidence ratio, under 1% against 12–13% a year, is below about 0.08; the mixed economy is close
to it on the ratio, but, as for co-ops, the denominator is the capitalist hazard inflated by
Wright's churn (0.2768 a month here, section 7), so the ratio is small partly because the
denominator is large. The state firms' own rate is not Wright's churn: it is 0.220 ± 0.050 a
year (computed per seed, 1 − (1 − monthly hazard)^12), against under 0.01 a year in the
evidence. Whether bailouts cause the low rate is untested, since no mixed run had a hard budget.
State labour
productivity relative to capitalist firms in the same economy is 0.642 ± 0.011 (computed: goods
per worker, state over capitalist, [0.629 to 0.656]), inside the 0.60–0.75 target. The two
comparisons of state productivity are of different kinds (within one economy here, across two
economies in the state preset), so the gap between 0.642 and 0.513 is not evidence on
Mühlenkamp's claim either way.

**Calibration of the state share.** The founding weight was found by bisection on its logarithm
(`results/calibrate_mixed.json`: target 0.05, seeds 0 to 4, 20 years with 5 discarded, its own
graphs and random streams). The closest evaluation, weight 0.0015811, gave 0.0481 ± 0.0180; the
preset uses that weight rounded to 0.0016. The share is noisy in the weight: weights 0.0019977 and
0.0020340 gave 0.0416 ± 0.0098 and 0.0704 ± 0.0307, a weight 2% larger giving 1.7 times the share
(computed). In the preset runs (different random streams) the rounded weight gave 0.0604 ± 0.0188.
The mixed preset's state share is therefore known to within a couple of percentage points,
inside the evidence band, but not pinned to 5%.

## 3. Shock response: does a co-op adjust pay where a capitalist firm adjusts headcount?

Demand at the hub doubled (factor 2 on the shoppers' choice weight) for 24 months, months 120 to
143, under capitalism and under co-ops; each seed against its own control. Paths are log ratios
treated / control for firms whose head lives at the hub: people working in them, pay per worker
(capitalism: wage income per staff member; co-ops: member income per member) and goods sold at
the hub. Every path is exactly 0 before month 120 in every seed (computed).

![Hub firms under a doubling of demand: output, headcount and pay, treated over control](figures/06-shock_paths.png)

**This is a positive demand shock. The co-op evidence, that pay falls while membership holds,
concerns downturns. This experiment does not test that claim.** What it shows about the upswing:

| Last 12 months of the shock (132 to 143) | Capitalism | Co-op | Co-op − capitalism (computed, per seed) |
|---|---|---|---|
| Headcount | 0.465 ± 0.144 [0.228 to 0.607] | 0.266 ± 0.045 [0.220 to 0.336] | −0.200 ± 0.181 (4 of 5 seeds) |
| Pay per worker | −0.112 ± 0.115 [−0.270 to 0.021] | 0.058 ± 0.043 [0.003 to 0.117] | +0.170 ± 0.133 (4 of 5 seeds) |
| Output (computed) | 0.436 ± 0.159 | 0.272 ± 0.053 | — |

- **Both systems adjust headcount upwards.** Headcount rose in 5 of 5 seeds in both. Co-ops
  added fewer people and paid each slightly more; both paired differences are just beyond one
  sd of the per-seed differences, with one seed against the mean in each. Capitalist pay per
  worker fell in 4 of 5 seeds, consistent with the extra staff being drawn at random wages while
  the existing staff's wages stay fixed; not tested.
- **In the first months co-op pay takes the shock.** Co-op pay per member jumped in the first
  month, month 120, by 0.249 ± 0.076 (5 of 5 seeds), and over months 120 to 122 it was 0.170 ±
  0.044 (5 of 5) while headcount moved by 0.009 ± 0.010 (computed). Capitalist headcount moved
  first instead, 0.128 ± 0.117 over the same months (4 of 5), with pay 0.038 ± 0.125. Revenue
  reaches co-op members the month it is earned, while capitalist wages are fixed at hire, so this
  is likely the rules acting directly.
- **After release co-ops keep their members and pay falls.** Over months 144 to 155 (computed)
  co-op headcount stayed at 0.354 ± 0.056 above the control (5 of 5) while pay per member was
  −0.035 ± 0.010 below it (5 of 5); headcount then decayed to the control within about two years
  (stored paths). Capitalist paths fell back within the seed spread (headcount 0.094 ± 0.272,
  pay 0.010 ± 0.288). This is the direction of the evidence, pay falling while jobs hold, but on
  the way back from a boom to normal demand, not in a downturn below it.

**The per-seed ratio of the headcount response to the pay response is not used.** It is
−4.27 ± 12.03 for capitalism and 28.7 ± 55.1 for co-ops: the pay response is close to 0 in some
seeds (0.0026 in one co-op seed, giving a ratio of 127), so the ratio is unstable and says
nothing the two responses above do not.

A negative shock is an open question (section 8).

## 4. Monopoly: when does a local market tip, and does the hiring brake stop it?

Capitalism with output n^ρ for a firm of n workers, ρ from 1.0 to 1.3, under the cash hiring rule
(Wright: hire while the owner holds more than the mean wage) and the marginal-revenue rule (hire
only while one more worker's revenue, price × (1 − the firm's share of goods sold in its market),
covers the mean wage).

![Median local HHI and the largest firm's share of employment against the scale exponent](figures/06-monopoly.png)

| ρ | Rule | Median HHI | Share > 1,800 | Share > 1,000 | Largest firm share | Unemployment | Output per head |
|---|---|---|---|---|---|---|---|
| 1.0 | cash | 1,138 ± 37 | 0.258 ± 0.025 | 0.589 ± 0.025 | 0.106 ± 0.009 | 0.246 ± 0.001 | 0.856 ± 0.003 |
| 1.0 | marginal revenue | 912 ± 79 | 0.116 ± 0.046 | 0.427 ± 0.065 | 0.056 ± 0.006 | 0.305 ± 0.0005 | 0.718 ± 0.001 |
| 1.1 | cash | 1,967 ± 124 | 0.543 ± 0.027 | 0.817 ± 0.014 | 0.149 ± 0.011 | 0.253 ± 0.004 | 1.163 ± 0.010 |
| 1.1 | marginal revenue | 1,733 ± 152 | 0.476 ± 0.050 | 0.789 ± 0.038 | 0.091 ± 0.009 | 0.324 ± 0.002 | 0.900 ± 0.003 |
| 1.2 | cash | 3,236 ± 254 | 0.725 ± 0.025 | 0.907 ± 0.005 | 0.192 ± 0.013 | 0.261 ± 0.001 | 1.774 ± 0.028 |
| 1.2 | marginal revenue | 3,100 ± 172 | 0.733 ± 0.030 | 0.908 ± 0.020 | 0.124 ± 0.007 | 0.362 ± 0.004 | 1.211 ± 0.014 |
| 1.3 | cash | 5,004 ± 367 | 0.832 ± 0.014 | 0.948 ± 0.009 | 0.218 ± 0.015 | 0.265 ± 0.004 | 2.950 ± 0.071 |
| 1.3 | marginal revenue | 4,581 ± 232 | 0.837 ± 0.010 | 0.942 ± 0.008 | 0.163 ± 0.017 | 0.402 ± 0.007 | 1.757 ± 0.050 |

**When a market tips.** There is no single point. Concentration rises with ρ at every step under
both rules (section 6). The median market crosses HHI 1,800 between ρ = 1.0 and 1.1 under cash
hiring (1,138 to 1,967) and between 1.1 and 1.2 under marginal-revenue hiring (1,733 to 3,100).
In equal-seller terms (computed, 10,000 / median HHI) the median market has the concentration of
8.8, 5.1, 3.1 and 2.0 equal sellers at ρ = 1.0 to 1.3 under cash hiring. Even at ρ = 1.3 the
median market is not held by one seller.

**What the brake does** (marginal revenue minus cash, per seed on the same graph, computed):

- *At ρ = 1.0 it lowers concentration.* Share of market-months above 1,800 −0.142 ± 0.063, median
  HHI −226 ± 108, both in 5 of 5 seeds and beyond the larger seed sd (0.046 and 79).
- *At ρ = 1.1 the effect weakens.* Share above 1,800 −0.067 ± 0.073 (lower in 4 of 5 seeds);
  median HHI −234 ± 254 (4 of 5). Neither is clear of the paired spread.
- *At ρ = 1.2 and 1.3 it does not stop markets tipping.* Share above 1,800 +0.008 ± 0.050 and
  +0.005 ± 0.022, share above 1,000 +0.001 ± 0.021 and −0.006 ± 0.015: no difference.
- *It always limits the largest firm.* The largest firm's share of employment is lower under
  the brake at every ρ (by 0.050, 0.058, 0.068 and 0.055), in 5 of 5 seeds each time, beyond the
  seed spread. Markets still concentrate, but among several mid-sized firms rather than one
  economy-wide giant.
- *It costs jobs and output.* Unemployment is higher by 0.059 ± 0.002 at ρ = 1.0, rising to
  0.137 ± 0.004 at ρ = 1.3, and output per head lower by 0.138 ± 0.003 to 1.192 ± 0.095, all in
  5 of 5 seeds. Likely, not tested: firms that stop hiring when the next worker no longer pays
  leave people unemployed, because in this model no other employer takes them up.

The report's argument was that a hiring rule which sees marginal revenue brakes monopoly even
with ρ > 1. In these runs the brake works at constant returns and fades by ρ = 1.2. A likely
reason, not tested: the rule compares one worker's revenue with the mean wage, and under strong
increasing returns the output per worker of a large firm rises fast enough to pay that wage even
at a high market share.

Under cash hiring the firm-size tail exponent falls through the 1.0–1.1 band of real economies
at ρ = 1.1 (1.028 ± 0.033), against 1.301 ± 0.078 at ρ = 1.0; under marginal revenue it is
1.214 ± 0.028 at ρ = 1.1. This is reported as an observation; output per head at ρ = 1.1 is
also 1.163 against 0.856, so the setting changes much else.

## 5. The soft budget: what bailouts buy and cost

The state preset with the chance of a bailout, when a state firm runs short of cash for its
wages, from 0 (hard budget) to 1.

![State firm exit hazard, unemployment and state productivity against the bailout chance](figures/06-soft_budget.png)

| Bailout chance | State exit hazard | Unemployment | Output per head | Mean firm size | Productivity vs capitalist | Bailouts per month (coins) | Coverage |
|---|---|---|---|---|---|---|---|
| 0 | 0.5304 ± 0.0009 | 0.4836 ± 0.0015 | 0.5170 ± 0.0036 | 2.080 ± 0.015 | 0.341 ± 0.004 | 0 | 0 |
| 0.25 | 0.3929 ± 0.0038 | 0.4371 ± 0.0019 | 0.5465 ± 0.0038 | 2.299 ± 0.021 | 0.472 ± 0.002 | 10,967 ± 19 | 0.2526 ± 0.0018 |
| 0.5 | 0.3540 ± 0.0028 | 0.4293 ± 0.0028 | 0.5581 ± 0.0043 | 2.320 ± 0.041 | 0.497 ± 0.007 | 11,026 ± 15 | 0.2510 ± 0.0028 |
| 0.75 | 0.3384 ± 0.0045 | 0.4273 ± 0.0021 | 0.5647 ± 0.0026 | 2.300 ± 0.016 | 0.506 ± 0.004 | 10,977 ± 19 | 0.2432 ± 0.0038 |
| 0.95 | 0.3222 ± 0.0068 | 0.4233 ± 0.0012 | 0.5673 ± 0.0037 | 2.302 ± 0.012 | 0.514 ± 0.002 | 11,013 ± 5 | 0.2460 ± 0.0051 |
| 1 | 0.3207 ± 0.0049 | 0.4227 ± 0.0008 | 0.5671 ± 0.0040 | 2.307 ± 0.025 | 0.514 ± 0.004 | 11,011 ± 26 | 0.2459 ± 0.0029 |

Productivity is goods per worker of state firms over that of the capitalism preset run of the
same seed. Coverage is bailout coins over the state wage shortfall (the wage due minus the firm's
cash before any bailout).

**What bailouts buy.** From a hard budget to full bailouts (per seed, computed): the state exit
hazard falls by 0.210 ± 0.006, unemployment by 0.061 ± 0.001, output per head rises by 0.050 ±
0.002, and the productivity ratio by 0.173 ± 0.003, all in 5 of 5 seeds. Bailouts have a clear
population-level effect in these runs. Most of it comes at the first step: from 0
to 0.25 the exit hazard falls by 0.138 ± 0.004 and unemployment by 0.047 ± 0.002, two thirds and
three quarters of the full change (computed). Overstaffing itself was not varied, so its effect
is untested here.

**From 0.25 up the reserve is used up, but the effect does not stop.** Bailouts per month are
the same, about 11,000 coins, at every chance from 0.25 up, and so is coverage, near 0.25. The
treasury keeps back 5% of the money stock for bailouts, which in these runs is 10,000 coins (2,000
agents × 100 coins, the model default); state bailouts are 0.0549 ± 0.0002 of the money stock a
month in the state preset (computed with that total), about the reserve plus what flows into the
treasury within the month. The shortfall itself is about 45,000 coins a month (computed: bailouts
over coverage, 44,976 ± 165 in the state preset). Once one shortfall in four is granted, the
reserve is spent every month; coverage near 0.25 at every chance from 0.25 up is this ceiling,
not a behavioural response. Yet the same coins buy more as the chance rises. The state exit
hazard falls at every step from 0.25 to 0.95 (0.3929, 0.3540, 0.3384, 0.3222) and the
productivity ratio rises (0.472, 0.497, 0.506, 0.514); each of these six steps exceeds the
larger seed sd, in 5 of 5 seeds (computed per seed); from 0.25 to 0.95 the hazard falls by
0.071 ± 0.004 and the ratio rises by 0.042 ± 0.002 (computed per seed), a third of the hazard's
fall from 0 to 0.95. Unemployment falls by 0.014 ± 0.003 over the same range (5 of 5 seeds,
computed). From 0.95 to 1 nothing moves beyond the seed spread. The likely channel, not
isolated: a granted bailout that pays even one coin exempts the firm from firing that month
(a rule of the model's state firms), so a higher chance spreads the same coins over more firms and keeps more of them,
and their staff, in place. In the mixed economy, with far fewer state firms, the same reserve
share, topped up during the month by the income tax on wages, covers 0.98 of the shortfall
(section 2).

**What they cost.** The direct cost is the reserve: about 5% of all money spent each month on
state wages rather than paid out as welfare. No productivity cost appears: the productivity
ratio rises with bailouts rather than falling, which the soft-budget theory (weaker effort under
a soft budget) does not predict, but the model has no effort choice, so it could not appear.
Likely reason for the rise, not tested: firms that end lose their unfinished output, and fewer
firms end.

**Against the evidence.** Even at full bailouts the state firm exit hazard, 0.3207 ± 0.0049, is
1.406 ± 0.024 times the capitalist hazard of the same seed (computed); at a hard budget 2.325 ±
0.009. The evidence has soft-budget state firms exiting at under a tenth of the private rate. In
the pure state economy the soft budget never becomes soft enough to reproduce that, consistent
with the binding reserve (untested: a larger reserve was not run); in the mixed economy the ratio
comes close, with the caveats of section 2 (inflated denominator, no hard-budget mixed run).

## 6. Phases (thesis Q1)

Three indicators, fixed in the design before the runs (`phases.definitions`):
**oligarchy** = top-1% share of money before the month's payout; **stratification** = 1 − rank
mobility at 6 months; **concentration** = share of market-months with HHI above 1,800.

![Phase indicators for every setting](figures/06-phases.png)

| Setting | Oligarchy | Stratification | Concentration |
|---|---|---|---|
| Capitalism | 0.2714 ± 0.0122 | 0.1591 ± 0.0041 | 0.2546 ± 0.0188 |
| Co-op | 0.0343 ± 0.00004 | 0.0322 ± 0.0016 | 0.3865 ± 0.0678 |
| Co-op, wealth tax | 0.0333 ± 0.0002 | 0.0322 ± 0.0021 | 0.0356 ± 0.0284 |
| State | 0.0561 ± 0.0002 | 0.0308 ± 0.0017 | 0.0746 ± 0.0214 |
| Mixed | 0.1471 ± 0.0049 | 0.1352 ± 0.0009 | 0.0513 ± 0.0137 |

The presets differ from capitalism beyond the seed spread on oligarchy and stratification in
every case (section 2). They are different rule sets, not settings of one dial, so the boundary
rule is not applied to them. The low oligarchy of co-ops (and of the state preset) is likely
mechanical in part: co-op members get equal shares, and the money held by co-ops (0.3702 of all
money), state firms (0.1860) and the treasury (0.0549 under state ownership) belongs to no agent
and is outside the top-1% share, while under capitalism the equivalent capital is in owners'
pockets (section 2).

**The boundary rule** (stage 5, unchanged): between adjacent settings of a family, with Δ the
change of the seed mean, **pass** when |Δ| exceeds the larger of the two settings' seed sds and
all five per-seed changes (same graph) have the sign of Δ. Stage 5 found that the rule passes at
every step of any monotone effect that is large relative to the seed spread, so it cannot tell a
gradient from a boundary. **As in stage 5, a pass at every pair is read as graded change, not as
phases; a boundary is claimed only where passes concentrate at some pairs and not at their
neighbours.** This reading is an interpretation of the rule, not part of it.

**Monopoly, cash hiring: 9 of 9 pass.**

| ρ | 1.0–1.1 | 1.1–1.2 | 1.2–1.3 |
|---|---|---|---|
| Oligarchy | pass ↑ (+0.087) | pass ↑ (+0.076) | pass ↑ (+0.053) |
| Stratification | pass ↓ (−0.034) | pass ↓ (−0.025) | pass ↓ (−0.022) |
| Concentration | pass ↑ (+0.286) | pass ↑ (+0.181) | pass ↑ (+0.107) |

**Monopoly, marginal-revenue hiring: 8 of 9 pass.**

| ρ | 1.0–1.1 | 1.1–1.2 | 1.2–1.3 |
|---|---|---|---|
| Oligarchy | pass ↑ (+0.112) | pass ↑ (+0.105) | pass ↑ (+0.081) |
| Stratification | pass ↓ (−0.034) | pass ↓ (−0.012) | fail (+0.006, against 0.007) |
| Concentration | pass ↑ (+0.360) | pass ↑ (+0.257) | pass ↑ (+0.104) |

**Soft budget: 4 of 15 pass.**

| Bailout chance | 0–0.25 | 0.25–0.5 | 0.5–0.75 | 0.75–0.95 | 0.95–1 |
|---|---|---|---|---|---|
| Oligarchy | pass ↑ (+0.0118) | pass ↓ (−0.0020) | pass ↓ (−0.0013) | fail | fail |
| Stratification | pass ↑ (+0.0121) | fail | fail | fail | fail |
| Concentration | fail | fail | fail | fail | fail |

**Outcomes, one per family:**

- **Monopoly under cash hiring: graded change with no boundary.** Every indicator passes at every
  pair, with steps shrinking as ρ rises; under the rule's reading this is a gradient.
- **Monopoly under marginal-revenue hiring: graded change with no boundary.** Oligarchy and
  concentration pass at every pair; stratification passes at the first two pairs and then
  flattens (its one failure is a step of +0.006 against a spread of 0.007, with seeds split
  3 to 2). Flattening is the end of a gradient, not a boundary.
- **Soft budget: graded change, steepest between bailout chance 0 and 0.25.** The mechanism
  variables pass the same rule at 4 of 5 pairs (computed from stored values with the rule above:
  the state exit hazard and the productivity ratio pass at every pair from 0 to 0.95 and fail
  only from 0.95 to 1, section 5), which under the stage 5 reading is graded change. The first
  step is the steepest, and 0 is an endpoint where the rules themselves change: at a hard budget
  the reserve is never drawn and firing is never exempted. Only two indicators step there,
  oligarchy and stratification (Δ about 20 and 3 times the larger sd); above 0.25 the indicators
  pass only for oligarchy's small falls to 0.5 and 0.75, a sixth and a ninth of the first step
  and in the other direction. **The close alternative:** oligarchy and stratification step
  between 0 and 0.25, and such a step cannot be separated from a steep saturating gradient
  without settings between 0 and 0.25.

What the soft-budget change is, and is not. It is steep where the rules change (section 5: from
0 to 0.25 bailouts start and spare firms from firing) and continues, smaller, as the same reserve
is spread over more firms (likely, section 5), rather than a tipping point in behaviour. It is also small in absolute
terms: the top-1% share goes from 0.0483 to 0.0601, and 1 − mobility from 0.0213 to 0.0335, both
far from capitalism's 0.2714 and 0.1591; no setting is oligarchic or stratified.

**For thesis Q1:** in these runs no system and no dial produces a distinct oligarchic or
stratified state. Increasing returns raise oligarchy and concentration and lower mobility
steadily, under either hiring rule. The soft budget gives graded change, steepest between
bailout chance 0 and 0.25, likely because the rules change there (no bailout and no exemption
from firing at a hard budget); oligarchy and stratification step there, but the hard and soft
sides are equally unequal by any practical standard.

## 7. Known artefacts and limits

- **Wright's firm churn.** Capitalist firms end at 0.2281 ± 0.0011 a month, 20 to 33 times the
  empirical 0.0069–0.0115 (computed). It is inherited from Wright's model, where a firm ends when
  its last worker goes and workers are fired whenever the owner cannot pay; it was kept so that
  capitalism stays bit-identical to earlier stages. Every exit-hazard ratio against capitalism
  (co-ops 0.028, state 1.43, mixed state 0.074) inherits it.
- **The state productivity gap is below target.** 0.341 to 0.514 of capitalist labour
  productivity across the soft-budget sweep and 0.513 in the preset, against 0.60–0.75; only the
  within-economy ratio in the mixed preset, 0.642, is inside.
- **Productivity differences are imposed.** State firms produce 0.8 of what the same staff would
  elsewhere, by assumption; co-ops 1. They are hypotheses carried by parameters, not results.
- **The bailout reserve binds** in the pure state economy (section 5): from 0.25 up bailout
  coins and coverage no longer change with the bailout chance, though exit and productivity
  keep improving with it, likely through the exemption from firing. State-economy results above
  depend on the reserve share, 5% of money, which was not swept.
- **State wages go largely unpaid** in the pure state economy (section 2: about half of the wage
  due, approximately), and unpaid staff count as employed.
- **One good.** Co-ops and state firms compete with capitalist firms only on price and volume of
  the same product.
- **Co-op reserves without a wealth tax** hold 0.3702 of all money; the wealth-tax variant lowers
  it to 0.3227, so the co-op results depend on that choice (section 2).
- **Accounting results.** The co-op labour income share near 1, its wage share of 0, its
  within-firm pay ratio of 1 and member share of 1, and the state economy's wages plus welfare
  equal to output, all follow from the rules. Likely mechanical in part: the co-op unemployment,
  exit hazard and Gini and top-1% gaps (section 2).
- **State managers count as capitalists** in the class shares (0.2494 of agents under state
  ownership), so class shares compare only between capitalism and the mixed economy.
- **The mixed preset's state share is noisy** in the founding weight (section 2): 0.0604 ±
  0.0188 in these runs against 0.0481 ± 0.0180 in the calibration at nearly the same weight.
- **Five seeds** per setting. Paired differences close to one sd (the shock comparison, section
  3; the brake at ρ = 1.1, section 4) would need more seeds to settle.
- **The shock was positive only** (section 3).

## 8. Open questions

1. **A negative demand shock.** The co-op evidence concerns downturns. Halving demand at the hub
   against a control would test whether co-op pay falls while membership holds, as the release
   phase of the positive shock suggests (section 3).
2. **Bailout settings between 0 and 0.25, a reserve that does not bind, and a hard-budget mixed
   run.** Settings between 0 and 0.25 are needed to tell a step there from a steep saturating
   gradient (section 6); a larger reserve to test the reserve reading of the state economy's
   poverty and to see whether a soft budget in a pure state economy can bring state exit below
   capitalist exit; and a mixed run at bailout chance 0 to test whether bailouts cause the low
   state exit there (section 2).
3. **Why the marginal-revenue brake fades with increasing returns** (section 4). Recording, per
   firm, revenue per worker against the wage at the margin would test the likely reason.
4. **Overstaffing's effect.** `excess_employment` was held at 0.2; sweeping it would measure what
   the soft-budget sweep could not.
5. **Why state productivity is below its imposed level.** Counting the output dropped when firms
   end would test the likely reason (sections 2 and 5).
6. **Volatility by system and leader turnover**, on the scorecard but not measured in these runs.
7. **A boundary rule that separates gradients from boundaries**, as stage 5 asked: the rule as
   applied passes at every step of the monopoly families.
