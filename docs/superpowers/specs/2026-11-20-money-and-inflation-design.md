# Stage 3 design: bank credit, money creation and inflation

Date: 2026-11-20. Status: draft for approval. Parent documents: `docs/foundation.md` (sections 7
and 8), `docs/roadmap.md` (stage 3). Evidence: `docs/reports/Bank credit and inflation in ABM.md`, from
five research strands in `docs/research_notes/Bank credit and inflation in ABM/`.

Tags: **[decided]** you said it. **[proposal]** my call, made from the evidence as you asked.
Evidence tags as in the report: **E** taken from evidence, **D** derived from evidence by a stated
calculation, **M** modelling choice.

## 1. Intent

Inflation becomes part of the model **[decided]**: the economy stops being closed to new money.
Money is created by a bank that lends, not printed by rule **[decided]**, and both firms and
households borrow, each channel with its own switch **[decided]**. The choices below are meant to
be realistic, taken from the evidence where it exists **[decided]**.

Questions the stage answers (roadmap): who gains and who loses from inflation in this economy;
whether it matters where new money enters; whether moderate inflation raises or lowers mobility.

## 2. Goals, non-goals, anti-goals

**Goals**

1. A bank layer whose accounting is exact and testable, switchable off with results bit-identical
   to today.
2. Wages and welfare that respond to prices the way the evidence says they do.
3. Answers to the three questions, with built-in results separated from behavioural ones.

**Non-goals**

- Several banks, interbank lending, contagion (upgrade path only).
- Housing, mortgages, collateral, physical capital.
- Interest on deposits (Dosi et al. pay none; see section 4).
- Changing Wright's firm rules other than the hiring and firing tests (see decisions 1 and 9).

**Anti-goals**

- Reporting a built-in result as a finding. Because price = month spending / goods sold, these
  follow from the rules and are reported as consistency checks only: money growth becomes
  inflation one-for-one; borrowers gain and money holders lose under fixed instalments; the
  real-wage dip equals the reset lag × inflation × (1 − pass-through); credit lowers closures
  because it fills the cash gap that defines a closure; first spenders gain within the month.
- Tuning the bank until results look right; calibration targets are fixed below, in advance.
- A bank that silently drains or creates money outside the stated identity.

## 3. Decisions

### 3.1 Made from the evidence **[proposal]**

| # | Question | Choice | Why |
|---|---|---|---|
| 1 | Wright's 23%/month firm closures against realistic credit | Keep Wright's firm rules. The bank judges each firm on its own cash flow (Caiani's test: last month's revenue minus wage bill against debt service), not on an average failure rate, so a firm that sells enough is bankable. The closure rate under credit is a primary **outcome**, compared with the no-bank run and with the observed 0.7–1.2%/month | Changing firm demography first would be a model change outside this stage; pricing off the 23% average would ration out nearly every firm (break-even near 30%/month). A per-firm cash-flow test is what the benchmark models use |
| 2 | Bank ownership | Private, owned by households in proportion to their money (Caiani); 60% of positive monthly profit paid out as dividends. A state-owned bank (payout to the treasury) is a switch | Realistic: banks are mostly privately owned. Payout keeps interest circulating |
| 3 | Bank failure (equity below zero) | The treasury recapitalises it to the capital floor, from its reserve then by a recorded money creation if the reserve is short; every event logged | What governments did in 2008; Dosi et al. One bank failing would take every account with it |
| 4 | Policy dial | A central bank with a Taylor rule on inflation and unemployment (Dosi: 1.1 and 1.1, target 2%/yr, smoothing 0.9). Plus a control arm: money issued by rule at a set rate to a chosen group (everyone, treasury, employers) | Realistic central banking; the report shows the rate has a weak channel here, so the issuance arm lets inflation be set directly and compared at the same money path |
| 5 | What the bank recovers at firm closure | A capitalist firm's account is its owner's money (stage 6 design), so the owner is liable up to the debt. Co-op loans are recovered from the co-op reserve, then written off. State firms do not borrow from the bank: the stage 6 treasury bailout already is their soft budget, unchanged | Follows the existing code; gives a realistic loss given default instead of near 100%; keeps the stage 6 state rules intact |
| 6 | Household credit | On, switchable **[decided]** | |
| 7 | Consumer loans used to found firms | The hiring test uses money net of consumer debt | Otherwise consumer credit silently becomes start-up finance and inflates the capitalist class |
| 8 | Welfare and tax thresholds under inflation | Indexed once a year to the price index (welfare amounts follow the treasury's take, which already rises with prices; the 500-coin progressivity threshold is reset each January) | Realistic (most tax brackets and benefits are indexed annually); leaving them nominal is an experiment |
| 9 | Wright's firing test under credit | Firing (F1) counts the unused credit line exactly as hiring does: a firm keeps staff it can pay from money plus line | If firing stayed cash-only, a firm would hire on credit and fire at its next turn, and credit would barely reach wages |
| 10 | Wage index of a new firm | A newly founded firm starts at the economy's current mean wage index (new hires are paid near market rates; E: new-hire wages are more flexible than incumbents'). Turnover therefore speeds pass-through; experiment C measures the combined effect, and reports turnover's share by also running with new firms at index 1 | The literal "start at 1" would collapse real wages through firm churn alone |
| 11 | Wright's average wage ⟨w⟩ under inflation | Every rule that uses ⟨w⟩ (hiring, firing, co-op income floor, marginal-revenue test, state wage) uses the economy-wide mean wage index × 50; a firm's own wages use its own index | Otherwise inflation alone would loosen hiring and firing |
| 12 | Switch for the wage and indexation rules | Their own switch, `price_response_enabled`, default off. It is on in every stage 3 arm, including the no-bank arm of experiment B, so arms differ only in the money channel. The bit-identity check is with everything off | The slack term moves wages even without inflation, so tying it to the bank would mix two changes |

