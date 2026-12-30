# Econostockes: full plan, start to finish

Date: 2026-11-14. This is the map of the whole project. It is not an implementation plan: each
stage gets its own design document and its own task-level plan when it is reached, because each
stage's results change what the next one should be.

Parent document: `docs/foundation.md` (thesis, definitions, literature). Stage numbers follow its
section 12.

## Where things stand

| Stage | What | Status |
|---|---|---|
| 0 | Reading and literature map | Done for planning; deeper reads happen inside each stage |
| 1 | Reproduce three known wealth models | **Done, merged.** `docs/results/01-baselines.md` |
| 2a | Closed economy on a graph: hiring, goods, prices, spending, migration | **Done, merged.** `docs/results/02-closed-economy.md` |
| 2b | Taxes, welfare, inheritance | **Done, merged.** `docs/results/04-policies.md` |
| 3 | Money creation and inflation | **Credit model, several banks (layers 0–2), capital steps 0–2, firm survival (layers 1–5), public finance, and owner credit done.** `docs/results/08-credit-causes.md` through `docs/results/14-owner-credit.md`, all merged. Not yet built: fixed operating cost (open decision), capital plan B (investment loans, collateral, credit-financed entry), several banks layers 3–6 (P&A resolution, entry, bills regime, runs, interbank), and the Stage 3 inflation & money-entry experiments |
| 4 | Flow measurement: potential and circulation | **Done, merged.** `docs/results/03-flows.md` |
| 4b | How money moves between markets | **Done.** `docs/results/15-transport.md` |
| 4c | Price swing, returns, and noise against size | **Done, merged.** `docs/results/16-swing-returns-noise.md` |
| 4d | Founders chase returns | **Stopped at the pilot, merged.** `docs/results/17-founders.md` |
| 5 | Flow regimes and carrying capacity | **Done, merged.** `docs/results/05-regimes.md` |
| 6 | Firms, monopoly, economic systems | **Done, merged.** `docs/results/06-systems.md` |
| 7 | Policy search | **Done, merged.** `docs/results/07-policy-search.md` |
| 8 | Write-up | **Done.** `docs/writeup.md` (with `docs/foundation.md` revised) |
| 18 | Fluid role discovery on the Z.1 sector panel (φ, c, T, τ, circulation, memory, drag; four-model comparison; single-shot 2015–2026 holdout) | **Done, merged.** `docs/results/18-fluid-role-discovery.md`. No fluid term passes its gate (rung-1 Darcy fails only the forecast test). On the holdout, M1 and M2 fail Criterion B (the matched VARX forecasts better), and M2 passes Criterion A (it beats the VARX and the agent model on the summary vector; it failed Criterion A on the fit window). Limits of that pass: M2 is sector intercepts plus κρ, and κρ's contender failed all four gate tests; Criterion A's power was measured only at 246 quarters, never at 47; InputDSA on the same window ranks M2 below M1, M3 and the single-sector null. Conductance verdicts hold under w_ij = 1 only (the FWTW check was not run). Neither is superior |
| 19 | Company-level fluid test on SEC EDGAR 10-K filings (high excess book return P = depression; capital inflow I with own cash S in base; drag, viscosity, CF rival; single-shot holdout sets A, B, C) | **Done, merged.** `docs/results/19-company-fluid.md`. Primary verdict: **`not testable`** (`power_at_c_min = 0.720 < 0.80` at `sp_corr = 0.8`; `0.986` at `0.0`, `0.948` at `0.5`; about `0.20` with the real standard error, found in the 2026-12-21 audit, so the stage cannot show that the pull is absent). `verdict_if_testable`: **`fails test 1, 3, 4`** (only Test 2 block permutation passed at `p = 0.000999`). On `2,336` common fit rows (`602` companies, `2012–2022`), Darcy gives `c = 0.03833` (SE `0.06148`, `p = 0.2735`), `last_kept = base`, `corr(P, S) = 0.8418`, `VIF = 3.62`. On holdout, adding P worsens squared error vs `base` and `cf` on A (`p = 0.8449, 0.8445`), B (`p = 0.9929, 0.9929`), and C (`p = 0.9947, 0.9771`); best MSE is `drag` on A, `base` on B, `cf` on C |
| – | Capital fluid simulator (`rust/capitalfluid`): money as a 2D fluid, companies as depressions, credit as a lubricant. Outside the numbered stages | **Built, 2026-12-21 to 2026-12-26.** `docs/capital-fluid-model.md` (first version), `docs/company-reactions-design.md` (second), `docs/real-life-booms.md` (fire failed against real booms and was dropped), `docs/growing-companies.md` (five versions against real US industries). The fifth passes all ten marks on the booms it learned from, narrowly; on April 2014 to October 2026 it passes one of three prediction checks, and the fluid no longer helps on ordinary months. A new rule now needs other data, such as other countries |

