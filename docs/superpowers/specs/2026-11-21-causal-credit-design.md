# Stage 3 addendum: causal credit

Date: 2026-11-21. Status: draft for approval. Parent documents:
`docs/superpowers/specs/2026-11-20-money-and-inflation-design.md` (the stage 3 design, built as
plan 3a on branch `money-inflation`) and the root-cause investigation of that build,
`.superpowers/sdd/2026-11-20-money-and-inflation-3a/rootcause-report.md` (summarised in section 2).

Tags: **[decided]** you said it. **[proposal]** my call. Evidence tags: **E** evidence, **D**
derived, **M** modelling choice.

## 1. Intent

Plan 3a built the bank exactly as designed, and credit failed: the bank lends almost nothing
after the first months. The project owner's rule for fixing it **[decided]**: no forced behaviour.
No top-ups to a set level, no quotas, no orderings chosen to make numbers come out right. Each
change gives agents or the bank a behaviour that real ones have, so that results follow causally.

The order of work **[decided]**:

1. **This addendum:** the causal fixes, with one bank, each behind its own switch, measured one at
   a time.
2. **Next:** several banks, with bankruptcy and entry of new banks, and rescue only as a policy
   dial (let a bank fail as Lehman Brothers was, or rescue it as in 2008).
3. **Later, if step 2 shows failures matter:** lending between banks and contagion.

## 2. What the investigation found

Measured on the plan 3a build, one cause at a time (full numbers in the root-cause report):

| Cause | Evidence | Effect |
|---|---|---|
| Wages arrive only when the employer happens to be activated | 9% of employed workers have 3+ months in a row with no wage, which is the charge-off rule; written-off borrowers earned 13.8× their instalment over the prior 6 months | Monthly pay cuts household charge-offs by 74% |
| Households spend with nothing kept back for instalments | At a missed instalment the agent holds a median 0.2 of what is due | Keeping the instalment back cuts charge-offs by 59% |
| Lending on one lucky month | Borrowers earn 0.51 of the income used to lend over the next 6 months | Smoothing income cuts charge-offs by 30% |
| Firm loans due in the shortfall month and rolled only on that month's cash flow | 79% of firm defaults are live firms; the bank's default estimate is 700× too low (0.04% predicted, 28.5% realised) | Trailing-month tests halve firm losses |
| Wright's own firm churn | Closures 15–27%/month, median firm life 3–4 months; owners spend the firm's wage money as their own | A loss floor of about 4.5% of firm lending; keeping payroll apart cuts closures 27% → 19% |
| Recapitalisation to 8% of loans | With loans at 0 the target is 0: equity and lending stay at 0 for good | An absorbing state |
| Dividends out of unpaid interest | Capitalised interest is 0.4–1.3× the interest actually paid | Coins created from loans that are not paying |
| Retained profit with no target | Once losses fall, equity sticks near 150,000 of 200,000 coins | Money falls to about 90,000, unemployment 61–66% |
| Borrowing on nominal income with nothing to anchor it | Spending raises income, which raises the next loan | Once losses fall, credit and prices grow without bound |

Bank capital size is not a cause: 33 times more starting equity changes the loss rate not at all.
Revenue does reach a firm before its loan falls due. Firms are not loss-making on average (revenue
is 2.2 times the wage bill).

## 3. Goals, non-goals, anti-goals

**Goals**

1. Each cause above gets a behavioural remedy, behind its own switch, so its effect can be measured
   alone and in combination.
2. With every switch off the model is bit-identical to today (both seeded-regression tests
   unchanged), including the two changes to Wright's rules.
3. A cumulative measurement: credit indicators against the stage 3 calibration targets as the
   switches are turned on one at a time.

**Non-goals**

- Several banks, lending between banks, contagion (steps 2 and 3).
- Bank staff or bank purchases as agents (real banks spend about 55% of revenue on costs; here the
  payout rule returns surplus instead, see 4.6).
- Tuning any parameter to hit a target.

**Anti-goals**

- A rescue, top-up, quota or ordering whose only purpose is to make credit work.
- Reporting the effect of a switch as a finding about credit when it is a change to Wright's
  economy; the two Wright switches are measured first with the bank off.

## 4. The changes

### 4.1 Monthly payroll (Wright change, switch `monthly_payroll`, default off) **[proposal]**

**Real behaviour:** employers pay wages on a payroll calendar, once a month per employee, not per
random encounter (E: monthly and fortnightly pay periods are the norm).