### 3.2 The bank

| Parameter | Meaning | Default | Range | Basis |
|---|---|---|---|---|
| `bank_enabled` | Bank layer on or off; off reproduces today exactly | off | off/on | M |
| `capital_ratio_min` | Equity ÷ loans below which no new loan is granted | 0.08 | 0.03–0.105 | E: Basel |
| `capital_fragility` | β in total loans ≤ equity ÷ (ratio × (1 + β × bad-debt share)) | 1.0 | 0–2 | M: Dosi |
| `bank_equity_init` | Starting equity as a share of the money stock (a book entry, not coins) | calibrated so the steady capital ratio is near 0.18 | 0.01–0.1 | M: Caiani target |
| `bank_payout` | Share of positive monthly profit paid out | 0.6 | 0.3–1 | M: Caiani |
| `bank_owner` | Who receives the payout | households, by money held | households / treasury | M |
| `bank_tax` | Tax on bank profit | the existing profit tax | — | M |

No reserves (US requirement 0% since 2020; with one bank they do nothing). No deposit interest.
Fractional interest accrues per loan in integer milli-coins and is charged one whole coin at a
time, so every balance stays a whole number and nothing is lost to rounding.

**Accounting.** M is all coins held by agents, firms and the treasury, L the loans outstanding,
E the bank's equity. Every event keeps **M + E − L = M₀ + E₀** exactly: a loan raises M and L;
repayment of principal lowers both; interest moves coins from M to E; payouts and bank taxes move
them back; a write-off lowers L and E together; a recapitalisation raises E and is recorded as
money creation. This replaces today's conservation check, at zero tolerance, every month.

### 3.3 Firms

| Parameter | Meaning | Default | Range | Basis |
|---|---|---|---|---|
| `firm_credit_enabled` | Firms may borrow | on (when the bank is on) | off/on | decided |
| `firm_credit_cap` | Maximum debt as months of last month's sales | 1.5 | 0.5–6 | D: Dosi, overdraft evidence |
| `firm_loan_term` | Working-capital line, repaid from the next month's revenue, renewable | 1 month | 1–12 | M |
| `firm_pd_target` | Monthly default rate the cash-flow test is calibrated to | 0.004 | 0.002–0.01 | D: speculative-grade defaults |
| `firm_spread` | Loan rate over the policy rate, annual | 2 pp | 1–4 pp | D |
| `firm_risk_premium` | Extra spread from the break-even formula on the firm's estimated default chance | on | off/on | M: Dosi |
| `legal_cost` | Share of defaulted debt lost to resolution | 0.10 | 0–0.2 | M: Riccetti |

