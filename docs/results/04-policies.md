# Policies: wealth, income and estate taxes with one treasury

Every measured number below comes from `results/policies.json`, written by
`uv run python experiments/policies.py --out results` (seed 0, full mode, 70 runs on 8 worker
processes, wall time 648.6 s; single runs took 47 to 83 s, stored as `settings.runs[].seconds`).
`results/` is git-ignored, so the command regenerates it; the figures in `docs/results/figures/`
with a `04-` prefix are copies of the PNGs it writes. Where a number is not a field of the JSON
but is computed from its fields, the text says "computed", and gives the method.

## 1. Runs and method

**Model.** Defaults: N = 2,000 agents, 100 coins each, wages 10 to 90, output revenue,
10 markets on a random graph (density 0.3), reach 0.5, mobility 0.05, price sensitivity 0.5.
30 years per run, the first 5 discarded, so every measure covers 300 months.

**Seeds and graphs.** 5 seeds. The graph of seed s is built first from
`default_rng([0, 0, s])` (the baseline's generator) so all 14 settings run on the same five
graphs (9, 11, 12, 12 and 17 edges); the economy then draws from `default_rng([0, i, s])` for
setting i (for the baseline, the same generator continued after the graph). This is stored in
`settings.generators`. Money was conserved in every one of the 70 runs (`money_conserved`).

**Settings** (each stored with its `PolicyConfig` fields under `settings.policy`):

| Name | Policy |
|---|---|
| `baseline` | none |
| `wealth_0.002` … `wealth_0.02` | monthly wealth tax 0.2%, 0.5%, 1%, 2% on all money (no exemption), welfare to all |
| `income_0.1`, `income_0.2`, `income_0.4` | flat income tax on wages and monthly profit, welfare to all |
| `income_0.2_unemployed` | flat 0.2, welfare only to agents unemployed at month end |
| `income_progressive` | 0.1 on each income up to 500 coins, 0.5 above, welfare to all |
| `estate_0` … `estate_1.0` | each agent dies with probability 1/480 per month (4.19 ± 0.14 deaths a month, `deaths_per_month`), estate tax 0, 20%, 50%, 100%, welfare to all |

**When in the month inequality is measured.** The month ends with clearing (and profit tax),
then wealth tax, deaths, and finally the payout of the whole treasury. Every inequality measure
on `agent_money` is therefore taken *immediately after* that month's taxes have been paid back
as a flat share, the most equal moment of the policy cycle. The record also holds each agent's
welfare of the month (`agent_welfare`), and both are stored: "after payout" (the existing
measures) and "before payout" (`gini_window_mean_before_payout`,
`top1_share_window_mean_before_payout`). The before-payout value is the distribution of
month-end money minus that month's welfare payout: one point of the monthly cycle, after markets
have cleared and the month's taxes have been collected, just before the treasury pays out; it
already reflects every earlier month's payout, so it is not the distribution without
redistribution. The after-payout and before-payout values are thus two points of the same
monthly cycle, one just after the flat payment and one just before it with the taxes already
taken out; inequality in between, as agents spend, hire and are paid during the month, is not
measured at all, and neither value is a time-average over the month.

**Measures** (definitions also stored in `settings.measures`). Last month of the run: **Gini**,
**top-1% share**, **Hill exponent** of the top 10% of agent money (higher = thinner tail).
Over the 300 kept months: the **window mean** of the monthly Gini and top-1% share, after and
before the payout; **rank mobility** (`timeseries.mobility`: 1 minus the Spearman correlation of
agents' money `lag` months apart, averaged) at lags of 1, 3, 6 and 60 months; **unemployed** and
**capitalist share**; **output per head** (goods sold per agent per month); **mean price** over
all priced market-months; **share of months with a price-less market**; **wage share** (wages
paid / revenue); **tax take** (all taxes / revenue, also by kind); **market money dispersion**
(per month, population sd over mean of money per resident across markets, averaged); **spending
potential spread** (as in `experiments/flow_measurement.py`: population sd over markets of the
spending potential of the summed spending flow, divided by summed spending flow per edge);
**median profit rate** (median over agent-months with wages paid of (revenue − wages paid) /
wages paid, before tax); per-month ratios to total money of revenue, wages, taxes and welfare;
and for the wealth settings the **effective wealth-tax rate** (`wealth_tax_effective`: wealth
tax collected per month over total money, and its ratio to the nominal rate).

The window means are the better-powered inequality measures: the last-month values move by
month-to-month noise of about ±0.02 to ±0.04 in the Gini.

**Comparisons.** "a ± b" is the mean and sample sd (ddof 1) over the 5 seeds. Every setting is
compared with the baseline seed by seed on the same graph (`vs_baseline`: the 5 paired
differences, their mean ± sd, a paired t-test, and how many of the 5 have the majority sign). A
difference **exceeds the seed spread** when the paired t-test gives p < 0.05 (stored as
`exceeds_seed_spread`). Comparisons between two policy settings (not stored) are computed the
same way from the stored per-seed `values`: per-seed differences on the same graph, mean ± sd,
paired t-test with 4 degrees of freedom. With 13 settings and over 30 measures that is several
hundred tests, so a handful of p ≈ 0.02 to 0.05 results are expected by chance alone; I treat
isolated ones that way and rely on results with p < 0.01, five of five seeds the same sign, and a
dose-response across rates.

## 2. Each lever against the baseline

Baseline: window Gini 0.734 ± 0.003 (the same before and after payout, since nothing is paid),
last-month Gini 0.721 ± 0.015, window top-1% 0.272 ± 0.008, last-month top-1% 0.264 ± 0.021,
Hill 1.358 ± 0.029.

Each cell is the paired difference from the baseline, mean ± sd over 5 seeds; **bold** = exceeds
the seed spread (p < 0.05), with p in brackets for those. "Share at payout" is computed from
the stored means as 1 − (fall before payout / fall after payout): the difference between the
two measurement points, as a share of the after-payout fall. It is not the whole contribution
of the payout: the lasting effect of earlier months' payouts is contained in the before-payout
fall and cannot be separated from the tax's own effect in these runs.

### Wealth tax

| Δ vs baseline | 0.002 | 0.005 | 0.01 | 0.02 |
|---|---|---|---|---|
| Effective rate (wealth tax / total money, level) | 0.00068 | 0.00251 | 0.00674 | 0.01628 |
| Effective / nominal (level) | 0.341 ± 0.005 | 0.503 ± 0.002 | 0.674 ± 0.001 | 0.814 ± 0.000 |
| Gini, window mean, after payout | −0.002 ± 0.004 | **−0.007 ± 0.003** (0.005) | **−0.012 ± 0.006** (0.009) | **−0.026 ± 0.002** (<0.001) |
| Gini, window mean, before payout | −0.001 ± 0.004 | **−0.005 ± 0.003** (0.013) | **−0.008 ± 0.006** (0.046) | **−0.014 ± 0.002** (<0.001) |
| Share at payout (computed) | (no effect) | 0.25 | 0.39 | 0.45 |
| Gini, last month | −0.013 ± 0.024 | −0.002 ± 0.026 | +0.006 ± 0.032 | −0.015 ± 0.036 |
| Top-1%, window mean, after payout | −0.000 ± 0.009 | **−0.011 ± 0.009** (0.047) | −0.008 ± 0.015 | **−0.019 ± 0.007** (0.004) |
| Top-1%, window mean, before payout | −0.000 ± 0.009 | −0.010 ± 0.009 | −0.007 ± 0.015 | **−0.015 ± 0.007** (0.009) |
| Top-1%, last month | −0.036 ± 0.041 | −0.016 ± 0.040 | +0.005 ± 0.068 | −0.022 ± 0.045 |
| Hill exponent | +0.026 ± 0.074 | −0.014 ± 0.096 | +0.019 ± 0.030 | −0.003 ± 0.137 |
| Market money dispersion | **+0.005 ± 0.003** (0.012) | −0.010 ± 0.011 | −0.008 ± 0.010 | **−0.017 ± 0.011** (0.027) |
| Tax take (/ revenue, level) | 0.0017 | 0.0064 | 0.0173 | 0.0414 |

On last-month values no wealth tax changes inequality beyond the seed spread. On the window
mean the Gini falls monotonically with the rate, in every seed from 0.5% on: after the payout by
up to 0.026 ± 0.002 at 2% a month (0.708 ± 0.002 against 0.734), before it by 0.014 ± 0.002
(0.720 ± 0.002). So at 2%, 45% of the after-payout fall is the difference between the two
measurement points; just before the payout the wealth tax's fall is a little over half the
after-payout figure. The Hill
exponent does not move at any rate.

**Nominal against effective rate.** Each agent's tax is rounded down to whole coins, so an
agent holding fewer than 1/rate coins (500 at 0.2%, 50 at 2%) pays nothing, and everyone pays
less than the nominal rate on the coins above a multiple of 1/rate. The tax therefore collects
well below its nominal rate: 34% of nominal at 0.2%, 50% at 0.5%, 67% at 1% and 81% at 2%
(`wealth_tax_effective.effective_over_nominal`). At the low rates the tax falls only on the
richer agents.

### Income tax

| Δ vs baseline | 0.1 | 0.2 | 0.4 | 0.2, unemployed only | progressive |
|---|---|---|---|---|---|
| Gini, window mean, after payout | **−0.063 ± 0.003** | **−0.122 ± 0.004** | **−0.231 ± 0.002** | **−0.139 ± 0.003** | **−0.103 ± 0.003** |
| Gini, window mean, before payout | **−0.033 ± 0.003** | **−0.064 ± 0.004** | **−0.129 ± 0.002** | **−0.085 ± 0.003** | **−0.061 ± 0.003** |
| Share at payout (computed) | 0.47 | 0.47 | 0.44 | 0.39 | 0.41 |
| Gini, last month | **−0.061 ± 0.007** | **−0.117 ± 0.013** | **−0.226 ± 0.019** | **−0.134 ± 0.033** | **−0.087 ± 0.014** |
| Top-1%, window mean, after payout | **−0.045 ± 0.010** | **−0.081 ± 0.011** | **−0.145 ± 0.006** | **−0.101 ± 0.008** | **−0.105 ± 0.008** |
| Top-1%, window mean, before payout | **−0.035 ± 0.010** (0.001) | **−0.064 ± 0.011** | **−0.121 ± 0.006** | **−0.085 ± 0.008** | **−0.095 ± 0.008** |
| Top-1%, last month | **−0.047 ± 0.011** | **−0.084 ± 0.030** | **−0.152 ± 0.024** | **−0.100 ± 0.030** | **−0.105 ± 0.012** |
| Hill exponent | **+0.136 ± 0.088** (0.026) | **+0.212 ± 0.051** | **+0.524 ± 0.041** | **+0.324 ± 0.119** | **+0.117 ± 0.064** (0.015) |
| Market money dispersion | **−0.041 ± 0.014** | **−0.068 ± 0.016** | **−0.108 ± 0.020** | **−0.074 ± 0.017** | **−0.075 ± 0.013** |
| Tax take (/ revenue, level): wage + profit | 0.048 + 0.061 | 0.096 + 0.126 | 0.179 + 0.265 | 0.093 + 0.129 | 0.045 + 0.115 |

All p < 0.01 except where given. Every income tax setting lowers inequality in every seed, on
every measure and on both sides of the payout, with a dose-response. After the payout, at 0.4,
the window Gini is 0.504 ± 0.001 against 0.734; before it, 0.605 ± 0.001. Between 39% and 47% of
each income tax's after-payout window-Gini fall is the difference between the two measurement
points (computed); just before the payout the income taxes' fall is a little over half of the
after-payout figure. The top-1% share differs less between the two points (10% to 21% of its
after-payout fall), and the
tail is thinner (Hill 1.883 ± 0.066 at 0.4 against 1.358).

**Between income settings** (paired per seed, computed from the stored values as in section 1):

- *Welfare to the unemployed against welfare to all, both at 0.2.* Paying only the unemployed
  lowers the window Gini further, by 0.017 ± 0.002 after the payout and 0.021 ± 0.002 before it
  (both p < 0.001, five of five seeds), and the window top-1% share by 0.020 ± 0.006 (p = 0.001).
  The two collect the same (tax over money differs by −0.0002 ± 0.0002, p = 0.10). On the
  last-month Gini the difference (−0.017 ± 0.035, p = 0.35) does not exceed the seed spread.
- *Progressive against flat 0.2.* The progressive setting collects less (tax take 0.160 against
  0.223 of revenue; −0.062 ± 0.002, p < 0.001) and its window Gini is higher than flat 0.2's
  (+0.018 ± 0.002 after the payout, p < 0.001; +0.003 ± 0.002 before it, p = 0.032). Its window
  top-1% share is *lower* than flat 0.2's: 0.167 ± 0.002 against 0.191 ± 0.005 (−0.024 ± 0.005
  after the payout, −0.031 ± 0.006 before it, both p < 0.001, five of five seeds). On the noisier
  last-month top-1% share the difference is −0.021 ± 0.021 (p = 0.09). Most of its take is from
  the profit side (0.115 of 0.160), where single incomes exceed 500 coins.

### Estate tax (with deaths at 1/480 a month)

| Δ vs baseline | 0 (deaths only) | 0.2 | 0.5 | 1.0 |
|---|---|---|---|---|
| Gini, window mean, after payout | +0.002 ± 0.002 | +0.001 ± 0.007 | −0.001 ± 0.003 | −0.004 ± 0.005 |
| Gini, window mean, before payout | +0.002 ± 0.002 | +0.001 ± 0.007 | −0.000 ± 0.004 | −0.002 ± 0.005 |
| Gini, last month | +0.005 ± 0.017 | **+0.037 ± 0.025** (0.028) | +0.012 ± 0.028 | +0.011 ± 0.022 |
| Top-1%, window mean, after payout | +0.004 ± 0.004 | +0.003 ± 0.016 | +0.001 ± 0.012 | −0.007 ± 0.009 |
| Top-1%, last month | +0.004 ± 0.030 | **+0.041 ± 0.032** (0.047) | +0.004 ± 0.036 | +0.016 ± 0.067 |
| Hill exponent | −0.008 ± 0.064 | **−0.079 ± 0.063** (0.049) | −0.049 ± 0.095 | −0.027 ± 0.037 |
| Market money dispersion | +0.002 ± 0.010 | −0.000 ± 0.015 | −0.002 ± 0.011 | −0.007 ± 0.011 |
| Tax take (/ revenue, level) | 0 | 0.0010 | 0.0027 | 0.0052 |

Deaths alone (`estate_0`) change nothing beyond the seed spread. No estate tax rate lowers
inequality beyond the spread against the baseline. The three marginal results at 0.2 point the
*wrong* way (more inequality) and are not repeated at 0.5 or 1.0; I read them as the chance
results expected among this many tests. Against `estate_0`, which has the same deaths and no tax
(computed, paired), a 100% estate tax lowers the window Gini by 0.006 ± 0.004 (p = 0.032; before
the payout 0.005 ± 0.004, p = 0.069) and the window top-1% share by 0.011 ± 0.007 (p = 0.023),
all in five of five seeds; at 0.2 and 0.5 neither differs from `estate_0` (p ≥ 0.11), and the
Hill exponent does not differ at any rate (p ≥ 0.2). Even a 100% estate tax collects only 0.2% of
total money a month (`tax_over_money` 0.00202).

![Window-mean Gini (after and before payout), window top-1% share and last-month Gini against tax rate](figures/04-inequality_vs_rate.png)

## 3. Three hypotheses, tested

**(a) A wealth tax with equal payout lowers inequality: supported, and the effect is small.**
On the window-mean Gini the wealth tax lowers inequality in every seed at 0.5%, 1% and 2% a month
with a dose-response, both after the payout (−0.007 ± 0.003, −0.012 ± 0.006, −0.026 ± 0.002,
p ≤ 0.009) and before it (−0.005 ± 0.003, −0.008 ± 0.006, −0.014 ± 0.002, p ≤ 0.046). The window
top-1% share falls at 2% (−0.019 ± 0.007 after, −0.015 ± 0.007 before the payout, p ≤ 0.009). On
last-month values no rate differs from the baseline beyond the seed spread, and the Hill exponent
never moves. The verdict rests on the window means. Measured just before the payout the effect
is about half the after-payout figure: at 2% the Gini is 0.720 ± 0.002 at that point. These nominal rates
are not what is collected: the effective rates are 0.068%, 0.25%, 0.67% and 1.63% a month
(34% to 81% of nominal).

*Why so small.* Two reasons, of different standing.

1. *Rounding (the shortfall is measured; its effect on inequality is computed, not tested).*
   Because each agent's tax is
   rounded down to whole coins, the 0.2% tax collects a third of its nominal amount and touches
   only agents holding 500 coins or more. If the 0.2% tax had collected its full nominal rate
   and the same effect per coin, the window Gini (after payout) would have fallen by about
   0.0053 instead of 0.0018 (computed: observed fall / 0.341; the observed fall itself is within
   the seed spread, so this is an order of magnitude only). At the highest rate, 2%, 81% of the
   nominal tax is collected, so rounding explains little there. So the small effect at 2% is
   mainly a finding about the model; at the lowest rates, rounding is the main reason the effect
   is small. The run that would separate the two is listed in section 7.
2. *Turnover (consistent with, not tested).* Per month, firms receive revenue equal to 0.394 of
   all money and wages paid equal 0.213 of it (baseline, `revenue_over_money`,
   `wage_bill_over_money`), while the 2% wealth tax moves 0.016 of all money through the
   treasury, and the lower rates far less.

*Per coin redistributed (computed: fall in the window Gini divided by `tax_over_money`, from
the stored means).* After the payout the fall per unit of money redistributed is 1.4 to 1.7 for
the income taxes and 1.6 to 2.9 for the wealth taxes. Before the payout it is 0.75 to 1.00 for
the income taxes and 0.9 to 2.2 for the wealth taxes (0.88 at 2%, the best-measured wealth
setting; the low-rate ratios divide small, noisy falls by small amounts). So per coin the
wealth tax is not weaker than the income tax at either measurement point; at 2% it is close to
the income taxes before the payout. It redistributes far fewer coins. The fall in the window Gini
tracks the money passing through the treasury each month: Pearson r = 0.996 across all 13 policy
settings, 0.994 within the 4 wealth settings and 0.983 across the 8 non-income settings (wealth
and estate) after the payout; 0.989, 0.979 and 0.951 before it (computed). The pooled figure is
dominated by the income taxes' large range, and the within-wealth figure rests on four points.

**(b) An estate tax thins the top of the distribution: unclear.** Against the baseline, no
estate tax rate changes the top-1% share, the Hill exponent or the Gini beyond the seed spread
(section 2; the marginal results at 0.2 point the other way). Against deaths without tax, a 100%
estate tax lowers the window top-1% share by 0.011 ± 0.007 (0.265 against 0.276, p = 0.023, five
of five seeds) and the window Gini by 0.006 ± 0.004, but 20% and 50% show nothing, the Hill
exponent (the direct measure of tail thinness) does not move, and the p-values are of the size
expected by chance among this many comparisons.

The design makes this a weak test. The heir keeps the slot, so a death changes only the money
the tax takes; at one death per 480 agent-months, even a 100% estate tax moves 0.2% of total
money a month (`tax_over_money` 0.00202). Computed from the other levers' per-coin effects
(1.4 to 2.9 after the payout, 0.75 to 2.2 before it, above), a lever moving that much money would
be expected to lower the window Gini by about 0.003 to 0.006 after the payout (0.002 to 0.004
before it). The paired sd of the window-Gini difference from the baseline is 0.002 to 0.007 in
the estate settings (0.005 at 1.0); with five seeds a paired t-test reaches p < 0.05 only when
the mean difference exceeds 2.78 / √5 ≈ 1.24 sds, about 0.006 at sd 0.005 (computed), so a fall
of the predicted size would usually not be detected. The
measured falls (0.004 ± 0.005 against the baseline, 0.006 ± 0.004 against `estate_0`) are in
the predicted range. "Unclear" here means low power, not evidence of no effect.

**(c) One treasury collecting and paying everywhere reduces differences between markets:
unclear.** Two observations:

- *Money per resident evens out between markets under redistribution.* Market money dispersion
  (baseline 0.188 ± 0.025) falls in every seed under every income tax, from −0.041 ± 0.014 at
  0.1 to −0.108 ± 0.020 at 0.4 (to 0.080 ± 0.006, p < 0.001). Under the wealth tax the effect is
  weak and not monotone: +0.005 ± 0.003 at 0.2% (p = 0.012, the *other* way), −0.010 ± 0.011 at
  0.5%, −0.008 ± 0.010 at 1% (neither beyond the spread) and −0.017 ± 0.011 at 2% (p = 0.027). It
  does not change under the estate taxes.
- *The spending flow between markets does not move.* The spending potential spread (baseline
  0.121 ± 0.027) changes beyond the seed spread in no setting (largest paired difference
  −0.007 ± 0.006, estate 1.0, p = 0.06). The direction and size of net spending between markets,
  which `03-flows.md` traced to each market's number of neighbours, is unchanged.

What is untested: "one treasury" was never compared with local treasuries (each market taxing
and paying its own residents), so a single treasury is not the tested cause of either
observation. And each market's mean money is an average over about 200 agents, so its
dispersion across markets probably falls simply because agents' money is more equal, whatever
the treasury's reach. A permutation test that shuffles agents' homes and recomputes the
dispersion would separate the two (section 7).

![Market money dispersion and spending potential spread](figures/04-markets.png)

## 4. Costs

| Δ vs baseline | Unemployed share | Output per head | Mean price | Capitalist share | Wage share | Median profit rate |
|---|---|---|---|---|---|---|
| baseline (level) | 0.249 ± 0.002 | 0.8533 ± 0.0027 | 49.24 ± 1.02 | 0.129 ± 0.003 | 0.541 ± 0.003 | −0.044 ± 0.010 |
| wealth 0.002 | +0.001 | −0.0012 | **−0.39** (0.049) | +0.001 | +0.003 | −0.004 |
| wealth 0.005 | **+0.003** (0.024) | **−0.0042** (0.020) | −0.30 | **+0.003** (0.045) | −0.001 | −0.000 |
| wealth 0.01 | **+0.003** (0.039) | −0.0046 | −0.10 | +0.003 | −0.002 | −0.001 |
| wealth 0.02 | **+0.003** (0.020) | **−0.0074** (0.001) | +0.08 | **+0.005** (0.006) | **−0.014** (0.001) | +0.008 |
| income 0.1 | **+0.009** | **−0.0161** | **−0.48** (0.005) | **+0.011** | **−0.017** | **+0.023** |
| income 0.2 | **+0.016** | **−0.0315** | −0.17 | **+0.021** | **−0.039** | **+0.041** |
| income 0.4 | **+0.027** | **−0.0653** | **+0.80** (0.008) | **+0.045** | **−0.083** | **+0.084** |
| income 0.2, unemployed | **+0.008** | **−0.0546** | **+1.01** | **+0.044** | **−0.056** | **+0.066** |
| income progressive | **+0.012** | **−0.0293** | −0.26 | **+0.021** | **−0.041** | **+0.039** |
| estate 0 | +0.002 | +0.0004 | +0.20 | −0.001 | −0.002 | −0.004 |
| estate 0.2 | +0.004 | −0.0004 | −0.19 | −0.000 | +0.001 | −0.005 |
| estate 0.5 | **+0.003** (0.016) | −0.0009 | −0.28 | −0.000 | +0.002 | −0.002 |
| estate 1.0 | **+0.004** (0.029) | −0.0020 | **−0.36** (0.007) | +0.001 | +0.003 | +0.003 |

Paired differences, means only (sds in `vs_baseline`); bold = beyond the seed spread, p < 0.01
unless given. No setting produced a month with a price-less market (share 0 in all 70 runs).

**Output and employment are one effect.** In this model only workers produce, one unit per
activation, so output per head is the share of agents who are workers plus a near-constant.
Computed per run as output per head − (1 − unemployed share − capitalist share): the setting
means range from 0.228 (`income_0.2_unemployed`) to 0.237 (`income_0.4`), baseline 0.231 ±
0.002, and single runs from 0.226 to 0.240. (Why output exceeds the month-end worker share by
this amount is not examined here; what matters is that the gap is nearly the same in every
setting.) So the fall in output and the change in
class shares are not two costs but one: fewer agents are workers. At 0.4 the worker share falls
by 0.072 (computed from the stored class shares) and output by 0.065; of the 0.072, 0.045 went
to the capitalist share and 0.027 to the unemployed share. Flat 0.2 costs 0.032 of output per
head (3.7%) with the worker share down 0.037; at 0.4 output falls 7.7%, from 0.853 to 0.788 ±
0.002. The wealth tax's cost is small but measurable at 2% (output −0.0074, −0.9%). The estate
tax costs at most +0.004 in unemployment, at the edge of the spread, and no output.

**Tax and welfare are never separated.** Every setting taxes and pays out together, so a cost
may come from the payout rather than the tax. One likely route: an agent can hire only when it
holds more than the average wage (50 coins), and payouts lift unemployed agents' money, so they
can become small employers. Consistent with this, the capitalist share rises most where the
payout goes only to the unemployed: +0.044 at 0.2 to the unemployed against +0.021 at 0.2 to all
(stored `vs_baseline`; between the two settings +0.023 ± 0.001, p < 0.001, computed), with the
same tax collected. Paying only the unemployed costs less unemployment than paying all at the
same rate (−0.008 ± 0.003, p = 0.003, computed) but more output (−0.023 ± 0.002, p < 0.001,
computed); consistent with more of the agents leaving work becoming capitalists rather than
staying unemployed. Firm sizes are not stored, and a run with the tax but no payout (or the payout but
no tax) was not made, so the route is not tested.

The wage share falls and the pre-tax median profit rate rises under the income taxes (to +0.039
± 0.004 at 0.4); why is not tested. Mean price changes are at most about 2% of the price in any
setting and not monotone in the rate; I do not interpret them.

![Unemployment and output per head by setting](figures/04-costs.png)

## 5. Inequality against mobility

**The five-year measure is saturated.** Five-year mobility is 0.9991 ± 0.0026 at the baseline
(1 is no rank correlation between an agent's money five years apart) and between 0.998 and
1.001 in every setting; no setting differs from the baseline beyond the seed spread. At that lag
positions have already reshuffled completely, so the measure cannot show a policy effect and is
uninformative here. One-year mobility would be close to saturation too: `03-flows.md` (section 6)
gives 0.938 ± 0.002 at a lag of one year in the same model.

**Short lags.** Baseline mobility is 0.342 ± 0.002 at 1 month, 0.672 ± 0.004 at 3 months and
0.843 ± 0.004 at 6 months. Paired differences from the baseline (bold = beyond the seed spread,
p in brackets):

| Δ vs baseline | 1 month | 3 months | 6 months |
|---|---|---|---|
| wealth 0.002 | +0.0004 ± 0.0022 | +0.0004 ± 0.0040 | +0.0005 ± 0.0049 |
| wealth 0.005 | +0.0014 ± 0.0014 | +0.0002 ± 0.0036 | −0.0002 ± 0.0034 |
| wealth 0.01 | **+0.0076 ± 0.0029** (0.004) | +0.0061 ± 0.0060 | +0.0029 ± 0.0055 |
| wealth 0.02 | **+0.0168 ± 0.0024** (<0.001) | **+0.0117 ± 0.0044** (0.004) | +0.0032 ± 0.0041 |
| income 0.1 | **+0.0252 ± 0.0026** (<0.001) | **+0.0122 ± 0.0038** (0.002) | +0.0008 ± 0.0040 |
| income 0.2 | **+0.0342 ± 0.0025** (<0.001) | **+0.0152 ± 0.0051** (0.003) | +0.0009 ± 0.0057 |
| income 0.4 | **+0.0461 ± 0.0014** (<0.001) | **+0.0296 ± 0.0032** (<0.001) | **+0.0136 ± 0.0039** (0.001) |
| income 0.2, unemployed | **+0.0312 ± 0.0026** (<0.001) | **+0.0156 ± 0.0043** (0.001) | +0.0049 ± 0.0053 |
| income progressive | **+0.0208 ± 0.0023** (<0.001) | +0.0019 ± 0.0033 | **−0.0078 ± 0.0041** (0.013) |
| estate 0 | −0.0000 ± 0.0019 | −0.0013 ± 0.0041 | −0.0002 ± 0.0034 |
| estate 0.2 | +0.0003 ± 0.0025 | +0.0002 ± 0.0058 | +0.0016 ± 0.0040 |
| estate 0.5 | +0.0018 ± 0.0021 | +0.0019 ± 0.0054 | +0.0020 ± 0.0057 |
| estate 1.0 | **+0.0027 ± 0.0020** (0.037) | +0.0021 ± 0.0045 | −0.0002 ± 0.0043 |

At one month, the settings that lower inequality also have higher mobility, in every seed and
with a dose-response: income taxes +0.025 to +0.046 (+7% to +13% of the baseline's 0.342;
relative sizes computed from the stored means as difference / baseline), wealth tax +0.008 at 1%
and +0.017 at 2% (+2% and +5%); the estate taxes do not, apart from an isolated +0.003 (+0.8%,
p = 0.037) at 100%. In rank-correlation terms (computed as 1 − mobility), agents' ranks one
month apart have Spearman correlation 0.658 at the baseline and 0.612 at income 0.4, 0.624 at
income 0.2 and 0.641 at the 2% wealth tax. The difference shrinks with the lag: at 3 months it
remains for the flat income taxes and the 2% wealth tax (+0.012 to +0.030, +2% to +4% of the
baseline's 0.672, computed), and at 6 months only income 0.4 is above the baseline (+0.014 ±
0.004), while the progressive setting is *below* it (−0.008 ± 0.004, p = 0.013, five of five
seeds). So under these settings ranks one month apart are slightly less correlated than in the
baseline, and ranks six months apart are not; why is not tested. Mobility is measured on
month-end (after-payout) money, so part of the difference may come from the month-end policy
steps themselves reshuffling ranks at the measurement point: the unemployed-only payout can do
so directly; a payout to all adds the same amount to every agent and leaves ranks unchanged, but
the taxes taken just before it need not.

![Gini against five-year mobility](figures/04-gini_vs_mobility.png)

## 6. What the design's choices change

1. **Firms are taxed on monthly profit, not revenue.** An owner pays income tax on
   max(revenue − wages paid that month, 0); losses are not carried forward (the rule also caps
   the tax at the revenue, a guard that cannot bind for rates up to 1). For reading the
   income-tax results: the nominal rate is not the share of revenue taken. At 0.2 the state
   takes 0.223 of revenue (0.096 as wage tax, 0.126 as profit tax). Under the 0.2 tax the stored
   median pre-tax profit rate of wage-paying owner-months is −0.003 ± 0.005, and at most 0 in
   every seed (per seed −0.007, 0, −0.009, 0, 0), so at least half of those owner-months make no
   positive profit and pay no profit tax; the profit tax falls on the rest. At 0.1 the median is
   −0.021 ± 0.005 and in the progressive setting −0.005 ± 0.006, also at or below zero; at 0.4 it
   is +0.039 ± 0.004, so there a majority pays. (Owners with revenue but no wages paid in the
   month are not in this median and pay profit tax on all their revenue.) A revenue tax at the
   same rate would also tax loss-making firms, would likely cause more firing (F1 fires staff
   beyond what the owner's money covers at the average wage; not tested) and would collect a
   different amount; none of that was run. The income-tax effects in sections 2 and 4 are
   therefore effects of a tax on wages plus a tax on positive monthly profit.
2. **Deaths keep the slot.** An heir takes the dead agent's slot, home, money after estate tax
   and any employees; a dead worker's job ends. Deaths run after the markets clear, when no goods
   are on sale. So a death is not the end of a fortune or a firm: only the estate tax and the
   lost job change anything. That is why `estate_0` (deaths without tax) should, and does, show
   no difference from the baseline beyond the spread, and why the estate tax acts only through
   the money it takes (at most 0.2% of total money a month here).
3. **Policies are rejected in Wright mode.** All runs use output revenue; none of these results
   says anything about Wright's original model.
4. **Per-agent revenue, wages paid, wage income and welfare received are recorded.** This is
   what makes the profit rate, the profit tax and the before-payout inequality measurable; it
   changes no dynamics.
5. **Wage tax is booked at the employer's market.** Wage flows are recorded net of tax, and the
   tax leaves the employer's money, so per-market tax figures mean coins leaving that market as
   tax, not tax paid by residents' wages. No per-market tax figure is used in this report.
6. **Every tax is computed in exact whole-number arithmetic and rounded down.** For the wealth
   tax this is what keeps the effective rate at 34% (0.2%) to 81% (2%) of nominal (section 2).
7. **Month-end order is clearing with profit tax, then wealth tax, deaths, welfare.** Welfare is
   paid after the taxes of the same month, so the treasury holds little money at month end (final
   treasury at most 1,974 coins of 200,000 in every run, `final_treasury`); the unemployed-only
   welfare goes to whoever is unemployed at that instant; and every after-payout inequality
   measure is taken at the most equal moment of the month (section 1).

## 7. Open questions

1. Is the wealth tax weak because monthly turnover swamps it? The tax effect tracks the money
   redistributed (section 3a), which is consistent with it; a run that varies turnover (for
   example the expenditure rule's share) at a fixed tax would test it.
2. How much of the wealth tax's small effect at low rates is rounding? The same economy with
   money and wages scaled up (say 100 times, so 1/rate coins is a small holding), or with each
   agent's fractional tax carried forward to the next month, would collect close to the nominal
   rate and separate the rounding artefact from the model's response.
3. Does a 100% estate tax thin the top? The predicted effect is about one seed sd (section 3b);
   settling it needs many more seeds or a higher death rate.
4. Is the fall in market money dispersion more than the fall in inequality between agents? A
   permutation test that shuffles agents' homes each month (keeping market sizes) and recomputes
   the dispersion would give the dispersion expected from agent inequality alone. Comparing one
   treasury with per-market treasuries would test the treasury's reach as a cause.
5. Why are ranks one month apart slightly less correlated under the redistributing settings,
   while six-month mobility is unchanged (and lower in the progressive setting)? How much of it
   is the month-end policy steps reshuffling ranks at the measurement point, rather than
   behaviour during the month, is not known; lags of 1, 3 and 6 months are stored, the mechanism
   is not studied.
6. Do the costs come from the tax or the payout? Runs with the tax and no payout (treasury
   kept), or the payout funded without a tax, would separate them; firm sizes per month would
   show whether payouts create small employers.
7. What would a revenue tax (section 6, item 1) do to firing and output? Not run.