## How every stage runs

The same loop each time, because it worked for stages 1 and 2a:

1. **Design.** A short document: what the stage is for, the decisions that are yours, my calls
   marked as mine, and what would count as working. You approve it.
2. **Plan.** Task-level, with tests written before code and exact checks against known values
   wherever any exist.
3. **Build.** One fresh implementer per task, one fresh reviewer per task, a whole-branch review
   at the end, one fix pass.
4. **Report.** A results document where every number traces to a stored data file, explanations
   are labelled as likely or tested, and disagreements with expectations are stated.
5. **Gate.** The report's open questions decide what the next stage's design must settle.

Standing rules for the whole project:

- A fluid quantity is only used if it has a definition that can be measured and could come out
  differently from what the analogy suggests.
- No result is tuned until it looks right. If a model disagrees with the literature or with the
  design's expectation, that is reported as a finding.
- Money is conserved exactly unless a stage deliberately creates it, and then creation is itself
  recorded.
- Every experiment is repeated across seeds and reports the spread.

## What has been learned so far

**Stage 1.** The three baselines reproduce: exponential and gamma-like wealth under random
exchange, the Bouchaud–Mézard Pareto tail, and the yard-sale oligarchy transition, where the
richest agent's share follows 1 − χ/ζ to within 0.03 above the critical ratio.

**Stage 2a.**

- Wright's model reproduces: class shares within about half a percentage point of his published
  71.2% workers, 12.3% capitalists, 16.6% unemployed.
- Paying firms in proportion to output, in place of Wright's random revenue, raises unemployment
  from about 17% to about 24%. Classes still emerge.
- On a graph, prices swing between very high and very low. The final review traced this to a
  **cobweb oscillation**: spending chases last month's cheap markets, so a high price is followed
  by a low one. In a simplified version of the rule, a price sensitivity of 1 is the boundary
  between damping and growing swings. A four-point sweep, one seed each, is consistent with
  that: calm at 0 and 0.5, swinging at 1 and 2. It does not pin the boundary at exactly 1.

That last point is the project's first flow-regime result, found by accident: one parameter
decides whether money flows smoothly between markets or sloshes. It is also a design question
that must be answered before the model is built on further (Gate A below).

**Stage 4.** Done out of order, before 2b and 3, because it tests the thesis.

- Across five seeds, no market loses its price at sensitivities up to 0.75, so the default of 0.5
  holds. Oscillation is already visible at 0.5 in the month-to-month price correlation.
- Spending and wages are two opposing currents that nearly cancel on every edge. Each alone has
  far less circulation than random flows would.
- The spending potential follows each market's number of neighbours. The shopping rule produces
  a potential of exactly one over (neighbours + 1), and that form alone explains about 96% of
  what is measured. Price and number of firms add about half a point.
- On ring and complete graphs the potential shrinks about tenfold. What remains on the ring is
  weakly but consistently related to price. The evidence there is mixed.
- Returns were not measured.

So the first risk listed at the end of this document has happened: in the present model the
potential is produced by how shoppers pick markets, not by economics. The thesis wording in
`docs/foundation.md` section 5 has not been changed; a proposed replacement is in section 7 of
the stage 4 report.

**Stage 4b.** How money moves between markets, in the base model, read with shoppers blind to
price on a ring of 32 markets. The verdict is 2, **seepage with memory**: both signs of memory,
and no overshoot by the design's test on the four curves it reads (dips of −1.50 to −1.77
standard errors, against four).

- The flow that answers a held difference builds, in its wage part, and (at s 0) only with hiring
  across markets (**tested**). For a pattern 8 markets long, D goes from 0.195 ± 0.078 in the
  first held month to 0.295 ± 0.022 in the second year (they differ, by 5.91 standard errors), and
  the wage part from 0.0589 ± 0.029 to 0.178 ± 0.010; with hiring kept inside markets the flow
  does not build (−1.50 standard errors).
- A pattern released after the hold keeps less of itself three months later than a fresh one
  (0.521 ± 0.10 against 0.645 ± 0.078): they differ, by −3.71 standard errors. A fresh pattern as late in
  the run keeps as much as an early one (0.336 standard errors) and more than the released one
  (4.37): the faster decay is the hold's (**tested** by an age control added after the runs).
- Regression on ordinary runs, which gave the audit its coefficient, returns 0.200 ± 0.0056: it
  agrees with D in the first held month at length 8 (0.291 standard errors) and differs from D
  steady, lying below it (−17.2).