A firm pays wages from its own money first and borrows the shortfall. Wright's hiring and firing
tests use money net of consumer debt plus the unused credit line, against the mean wage (decisions
9 and 11).

**Repayment and default.** The line falls due after clearing, from that month's revenue and then
the owner's money. If the firm passes the cash-flow test, an unpaid balance is rolled into the next
month's line, within the cap. If it fails the test, the balance must be paid from the owner's money
now; whatever the owner cannot pay is a **default**: written off against bank equity plus the legal
cost, and the owner is barred from credit for `hh_credit_ban` months. The firm then continues or
closes under Wright's rules as usual. A firm default rate is defaults ÷ firms with a loan, per
month.

### 3.4 Households

| Parameter | Meaning | Default | Range | Basis |
|---|---|---|---|---|
| `hh_credit_enabled` | Households may borrow | on (when the bank is on) | off/on | decided |
| `hh_borrow_trigger` | Borrow when money is below this many months of expected income | 1 | 0.5–2 | M |
| `hh_debt_cap` | Maximum debt as months of expected income (wage, or welfare if unemployed) | 3 | 1–6 | E: Kaplan–Moll–Violante |
| `hh_dsti_cap` | Maximum instalments ÷ income for a new loan | 0.40 | 0.35–0.60 | E: EU caps |
| `hh_loan_term` | Fixed nominal instalments, months | 24 | 6–60 | E: Fed G.19 |
| `hh_spread` | Loan rate over the policy rate, annual | 10 pp (12% at a 2% policy rate) | 4–20 pp | E: G.19 personal loans 11.9% |
| `hh_chargeoff_months` | Missed instalments in a row before write-off | 3 | 2–6 | E: 90-day delinquency |
| `hh_credit_ban` | Months barred from credit after a write-off | 60 | 24–120 | M |

**Size and timing.** Once a month, before spending, an agent whose money is below
`hh_borrow_trigger` months of expected income borrows enough to bring it to `hh_borrow_target`
(default 2 months, range 1–3; M), cut down to fit both caps. Loans may stack within the caps.
Instalments are paid once a month, before spending; a missed instalment is one the agent's money
cannot cover.

At death the bank is paid first from the estate, then the estate tax applies to what is left, then
heirs; any shortfall is written off (E: US practice).

### 3.5 Wages and prices

| Parameter | Meaning | Default | Range | Basis |
|---|---|---|---|---|
| `price_index` | Spending-weighted mean of local prices, averaged over months | 3 months | 1–6 | E: Belgium, Luxembourg |
| `wage_reset_months` | Months between an employer's wage resets, staggered by founding month | 12 | 3, 6, 12 | E: ECB WDN, Barattieri et al. |
| `wage_indexation` | θ, share of the price rise since the last reset passed into wages | 0.6 | 0–1 | D: fitted to 2021–23 |
| `wage_catchup` | Weight on the accumulated real-wage shortfall at each reset | 0.4 | 0–0.5 | M |
| `wage_slack_beta` | Points of annual wage growth per point of unemployment above u* | 0.3 | 0.2–0.4 | E: Bank of Canada |
| `u_star` | Reference unemployment | the model's own long-run rate without the bank | — | M |
| `wage_floor` | No nominal cut at a reset unless the firm cannot pay | on | on/off | E: downward rigidity |

The month's price level is the spending-weighted mean of node prices, Σp²g / Σpg
(`money.price_level`). It equals coins per unit sold, Σpg / Σg, times one plus the squared
relative spread of node prices weighted by units, so it rises when prices spread although no
unit costs more. It stays the model's index (ruling T4; kept after the outside review of
2026-12-09, finding 3.2), and the experiments report coins per unit beside it
(`money.coins_per_unit`, `mean_unit_price`).

Each employer has a wage index, starting at 1 (a firm founded later starts at the current mean;
decision 10); wages are drawn from index × [10, 90], rounded to
whole coins. The state wage follows the economy-wide mean index. With no inflation every index
stays at 1 and nothing changes from today.

### 3.6 The central bank and the control arm