**Rule:** each employer pays each employee once a month, at one activation slot drawn for the
employer at the start of the month from the month's activation sequence. Wright's hiring (H1) and
firing (F1) stay at every activation. If the employer is never activated that month, the payroll
slot is still drawn and the wages are paid there. New random draws happen only with the switch on.

It applies to every wage-paying employer: capitalist and state firms (a state firm's bailout draw
and any firing for lack of cash happen at its payroll slot). A firm founded during the month gets
its slot among the activations left in the month, or at month end if none are left **[proposal]**.

**Measured first with the bank off**, as a change to Wright's economy (the investigation found
unemployment 25.4% → 28.7% and capitalist share 19.3% → 21.6%).

### 4.2 Payroll kept apart from the owner's spending (Wright change, switch `owner_keeps_payroll`, default off) **[proposal]**

**Real behaviour:** a firm's working capital is not the owner's spending money (E: firms are separate
entities; owners draw a salary or dividends, not the wage fund).

**Rule:** when a capitalist owner is drawn to spend in E1, the upper bound of the amount is its money
minus staff × ⟨w⟩ (floored at 0). Nothing else changes. Measured first with the bank off.

### 4.3 Committed outgoings first (switch `hh_reserve_instalments`) **[proposal]**

**Real behaviour:** households pay committed outgoings (rent, instalments) before discretionary
spending.

**Rule:** for an agent with household loans, E1's upper bound is its money minus the next month's
instalments (floored at 0); this month's are already paid at step 4, before any spending (amended
2026-11-21 during the build). Agents without loans are unaffected, so the switch cannot change the
model with credit off.

### 4.4 Lending on income and cash flow over time (switches `smooth_underwriting`, `hh_smoothing_trigger`) **[proposal]**

**Real behaviour:** lenders verify income over months (E: a year of payslips or tax returns);
working-capital lines are revolving facilities reviewed periodically, and covenants are tested on
trailing 12-month figures; borrowing is limited by verified income, and arrears stop new credit.

**Rules:**

- **Underwriting window** `underwriting_months` = 12 (range 3–12; M with E support). Household
  expected income, and a firm's sales and wage bill for the line and the rollover test, are trailing
  means over the window. Months before a firm was founded, or before an heir's start, count as
  zero: a borrower with no track record has no verified income, so credit grows with its history
  (E: lenders require time in business and an income history). Amended 2026-11-21 during the build,
  replacing "over the months available", which let a one-month-old firm borrow on its founding month.
- **Firm rollover:** a live firm that passes the trailing-window test rolls its unpaid balance; one
  that fails pays from the owner's money and defaults on the rest, as now.
- **Borrowing to smooth a shortfall** (switch `hh_smoothing_trigger`): real households borrow to
  bridge a temporary fall in resources against the income they expect, not whenever cash is low
  (E: permanent-income and consumption-smoothing behaviour). An agent borrows only when its money is
  below its trailing-mean income and this month's income is below that mean; the loan covers the gap
  to the trailing-mean income, within the caps. This replaces the reflex trigger, which the
  investigation found makes borrowing routine and feeds the credit spiral. (A "real income" anchor
  was considered and dropped: lenders verify nominal income, and in this model the price index moves
  with nominal income, so the anchor would not damp the spiral.)
- **No top-up:** an agent with a household loan outstanding, or any missed instalment, does not
  take a new loan.

### 4.5 Interest counted when paid (switch `cash_interest_income`) **[proposal]**

**Real behaviour:** banks stop recognising interest income on loans 90 days or more past due
(E: non-accrual rules; IFRS 9 stage 3).