- Two known answers fail in part: K1 in one setting of eight (−4.09 standard errors), and K9 at
  length 4 by the report's own test (measured ÷ rule 0.8615 and 0.7996, against the design's
  range of 0.87 to 1.01).

`docs/fluid-audit.md` and `docs/foundation.md` were updated on 2026-12-12 after stage 4c completed
Block 1 of the audit (see below).

**Stage 4c.** Three questions from the audit, in the base model: does the audit's rule predict how
far prices swing; does money follow a market's productivity; and is price noise carried by
spending or by goods as the economy grows.

- **Swing: fails.** The rule's multiplier holds in 98 of 153 pattern classes (0.641, against the
  0.9 needed); its sign is right in 147. At small μ the swing is stronger than predicted, at
  large μ weaker. Every onset of instability on the four graphs comes before its
  prediction (S2 fails); the ordering of thresholds by graph holds (S3).
- **Returns: money follows productivity**, through shoppers (x 0.06012 ± 0.0088 at the default,
  21.5 standard errors; 0.05708 with shoppers alone, −0.0001634 with movers alone), in proportion
  to the productivity gap. The return gap stays.
- **R1 narrowed on 2026-12-12, after the run; employers shift kept separate.** With both routes closed, productive
  markets hold more firm owners (0.02344 ± 0.0097, 7.62 standard errors), through whole units of
  goods splitting a market's spending among its owners (**tested** by removing the flooring). Money
  (−1.32 standard errors) and residents (0) are unaffected there, and with the flooring removed x
  stays 23.91 standard errors above 0. On 2026-12-12, after the run, the owner narrowed R1 to the
  money-transport control (money and residents) and kept the employers shift documented separately
  as a whole-unit clearing channel; under the narrowed R1 verdict 2 applies, under the original
  wording it failed on employers.
- **Noise: neither side.** The goods share of price variance stays between 0.3625 and 0.3732 at
  every size from 500 to 8,000 agents.
- A bug in the price patterns (repeated eigenvalues) was found in the final review and fixed; the
  swing experiments were rerun and no verdict changed. Doc 16 opens with the erratum.

Things later stages must take from this:

- **Whole units of goods shape who owns firms.** Any result about firm counts across markets
  with different productivity carries this channel.
- **The S1 limit needs a tolerance** for classes at μ ≈ 0, set before the next run that reads it.

**Stage 4d.** Could capital chase returns, if founders could move toward a higher return? A pilot
fixed in advance measured, on stage 4c's default economies (reproduced exactly), how often a
founder comparing its market's recent owner return with one neighbour's picks the more productive
market. The best aim rate was 0.5387 (36 months, window sums), against the 0.60 the rule required,
so **the stage stopped at the pilot**: the founder rule was not built and no main runs were made.

- Founders of this kind aim right only slightly more often than chance: the gap across a steep
  edge (about 0.014 at 36 months) is small against what a founder sees (sd about 0.12).
- This gives no evidence either way on whether capital chasing returns would close the gap: the
  stage 4c reading "the return gap stays" is still that of a model without a working route for
  capital.
- The aim rate rises with the window for window sums; windows longer than 36 months were not
  tried, being fixed in advance.
- The next step is ownership across markets, with regions competing on benefits and taxes.

**Stage 2b.** Four levers and one treasury. Inequality is measured at two points of each month,
just after the treasury's flat payout and just before it; inequality during the month is not
measured.

- Income tax is the lever that moves inequality: at 40% the Gini goes from 0.73 to 0.50 just
  after the payout and 0.61 just before it. It also shrinks the workforce by about 7 points.
  Output falls with it, because output in this model is the number of workers.
- A wealth tax works weakly: at 2% a month the Gini falls by 0.014 just before the payout. It
  collects only 34% to 81% of its stated rate, because each tax is rounded down to whole coins.
- The estate tax is unclear. With the heir keeping the firm, even a 100% rate moves too little
  money for five seeds to detect.
- Whether one treasury evens out markets is unclear.
- Policies make ranks slightly less sticky at one month and not at six. Five-year mobility is
  saturated: rank five years on is unrelated to rank now, with or without policy.

Things later stages must take from this:

- **Mobility has to be measured at short horizons** (one to six months). The foundation
  document's mobility measure needs a horizon chosen with this in mind.
- **Where in the month a quantity is measured changes its size.** Stage 7's objectives must fix
  the measurement point, or average over the month.
- **Whole coins distort small taxes.** A run with money scaled up would show how much.
- **Tax and welfare have not been tested separately.**
- **Each firm's returns are now recorded**, so the Gate B question about returns can be tested.

**Stage 5.** The central hypothesis tested with a demand dial that diverts shoppers toward or
away from one market.

