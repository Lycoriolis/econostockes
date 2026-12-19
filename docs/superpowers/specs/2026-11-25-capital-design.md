# Stage 3 design: capital, investment and firm survival

Date: 2026-11-25. Status: draft for approval. Parent documents: the stage 3 designs
(`2026-11-20-money-and-inflation-design.md`, `2026-11-21-causal-credit-design.md`,
`2026-11-24-several-banks-design.md`) and results `docs/results/08-credit-causes.md`,
`docs/results/09-several-banks-a.md`. Evidence: `docs/reports/Capital and credit demand for the ABM.md`
(four research strands in `docs/research_notes/Capital and credit demand for the ABM/`). Its parameter
tables are binding for every default and range; this document names the mechanisms and choices.

Tags: **[decided]** you said it. **[proposal]** my call from the report, as you approved the package
of nine choices (2026-11-25). Evidence tags E/D/M as in the report.

## 1. Intent

Make credit demand and firm survival realistic through causes **[decided]**: firms die today
because they own nothing they could lose, so loans stay small (about 9% of bank assets) and banks
cannot become fragile. Add productive capital that firms buy, finance and can lose, and replace
Wright's closure rule with bankruptcy and voluntary exit. No forced behaviour **[decided]**.

## 2. Goals, non-goals, anti-goals

**Goals**

1. Capital, investment, investment loans and a causal exit rule, each behind its own switch; with
   every switch off the model is bit-identical to today (all fingerprints and pins).
2. Measured against the report's validation table: survival curve (about 80% / 50% / 33% at 1 / 5
   / 10 years), exit hazard falling with age, investment share of output, lumpiness, capital-output,
   loans' share of bank assets, startup financing mix.
3. Results labelled built-in or genuine as the report's table says.

**Non-goals**

- Housing (optional, later); a durable good is step 6 and may be planned separately.
- A separate capital-goods sector; a fixed number of firms.
- The bills regime, runs and interbank market (still deferred).

**Anti-goals**