**Rule (real non-accrual):** interest a borrower fails to pay is no longer added to the loan's
principal or to the bank's equity. It is held per loan as "interest in suspense": owed by the
borrower (it counts in the borrower's debt for caps and at death) but outside the bank's balance
sheet, so the identity M + E − L is unchanged by it. When suspended interest is later paid, the coins
move from M to E as income then. At a write-off only the principal is a loss; suspended interest is
cancelled, never having been income. Profit for tax and payout is interest received in coins.

### 4.6 Dividends above a target (switch `payout_above_target`) **[proposal]**

**Real behaviour:** banks hold capital at a target above the regulatory minimum and return what is
above it to shareholders; regulation also sets a minimum absolute capital for a bank to operate
(E: Basel target ratios; EU minimum initial capital of €5 million, Directive 2013/36/EU, article 12).

**Rule:** the target is the larger of `capital_target_ratio` × loans (0.18; E: Caiani's target
ratio) and the bank's founding capital (the minimum absolute capital). Below the target the bank pays
nothing and retains its profit (E: Basel's conservation buffer restricts distributions by banks below
their buffer). Above it, the bank pays out all equity above the target each month. Under this switch
`bank_payout` is not used. A bank with equity between 0 and the target keeps operating and rebuilds
capital from its own profit; it fails only when equity falls below 0.

### 4.7 Bank failure without rescue, and investors who choose to recapitalise (switch `bank_failure`: `"recapitalise"` | `"bankrupt"`)

**Real behaviour:** a failed bank's shareholders are wiped out and its creditors take the loss
(Lehman Brothers); in a resolution the bailed-in creditors receive the new shares (debt-to-equity
conversion). New capital comes from investors who choose to buy shares when they expect a return;
right after a crisis they often do not, and credit is scarce for a while.

**Rules under `"bankrupt"`** (the owner chose investor choice, 2026-11-21 **[decided]**; the details
are **[proposal]**):

- **Share register.** The bank has a fixed register of shares per agent. At the start of a run it is
  set from households' money at month 0; shares pass to heirs at death. Payouts are split by shares,
  replacing today's split by money held.
- **Failure.** When equity falls below 0, existing shares are cancelled and the loss is borne by the
  bank's creditors, the holders of money: every agent's money, firm cash and the treasury are cut in
  proportion to their holdings until equity is 0 (a bail-in; E: Caiani's rule; the 2013 Cyprus
  resolution). The creditors receive the new shares in proportion to what they lost. The bank keeps
  its loans and carries on with equity 0.
- **Recovery from its own profit.** Below its target the bank retains all its cash profit (4.6), so
  interest paid on its remaining loans rebuilds equity and lending room over time.
- **Investors.** Each month in which equity is below the target, households may buy newly issued
  shares. They do so only if the bank's expected return on equity, its cash profit over the last 12
  months divided by its equity at the start of that window, beats the return on holding money, minus
  the inflation rate over the same 12 months (money pays no interest). When it does, households buy
  in order of wealth, each putting in at most `invest_share` (0.2; M) of its money above 3 months of
  its trailing income, until equity reaches the target or no investor is left. Each coin invested
  moves from the investor's money to equity and buys shares at the current equity per share (at
  equity 0, at one share per coin).
- Every movement uses existing coins, so the identity holds with no money created.

`"recapitalise"` keeps today's treasury rescue as a policy dial for comparison.

## 5. Measurement

**A. Wright switches with the bank off:** today's model against 4.1, 4.2 and both; five seeds;
class shares, unemployment, firm closure rate and life, wage-income lumpiness.

**B. Cumulative credit ladder:** with both credit channels on and the bank-failure rule of 4.7
from the first rung (so that no rung measures today's recapitalisation trap instead of its own fix;
the rescue rule is reported as a separate dial), add the switches one at a time in the order 4.1,
4.3, 4.4 (smoothing, then the smoothing trigger), 4.2, 4.5, 4.6, and also each alone; five seeds; at each rung, the
stage 3 calibration targets (firms with a loan 15–40%; firm default 0.35–0.45%/month; households
with debt 28–45%; household write-offs 0.25–0.4%/month; median debt-service ratio 10–15%), plus bank
equity, money stock, price index, unemployment and the number of bank failures. Each rung's change
is reported against the rung before it, with seed spread. Nothing is tuned between rungs.

## 6. Approaches considered

| | Approach | Verdict |
|---|---|---|
| 1 | Behavioural fixes, each switchable, measured one at a time | **Chosen [decided]** |
| 2 | Calibrate today's rules (bank caution, rates, caps) until targets are met | Rejected: tunes symptoms, keeps the causes |
| 3 | Treasury tops up, firms borrow before households, fixed lending shares | Rejected **[decided]**: forced behaviour |
| 4 | Several banks first | Deferred **[decided]**: every bank would fail for the same causes |

## 7. Known limits

- One bank still: a failure closes the only bank for a month and its creditors are everyone.
- The underwriting window and founding capital are modelling choices with evidence for their form,
  not their exact values; both are swept.
- Wright's firm churn remains the floor on firm losses unless 4.2 changes it enough.

## 8. Left to the builder

Where each new switch lives (MoneyConfig for the credit ones; the Wright switches beside the
existing economy or system settings); the trailing-window data structures; the exact point in the
month where a failed bank is closed and the new one founded.