- No regime structure in load over the loads reached (up to 4.5 times the average at a hub,
  2.7 at a dead end). Every indicator changes smoothly.
- Starved markets are more volatile, mostly because they trade less.
- The volatile end at high load could not appear as the model stands: every market sells all
  its goods at one price per month, with no stock, rationing or output limit, and labour never
  runs short. That half of the hypothesis is untested, not refuted.
- Capacity is a response curve: within a month a push goes into price; over a year about two
  thirds becomes output; almost none if firms cannot hire from neighbouring markets.
- The one clean regime boundary in the project is behavioural: between price sensitivities of
  0.5 and 1, prices start to oscillate.

### Gate C: the thesis (decided)

**Decided, 2026-11-17.** The thesis in `docs/foundation.md` section 5 is revised to match what
stages 4 and 5 found; the original is kept there, marked superseded. The model was not given a
binding capacity, so a volatile regime under congestion stays an untested hypothesis (Q2).

**As it was put.** Two of the thesis's three central ideas have been tested against this model:
the potential follows how shoppers pick markets (stage 4), and there are no regimes in load
(stage 5). Choices:

- Adopt replacement wording (proposals in section 7 of the stage 4 report and section 9 of the
  stage 5 report).
- Give the model something that can bind (an output ceiling, stock that carries over, or
  rationing), so the high-load half of the regime hypothesis can be tested.
- Proceed to stages 3, 6 and 7 with the model as it is.

**Stage 6a.** One tunable `SystemConfig` (16 parameters, from the research report
`docs/reports/Economic system parameters for ABM.md`) under which firms are capitalist, cooperative or
state-owned, with presets for capitalism, cooperatives, state ownership and a mixed economy, plus
returns to scale, a hiring brake on monopoly, and firm-level measures. Capitalism is unchanged.

First numbers (one seed, 25 years): cooperatives have the lowest unemployment (5%) and less than
half capitalism's inequality; the state economy has the highest unemployment (36%). Several numbers
are calibration artefacts that plan 6b must settle first: state firms cannot grow (they pay out
profit monthly), the treasury reserve is in the wrong units, the mixed economy drifts to 37% state
employment, co-op reserves hold 37% of money without a wealth tax, and capitalist firms close at
23% a month (inherited from Wright's model).

**Stage 6b.** Calibrated (state firms hire on last month's revenue; the treasury holds back 5% of
money; the mixed economy founds 0.16% of firms as state firms, giving about 4-6% state
employment) and compared over five seeds.

- Co-ops: unemployment 5%, Gini 0.31, against capitalism's 25% and 0.73; largely rule-driven
  (open admission, no firing, slow dissolution, money held outside agents).
- State firms as designed cannot pay their way: revenue about 53 coins per worker against a wage
  of 55; unemployment 42%.
- Monopoly rises steadily with returns to scale; the hiring brake barely restrains it.
- Bailouts help gradually, steepest at first.
- Thesis Q1: no system and no dial produces a distinct oligarchic, stratified or mobile state;
  every change is graded.

**Stage 7.** Two searches over the policy dials and the system mix (with and without co-ops),
objectives output per head, employment and three-month mobility; 200 sampled settings, 100 more
near the frontier, frontier points re-run at full size on fresh seeds. The frontier is the set of
settings not dominated beyond seed noise; no single setting is reported as the answer.

- Without co-ops the income tax is the main dial: low tax gives the most output and the least
  mobility, with the most inequality, concentration and price volatility; high tax with welfare to
  all gives more mobility and less inequality for 0.02 to 0.06 less output per head. Employment
  above 0.85 appears only in near-state economies with near-certain bailouts, likely mechanical.
- With co-ops all three objectives are higher, mechanically: co-op rules push output and
  employment near their maximum, and the fresh-seed frontier has co-op share 0.84 or more.
- The estate tax shows no effect, progressivity little.
- Fresh seeds: 7 of 9 co-op frontier points and 7 of 7 without co-ops kept their place.
- The known-answer check (locating the yard-sale threshold) failed under both methods tried;
  trust in the search code rests on its unit tests. One- and six-month mobility left the frontier
  unchanged; the unemployment-duration variant was not built.

**Stage 3 (credit model).** A bank that creates money by lending to firms and households, wages
that follow prices, a central bank, and printing by rule as a control. Built as designed, credit
failed: the bank lent almost nothing after a few months. A root-cause investigation found the
causes in timing and behaviour, not in bank capital: wages paid at random activations, households
keeping nothing back for instalments, loans judged on one noisy month, and Wright's own firm churn.
The owner ruled out forced fixes (top-ups, quotas, orderings); each cause got a behavioural switch,
measured one at a time.

- With the fixes the bank no longer fails (from the third rung on; investors are not what keeps it
  alive there). Before the 12-month underwriting rung, credit spirals into unbounded inflation.
- Once it works, credit is many tiny loans: 62.5% of households in debt, median loan about 22
  coins, so losses sit far below the real-world target for that reason.
- Firm defaults and capitalist closures stay far above real-world levels: Wright's firm churn is
  the floor no credit fix touches.
- Two Wright switches (monthly payroll; owners keep the payroll apart) change the base economy and
  stay off by default; with every switch off the model is bit-identical to stage 7.

Open for the owner: Wright's firm churn, whether tiny gap loans are a realistic credit market, and
several banks (the agreed next step) before the inflation experiments.

**Stage 3 (several banks, layers 0–2).** Ten banks with their own books, bank choice and
switching, settlement through central-bank reserves, a standing facility, deposit insurance with a
bail-in confined to the failed bank's uninsured creditors, a credit register, a large-exposure cap
and main-bank pricing. Research found the model's money is almost all outside money, so banks hold
reserves of about 94% of deposits and cannot run short; the bills regime would not change that
(bills are as liquid as reserves), so the bills regime, liquidity runs and the interbank market were
deferred until credit demand makes loans a real share of bank assets.

- Mechanical: settlement changes nothing, deposit rates sit at zero, nothing fails, near-equal bank
  sizes when every bank reaches every node, each bank pays out its own surplus (after the audit
  fixes the equity step from one bank to ten, −156 ± 220 coins, is inside the seed spread; before
  them ten banks held less than one), the insurance fund reaches 0.54% of covered deposits after 10
  years.
- Genuine: bank choice raises concentration (top-5 share 55% → 64%, against about 69% in the EU);
  household switching 4.9% a year (implied 10-year survival 60%); firms borrow almost only from their
  main bank (91% of new loans); the exposure cap bounds loan sizes with no fall in lending observed.

Open for the owner: credit demand and Wright's firm churn (the condition for the deferred layers),
plan B (failure, resolution, entry), and concentration below target.

**Stage 3 (capital, steps 0–2).** Firm birth and exit records with survival, hazard and size
measures; an exit rule replacing Wright's last-worker closure (dormancy, loan default, negative net
worth, voluntary exit after six loss months, closure after six dormant months); firing on trailing
revenue; steady monthly production as a comparison; productive capital as wearing vintages with an
output bonus, bought from owners' own funds behind a return gate and a three-month wage reserve; a
used-capital market at half book value. Every switch off is bit-identical to the earlier stages;
money, bank and capital identities are exact in every run.