- Fitting dormancy or patience parameters to hit closure targets (they are swept, never fitted).
- Reporting built-in ratios (loans' share of assets, investment share, capital-output) as findings.

## 3. Decisions **[proposal]**, approved as a package

| # | Question | Choice |
|---|---|---|
| 1 | Wright's "last worker leaves" closure | Replaced, behind a switch: a firm closes on bankruptcy (net worth < 0 or a missed instalment) or by the owner's choice when liquidation is worth more than going on; a firm with no staff may stay dormant |
| 2 | Random (Poisson-like) monthly output | Kept, with steady monthly production as a separate comparison arm |
| 3 | Technology | Backward-compatible: a worker makes 1 unit; capital raises output per worker up to 1.5 at full capital (25 units per worker); a firm that never invests is unchanged |
| 4 | The capital good | Units of the one good, bought on the local market and kept installed (non-perishing) |
| 5 | Number of firms | Endogenous: founded and closed by agents, so Wright's classes still emerge |
| 6 | Benchmark | Employer firms (US BDS/BED), not all enterprises, since the model has no self-employment |
| 7 | Bank scale for the capital stage | 3 and 5 banks (the 25% exposure cap would bind at 10); 10 as a comparison |
| 8 | Price drift from credit-created money | Accepted and labelled mechanical; the spending rule is not changed |
| 9 | Durables and housing | A durable good later (step 6); housing optional after that |

## 4. Mechanisms (parameters in the report's tables)

- **Capital:** installed units of the good; each unit fails with probability 0.94% a month (BEA
  machinery); bought units start producing next month.
- **Production:** output per worker = 1 + 0.5 × min(capital per worker / 25, 1), keeping the
  existing randomness of output (arm 2 makes it steady).
- **Investment:** toward a capacity utilisation target of 0.8, only when capital falls 20% below
  target (lumpy, as in plant data).
- **Financing:** internal funds first, keeping 3 months of wage bill as a buffer; the rest from a
  60-month investment loan with equal principal repayments, loan-to-value 0.7 on the capital bought;
  banks underwrite on trailing cash flow (the existing register and exposure cap apply); a
  repossessed unit sells at half its book value.
- **Firing and exit:** firing works from trailing revenue rather than this month's cash; a firm
  with no staff may stay dormant; closure by bankruptcy or voluntary liquidation as in decision 1;
  on closure capital is sold (fire sale) to pay creditors in the existing order.
- **Entry with credit (step 4):** a founder may finance starting capital with an investment loan,
  subject to the same underwriting.
- **Durable (step 6):** a postponable purchase bought with 68-month instalment loans; details in a
  later plan.

## 4b. Calls settled after the design check **[proposal]**

| # | Question | Call |
|---|---|---|
| a | A firm's first purchase (no capital yet) | The investment test uses an expected return: the output bonus of one unit valued at the last local price, less wear, against the loan rate; the monthly growth cap applies only once a firm holds capital, so the first order can reach the target |
| b | Who buys fire-sold or repossessed capital | A used-capital market: firms that want to invest buy used units first, at the fire-sale price (half book value), from the creditor or receiver; unsold units are offered again each month and scrapped after 12 months unsold, recovering nothing |
| c | A capitalist firm's net worth | The owner's money minus the owner's household debt, plus capital at book value, minus firm debt. The spending cap (existing `_spend_cap`) also reserves the 3-month wage buffer and the next instalment, extending the approved "owner keeps the payroll" behaviour |
| d | Firing for a new firm | Firing compares staff with what the firm's trailing revenue (averaged over the months the firm has existed, at least one) plus its cash can pay; the 3-month buffer does not count in firing; hiring keeps Wright's test on credit money |
| e | A dormant firm | A firm with no staff keeps its capital, debt, age and record; its owner counts by their own labour status (employed elsewhere or unemployed, so welfare-eligible) and may take a job; when it hires again it is the same firm, not a new founding |
| f | Missed instalment | An investment-loan instalment unpaid after the firm has used its cash and its working-capital line (which may cover instalments, as overdrafts do); a default on the working-capital line under today's rule also counts; a rollover does not |
| g | Co-ops and state firms | Unchanged in this stage: capital and the new exit rule apply to capitalist firms; the asymmetry is stated in any system comparison |
| h | Banking base for every step | Layer 2 with 5 banks (natural regime), the report's default; 3 and 10 banks as comparisons in step 3; the one-bank rung-7 run is kept only as the regression check |
| i | Investment loan above the exposure cap | Funded up to the main bank's room, then the second lender (existing rule); any remainder shrinks the order (rationing); no syndication |
| j | Target capital | Target capital = 25 units per worker × expected staff (where the output bonus stops growing), so no units sit idle by design |
| k | Taxes | Wear and loan interest are deducted from taxable profit; capital is outside the wealth and estate taxes in this stage (a stated limit) |

## 5. Build order: six switched steps, each with a regression at the causal-credit top rung

0. Measurement only (survival by cohort, hazards by age, investment, capital, nominal output).
1. The new exit and firing rule, without capital; steady production as a separate arm.
2. Capital financed from internal funds only.
3. Investment loans, at 3, 5 and 10 banks.
4. Credit-financed entry.
5. (Reserved for the durable, step 6 in the report; planned separately.)

Runs: 360 months with the first 120 discarded, five fresh seeds (capital lasts about 106 months,
loans 60).

## 6. Built-in versus genuine (binding for the write-up)

**Built in:** loans' share of bank assets (an identity in the natural regime), the investment share,
capital-output, how often firms do not invest, the price drift, and the fall in closures once
dormancy is allowed.

**Genuine:** the shape of the survival curve, whether hazards fall with age and net worth without an
age term, size rising with age, the share of investment in spikes, the startup financing mix, the
share of firms applying for loans, investment volatility, how credit moves with the cycle, whether
banks stay solvent.

## 7. Known limits

- One good serves as both consumption and capital, so there is a single price.
- No self-employment; no separate capital sector.
- Several parameters (dormancy patience, liquidation rule, loan-to-value, investment-loan maturity)
  lack sourced values; they are swept.
- Wright's class shares will move with decision 1's switch on.

## 8. Left to the builder

Where capital and investment state live; the exact month steps for investment (after clearing) and
capital failure; how the fire-sale price is applied in whole coins; how liquidation value is
estimated for the voluntary-exit test.