| Parameter | Meaning | Default | Range | Basis |
|---|---|---|---|---|
| `policy_rate_rule` | Fixed rate or Taylor rule | Taylor | fixed / Taylor | E: Dosi |
| `policy_rate` | Rate when fixed, and the neutral rate in the rule, annual | 2% | 0–6% | M |
| `inflation_target` | π* | 2%/yr | 0–10% | E |
| `taylor_gamma_pi`, `taylor_gamma_u` | Responses to the inflation and unemployment gaps | 1.1, 1.1 | 1–1.5, 0–1.5 | E: Dosi |
| `rate_smoothing` | ρ in rate = ρ × last + (1 − ρ) × rule, monthly | 0.9 | 0.7–0.97 | M |
| `issuance_rate` | Control arm: new coins a month as a share of money | 0 | 0–1% | M: roadmap |
| `issuance_target` | Who receives issued coins | everyone equally | everyone / treasury / employers | M: roadmap |

The policy rate is floored at 0.

## 4. Measures

Price index; inflation (monthly and annual); money stock, loans and bank equity; real wealth
(money net of debt, divided by the price index); share of firms and of households with a loan;
debt-service ratios; firm and household default rates; write-offs; firm closure rate; class shares;
unemployment; output per head; Gini and top-1% share of real net wealth at the fixed point of the
month used since stage 2b; mobility at one, three and six months; gains and losses by wealth
decile and by class, measured against a paired run with the same seed and no inflation.

## 5. Checks and calibration targets

**Code checks (must hold exactly):** the accounting identity every month; bank off is
bit-identical to today (both seeded-regression tests unmodified); a full-surprise 5 points of extra
inflation for 10 years cuts a nominal position's real value by about 39%; issuance arm with steady
output: price growth ≈ money growth.

**Calibration targets (fixed now; landed inside or explained):** firms with a loan in a month
15–40%; firm loan default 0.35–0.45%/month; households with debt 28–45%, rising with income;
debtors' median debt-service ratio 10–15%, share above 40% about 5–7%; household write-offs
0.25–0.4%/month; real wage after a one-off price shock bottoming at about half the shock near 12
months and recovering in 24–36 months; inflation persistence 0.4–0.7; capitalist closure rate under
credit reported against 0.7–1.2%/month.

## 6. Experiments

A. **Checks** above, five seeds.
B. **Credit against no credit:** bank off, firm credit only, household credit only, both; five
   seeds; the scorecard of section 5 and the stage 6 measures.
C. **Wage rule:** a one-off price shock (an issuance pulse) to test the real-wage dip and
   recovery against the target; resets every 3, 6 and 12 months.
D. **Where new money enters:** record the credit run's money path, the net monthly change in M
   (new loans − principal repaid − interest + payouts and bank tax + recapitalisations), then deliver
   the same path with the bank off by issuance to everyone, the treasury and employers. In a month
   where the path is negative, coins are withdrawn equally from the same group, capped at each
   agent's money. Compare gains and losses, mobility and class shares after prices settle. No
   published agent model has made this comparison.
E. **Inflation dial:** inflation target from 0 to 10%/yr under the Taylor rule, and issuance rate
   from 0 to 1%/month; who gains and loses, and mobility. If the rate fails to steer inflation,
   that is reported as a finding.
F. **Credit cycles:** whether credit to output, defaults and prices show endogenous cycles, judged
   by the stage 5 boundary rule.

## 7. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| 1 | Money issued by rule | Medium build, answers the entry-point question; no debt, so the main redistribution channel is missing | Kept as the control arm |
| 2 | One lending bank with firm and household credit | Large build; carries the debt channel the evidence says matters most; testable by one identity | **Chosen [decided]** |
| 3 | Several banks with interbank market | Contagion and competition; much larger, not needed for the stage's questions | Rejected for now |

## 8. Known limits

- One bank: no competition, contagion or interbank market.
- No collateral or physical capital, so recoveries rest on the owner's money only.
- The rate's channel into hiring is weak (about 0.3% of a wage on a one-month loan); credit acts
  mostly through who is granted a loan.
- Several defaults are modelling choices without a source (catch-up weight, credit ban, starting
  equity, payout share, rate smoothing); they are swept, not trusted.
- The 60% wage pass-through is fitted to one episode and must pass experiment C.

## 9. Left to the builder

The order of the bank's monthly events within the existing month (lending before wages, repayment
after clearing); the calibration run for starting equity and u*; the exact form of the cash-flow
default test, following Caiani et al.; where to store loans (arrays per agent and per firm).