- Survival stays far below real levels: 12-month survival 3% today, about 25% with the exit rule,
  against about 80%; median life 3–6 months. Tested cause: a wage ratchet (unemployment below the
  25% slack point keeps wages rising until the wage bill is about 99% of revenue) on owners who start
  with about two months of wages; switching the wage pressure off raises 12-month survival to 37%.
- The exit labels are partly mechanical: 96% of "bankrupt" firms owe no bank (the owner's household
  gap loan exceeds their money); 72% of "voluntary" exits were already dormant.
- Capital stays tiny (about 0.14 months of output, against 2–3 years): the three-month reserve leaves
  no budget, not the return gate (tested on one seed: 0.13 months with the reserve, 2.88 without).
  Most installed units are resold used units.
- Steady production sells fewer goods (508 against 731 a month): about a quarter of today's output is
  the unit made in the hiring activation.

Open for the owner: the wage-slack rule and owners' starting stake (the main causes of young-firm
death), household gap loans counted as firm bankruptcy, and capital plan B (investment loans and
credit-financed entry) on top of these findings.

**Stage 3 (firm survival, layers 1–2).** Spec `docs/superpowers/specs/2026-11-29-firm-survival-design.md`
(with Amendment 1), results `docs/results/11-survival-a.md`. Posted wages paid without a draw;
vacancies and firing on the marginal revenue of each worker at the node's trailing revenue per
unit; wage-directed search with reservation wages; vacancy raises, rigidity and a slack-free annual
reset; founders post what their first hire asks, at most the local mean; firm books (firm cash,
founding equity, owner draws and injections, a buffer that holds next month's payroll); exits on the
books (distress, solvent loss, solvent dormancy) with creditors paid pari passu; the profit pool
(Kalecki) as an exact monthly identity. Every switch off is bit-identical; money, bank, capital,
firm-cash and pool identities are exact in every run.

- The first run made survival worse (1-year 3% with the books, unemployment 69%). The final review
  traced it to five rule defects (an all-or-nothing hiring test, a one-month own price, no
  slack-to-wage channel, affordability blind to new revenue, full pay for a month not worked);
  Amendment 1 replaced them with no new parameter.
- After the amendment: 1-year survival 56.5% with the books (37.8% counting staffed firms), 54.8% in
  `wages`, against 22.9% under capital A's rules and 79.6% in the data; unemployment 16.7–19.4%; the
  economy is stationary and the Taylor gap is a fraction of a point (zero within the seed spread
  with the books).
- Still wrong: 5- and 10-year survival far too low, hazards do not fall with age, size barely grows
  with age, 87.6% of exits solvent (data about a third), founding stakes a median 3 wage-months,
  layoffs 15–16% of employment a month, no Phillips or Beveridge curve.

**Stage 3 (firm survival, plan B: layers 3–5).** Spec `docs/superpowers/specs/2026-11-29-firm-survival-design.md` (Amendments 2–4), results `docs/results/12-survival-b.md`. Adds the working owner (`working_owner`), hidden firm type θ with Kalman-filter learning (`firm_types`, `learning_exit`), customer capital (`customer_capital`), and occupational founding (`occupational_founding`). Every switch off is bit-identical and all identities stay exact.

- Hazards now fall with age and with size, and the solo share in `founding` hits the Census figure (79.4% vs. ~80%).
- Without a voluntary exit (`books_owner`, `types`), survival is near 100%; with the learning exit under pooled welfare (`learning`, `customers`, `founding`), almost all new firms close quickly (employer 1-year survival 22.0% in `founding`, labour-force u 39.3%) because pooled welfare paid 2.1 to 14.8 net wages per recipient.
- Open: constant returns with no fixed operating cost makes solo firms as productive per person as staffed firms.

**Stage 3 (public finance).** Spec `docs/superpowers/specs/2026-12-04-welfare-design.md` (with Amendment 1), results `docs/results/13-public-finance.md`. Replaces pooled welfare behind `PolicyConfig.public_finance` with unemployment insurance (50% of lost gross wage for 6 months), means-tested assistance (30% of mean net posted wage, 3-month asset test), a public employer, and government purchases funded by a trailing 12-month tax budget plus a 1/36 monthly treasury release.

- Employer survival in `founding_pf` jumped from 22.0 / 7.05 / 4.93% to 63.5 / 42.3 / 32.5% at 1 / 5 / 10 years (targets 79.6 / 50.6 / 34.7%) and labour-force u fell from 39.3% to 15.6%; however, restatement after `14-owner-credit.md` showed three `_pf` arms (`learning_pf`, `types_pf`, `founding_pf`) had run with credit-dead banks for the whole window in 4–5 of 5 seeds, and two more in 1–2.
- UI is 1.05 to 4.14% of GDP across the `_pf` arms (against 0.5–1%; `13-public-finance.md` ties its size to plan B's layoff churn, which is not measured), public employment 17.5 to 36.7% of jobs, treasury 5.79 to 7.17% of money, with rare shortfalls.

**Stage 3 (owner credit and bank resolution).** Spec `docs/superpowers/specs/2026-12-05-owner-credit-design.md`, results `docs/results/14-owner-credit.md`. Replaces three unrealistic credit rules behind default-off switches: `legal_form` (sole proprietors pay household instalments from firm cash; companies within MBCA §6.40 tests) with the closure guarantee, `self_employed_underwriting` (12-month track record on profit draws since founding; the equity part of a debt draw is a return of capital, not income for household credit or underwriting, per the spec's Amendment of 2026-12-06, under which the ladder was re-run; `12`–`14` were all re-run at commit 72f8c5b after the audit fixes of 977a0c6, and `10`–`14` again at commit a40b71b after fixes 3.1 and 3.3 of an outside review), and `bail_in_amount="recapitalise"` (restores the capital requirement instead of leaving failed banks at zero equity).

- From `_legal` onward, bank failures, failure episodes, zero-equity bank-months and credit-dead months all drop to 0 in all 16 bases, and lending restarts in the `_pf` arms whose banks were credit-dead; household write-offs fall and firm write-offs rise. The recapitalising bail-in is not triggered in the ladder; the slow test `test_organic_failures_recapitalise_keeps_banks_lending` shows it keeping banks lending at rung 0 of `books_pf`.
- With banks lending again, `founding_pf` employer survival is 54.7 / 31.3 / 18.0% at the top rung against 63.5 / 42.3 / 32.5% at rung 0 (beyond the seed spread at 10 years only), and labour-force u rises from 15.6% to 24.1%; `learning_pf` falls from 49.7 / 35.8 / 29.5% to 41.0 / 26.9 / 19.4% (beyond the spread at all three horizons). Most of both falls is at the first rung. Heads in `founding_pf` fall from 33.0% to 23.8% of agents; `14-owner-credit.md` does not recompute the 10–15% benchmark (heads ÷ (heads + workers)) for this arm.
- Loans stay small against the money stock: the `_pf` means are 5,357 coins at `_legal` and 4,264 at the top rung against 104,916 and 103,811 coins, and no bank fails or sits at zero equity from `_legal` on, so the banks are not stressed in the ladder.

Open for the owner: choose between (a) closing Stage 3 now by running the original inflation and money-entry experiments (`docs/superpowers/specs/2026-11-20-money-and-inflation-design.md`, Experiments B–F) before Stage 8, or (b) adding fixed operating cost + capital plan B (investment loans and credit-financed entry) first so credit demand becomes a material share of bank assets, followed by several banks layers 3–6 and then the inflation experiments.

### Gate B: the potential (decided)

**Decided, 2026-11-16.** The shopping rule is kept as it is. The potential that follows a
market's number of neighbours is therefore accepted as a feature of this model, and later
stages must read flow results with that in mind.

**Decided, 2026-12-12.** Returns were measured in stage 4c (`docs/results/16-swing-returns-noise.md`),
closing Gate B: money follows a market's productivity through shoppers chasing lower prices,
forming a standing pattern while the coin-return gap stays open (`x = 0.06012 ± 0.0088`,
`21.5` standard errors; R1 narrowed after the run to money and residents, with the employers shift
documented separately). The thesis wording in `docs/foundation.md` section 5 and the addendum in
`docs/fluid-audit.md` were updated to record what stages 4b and 4c settled. Stage 4d
(`docs/results/17-founders.md`) tried to give capital a route toward returns and stopped at its
pilot: founders could not see the gap well enough to chase it.

The two questions as they were originally put:

- Should the shopping rule stop favouring well-connected markets, for example by weighting each
  option so that a market's chance of being chosen does not grow with its number of neighbours?
  Then any potential that remains is economic. *(Decided 2026-11-16: kept as is.)*
- Should returns be measured and tested directly as a driver of flow? They never were. *(Closed
  2026-12-12: measured in stage 4c.)*

## The stages ahead

### Gate A: the price rule (decided)

**Decided, 2026-11-15.** The rule is kept and the default price sensitivity is lowered from 1
to 0.5. The options not taken were a smoothed price, and leaving the oscillation in place.

The sensitivity stays a dial, because stage 5 will want to turn it. The stage 2a experiment is
pinned to 1.0 so its report stays reproducible.

**Still owed.** The choice rests on a sweep with one seed per setting. The next stage starts by
repeating that sweep across several seeds to confirm that 0.5 is calm.

### Stage 2b: taxes, welfare, inheritance

**Purpose.** The first policy levers, with one treasury for the whole economy.

**Built.** Income tax (flat, with an optional higher band), wealth tax above an exemption,
welfare paid monthly either to everyone or to the unemployed, and inheritance: a monthly death
probability, an estate tax, and an heir who takes the rest and the firm.

**Checks.** Policies switched off give bit-identical results to stage 2a. Money including the
treasury is conserved. Known directions from the literature are tested as hypotheses, not
assumed: a flat wealth tax with equal payout should lower inequality; an estate tax should thin
the top tail.

**Questions it answers.** How much does each lever move inequality, mobility, unemployment and
output? Does the treasury, by collecting everywhere and paying everywhere, flatten differences
between markets?

**Size.** Small. The design exists.

### Stage 3: money creation and inflation

**Purpose.** Inflation as a policy parameter. This is where the economy stops being closed to
new money.

**Decisions, yours.**

- Simple issuance (new money appears by rule) or a bank layer with loans and debt. Issuance is
  far simpler; debt is what makes inflation redistribute between borrowers and lenders.
- Who receives new money first: everyone equally, the treasury, employers, or banks.

**Built.** A money-creation rate, an injection rule, a price index across markets, nominal and
real wealth tracked separately, and, if chosen, loans with fixed nominal repayments.

**Checks.** With output roughly constant, the price level should grow at about the rate of money
growth. With the creation rate at zero, results are identical to stage 2b.

**Questions it answers.** Who gains and who loses from inflation in this economy? Does it matter
where new money enters? Does moderate inflation raise or lower mobility?

**Size.** Medium with issuance, large with banks. Unreviewed literature here: the economists'
heterogeneous-agent monetary models.

### Stage 4: flow measurement

**Purpose.** Turn the recorded edge flows into the fluid picture: a potential at each market and
a circulating part that no potential explains.

**Built.** Monthly snapshots of who holds what. A decomposition of net edge flows into a downhill
part, giving each market a potential, and a circular part. The share of flow that is circular,
per month. Tests of the method on hand-made flows with known answers.

**Checks.** On a pure one-way chain the circular share is zero; on a pure loop it is one.

**Questions it answers.** Is the measured potential explained by prices and returns, as the
thesis proposes, or by something else such as how well-connected a market is? How much of the
economy's flow is circulation, and does policy change that share?

**Size.** Medium. This is the first test of the thesis itself, and it can fail: the potential may
turn out to be mostly about graph position.

### Stage 5: flow regimes and carrying capacity

**Purpose.** The project's central claim: each market has a carrying capacity, and flow relative
to capacity decides whether money stagnates, flows smoothly, or turns volatile.

**Built.** Shock experiments: inject extra spending into one market and record how price and
output respond over the following months. From those, a measured capacity that includes how fast
production adapts through hiring and migration. A load number per market. Sweeps over graph
density, graph asymmetry and price sensitivity.

**Checks.** The stage 2a cobweb boundary should reappear as a regime boundary. With one market,
the immediate price response must equal one over goods on sale, which is known exactly.

**Questions it answers.** Is one number per market enough to predict stagnation and volatility?
Does density matter, or only asymmetry, as the production-network literature suggests? Which
policies move markets between regimes?

**Size.** Large. Risk: capacity may not reduce to one number.

**Side track, optional.** Deriving a formal viscosity from agent rules and comparing it with the
measured capacity. Only worth doing if stage 5 shows a clean regime structure.

### Stage 6: firms, monopoly, economic systems

**Purpose.** The parameters that need real firms: monopoly power, and capitalism against other
systems.

**Decisions, yours.** Which systems to compare, and how each is written as rules. Candidates:
private ownership as now; worker-owned firms, where revenue is shared among workers; state firms,
where revenue goes to the treasury; mixtures.

**Built.** Several goods, with markets specialising and buying from each other. Increasing
returns, so large firms get more efficient. Entry barriers as a dial. Ownership and wage-setting
rules as switchable regimes.

**Checks.** With one good, constant returns and private ownership, results are identical to
stage 3. Firm sizes should follow the heavy-tailed distribution Wright and Axtell report.

**Questions it answers.** When does a market tip into monopoly? What does each ownership rule do
to output, inequality, mobility and stability?

**Size.** Large. Unreviewed literature: agent-based comparisons of economic systems.

### Stage 7: policy search

**Purpose.** Find the policy settings that make the economy dynamic and efficient, under the
plural definitions in the foundation document, and show the trade-offs between them.

**Decision, yours.** How much weight on each measure, or none: the default is to report the
trade-off frontier and let it be read, not to produce one winning number.

**Built, in order of cost.**

1. A sensitivity study: which parameters matter at all, across seeds.
2. A multi-objective search for the trade-off frontier.
3. Only if time-varying policy looks worthwhile: a learning policy-maker.

**Checks.** The search is first run on a case with a known answer, such as recovering the
yard-sale critical ratio. Every frontier point is re-run with fresh seeds. The frontier is
recomputed under changed definitions of "dynamic" and "efficient" to see whether conclusions
survive.

**Questions it answers.** The project's original question.

**Size.** Medium, given that a 60-month run takes a few seconds.

### Stage 8: write-up

**Done, 2026-12-12.** Synthesis report written in `docs/writeup.md` and thesis/questions updated
in `docs/foundation.md` against `01`–`17`.

A single document: thesis, model, results, what failed, what is left. The foundation document is
revised against what was actually found. Every stage report already exists, so this is assembly
and argument, not new work.

## Dependencies

```
1 baselines ──► 2a economy ──► Gate A ──► 2b policies ──► 3 inflation ──┐
                    │                                                    ├──► 6 firms, systems ──► 7 search ──► 8 write-up
                    └──────────► 4 flow measurement ──► 5 flow regimes ──┘
```

Stages 4 and 5 need only the stage 2a model, so they can run before or alongside 2b and 3. Doing
4 early is worth considering: it is the first real test of the thesis, and it is better to learn
that the potential picture does not hold before building three more stages on it.

## Risks, in order of how much they would change the plan

1. **The potential picture fails in stage 4.** Flow may follow graph position more than returns.
   Then the thesis is revised toward circulation and regimes, which do not depend on it.
2. **Capacity is not one number in stage 5.** Then regimes are described by response curves
   instead of a single load number.
3. **Model sprawl.** By stage 6 there are many dials. Each stage therefore has to reduce exactly
   to the previous one when its new dials are off, and that is tested.
4. **The search finds artefacts.** An optimiser will exploit any quirk such as the cobweb
   oscillation. This is why Gate A comes first and why frontier points are re-run.
5. **Unreviewed literature.** Monetary heterogeneous-agent models, circuit and stock-flow
   formalisms, and comparisons of economic systems have not been read. Each is read at the start
   of the stage that needs it.
