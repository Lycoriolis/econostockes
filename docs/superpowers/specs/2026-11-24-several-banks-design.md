# Stage 3 design: several banks

Date: 2026-11-24. Status: draft for approval. Parent documents:
`docs/superpowers/specs/2026-11-20-money-and-inflation-design.md`,
`docs/superpowers/specs/2026-11-21-causal-credit-design.md` and the results
`docs/results/08-credit-causes.md`. Evidence: `docs/reports/Several banks for the ABM.md` (from five
research strands in `docs/research_notes/Several banks for the ABM/`). Its parameter tables are the
binding source for every default and range below; this document names each mechanism and the
choices around it.

Tags: **[decided]** you said it. **[proposal]** my call, taken from the report's recommendations
as you asked ("as realistic as possible"). Evidence tags E/D/M as in the report.

## 1. Intent

Several banks, so that one bank can fail on its own while others keep lending, as Lehman Brothers
did **[decided]**. As realistic as possible and causal: no top-ups, quotas or orderings imposed to
make numbers come out right **[decided]**. Interbank lending and contagion come last in the build
order **[decided]**.

## 2. The structural finding, and the regime chosen

Almost all of the model's money is outside money from the start (agents' 100 coins each), not
money created by lending. Split across banks, that money is reserves of about 94% of deposits,
against about 15% in the US; loans are about 9% of deposits; bank equity is about 37% of loans.
Such banks cannot run short of reserves, so settlement, liquidity rules, runs and an interbank
market would never act (report, first section).

**Decided (first):** build both regimes, bills as the main arm. **Revised (2026-11-24,
decided):** a check of this design found that treasury bills are as liquid as reserves: real bills
are top-quality liquid assets that a bank can sell or borrow against at par almost at once, so
reserves plus bills stay at about 94% of deposits and the bills regime would be as inert as the
natural one. Making bills hard to sell only so that shortages appear would be forced behaviour.
Banks become fragile when loans dominate their assets, which depends on how much households and
firms borrow (the stage-3 open questions). So this design builds **layers 0–4** now, in the
natural regime, and defers the bills regime, runs that drain liquidity, and the interbank market
(layers 5–6) until credit demand has been addressed. Reserves pay no interest.

## 3. Goals, non-goals, anti-goals

**Goals**

1. Per-bank books that keep the money identity exact, with a per-bank identity
   R_b + L_b + B_b = D_b + A_b + E_b every month.
2. With one bank, results bit-identical to today.
3. Each mechanism behind its own switch, built in the seven layers of section 6, each measured
   against the report's checks.
4. A Lehman experiment: the failure of the largest bank under each resolution and rescue setting.

**Non-goals**

- Changing the household and firm credit rules of the causal-credit stage (they stay as built).
- Bonds or other bank liabilities beyond deposits, advances and equity (so the EU bail-in waterfall
  is simplified; the report notes it).
- Tuning any parameter to hit a target.

**Anti-goals**

- Reporting stability as a finding when it follows from ample reserves or high capital (the
  report's "mechanical versus genuine" table is binding for the write-up).
- Any rescue, top-up or ordering whose only purpose is to keep banks alive.

## 4. Decisions

| # | Question | Choice | Tag |
|---|---|---|---|
| 1 | Reserve regime | Natural regime now; bills regime deferred with layers 5–6 (section 2) | **[decided]** |
| 2 | Bank leverage | Two arms: today's founding capital (3% of M₀), and capital at 8–18% of the expected loan book; failures reported under each | [proposal] |
| 3 | Proceed before the stage-3 open questions (firm churn, tiny loans) | Proceed on the causal-credit top rung; report each bank's share of losses from firm defaults | [proposal] |
| 4 | Deposit insurance | EU-style guarantee with cover at the 99th percentile of household balances, funded by risk-based premiums toward 0.8% of covered deposits; no insurance and 90% coinsurance as run arms | [proposal] |
| 5 | Treasury account | At the central bank: taxes, welfare and bill interest move reserves; the treasury is no longer bailed in | [proposal] |
| 6 | Default resolution | Purchase and assumption by the least-cost healthy bidder (95% of real failures); today's bail-in and liquidation as arms | [proposal] |
| 7 | Rescue | A dial: none (default), assisted sale, open-bank recapitalisation, bridge bank, and a size threshold; the Lehman experiment sweeps all | [proposal] |
| 8 | Number and footprint of banks | 10 banks: 2 national (all nodes) and 8 regional (home node plus neighbours); sizes emerge and are checked against the EU top-5 share (about 69%); 3 and 5 banks as checks | [proposal] |
| 9 | Interbank market | Deferred (layer 6); when built: one-month loans, 25% cap, Eisenberg–Noe clearing | [proposal] |
| 10 | Interest on base money | None on reserves; when the bills regime is built, bill interest is paid by the treasury before welfare | [proposal] |


## 4b. Calls settled after the design check **[proposal]**

| # | Question | Call |
|---|---|---|
| a | Calibration | Allowed only for behavioural parameters with no sourced value (switching intensity, risk penalty, run-signal noise): fitted to the report's targets on separate calibration seeds, results measured on fresh seeds, both documented. Nothing else is fitted. |
| b | New banks | Households charter a bank when incumbents' 12-month return on equity beats a cost of equity of 10% a year (M, with evidence for its size); the entrant's capital is 8% of its planned assets. A bank with no lending room for 12 months is merged into a healthy one. |
| c | Failure test | Equity < 0, or out of reserves and collateral. The leveraged arm's capital is 8–18% of the bank's expected loan book = the rung-7 mean loan stock × the bank's deposit share. |
| d | Main-bank knowledge | A firm's main bank prices its loans with the firm's own repayment record with that bank; other banks add a premium for having no record. Pricing only; this extends the stage-3 credit rules by design. |
| e | Second lender | A credit register: a second bank sees the firm's total debt when sizing its line (as with the EU's AnaCredit), so a refused firm cannot double its credit. A bank's exposure to one borrower is capped at 25% of its equity. |
| f | Month 0 | Each agent starts at a bank drawn uniformly among the banks reachable from its node; each bank's shares are held by its own depositors in proportion to their money; investors may buy shares in any bank. Concentration is labelled partly mechanical (footprints). |
| g | Runs | Their own switch, live in any regime; in the natural regime with near-universal cover they are expected to be near zero. (Liquidity-draining runs belong to layer 5.) |
| h | Deposit cover | A fixed number of coins, the 99th percentile of household balances at month 60 of a stored calibration run, indexed yearly by the price index. The guarantee fund comes in layer 0 with the new bail-in rule. |
| i | Treasury | Banks at the central bank; bill interest, when bills exist, is paid before welfare. |
| j | Lehman shock | A demand shock to the largest bank's home nodes (the stage-5 demand dial), so losses arise through its borrowers; loans are kept. |
| k | Below a liquidity target | A bank raises its loan rates (a price, not a quota); in layer 2 the deposit-rate rule uses the bank's funding gap (loans and net outflows against deposits) as its signal. |

## 5. Mechanisms (parameters in the report's tables)

- **Choice and switching:** each household and firm holds its money at one bank within reach of
  its node. It reviews the choice in about 2.4% of months, and always on a trigger (credit refused,
  its bank in resolution, a move); on review it compares about three reachable banks by deposit
  rate, safety signal and distance, calibrated to 3–5% switching a year. A firm has one main bank;
  it adds a second only after being refused credit. The main bank knows the firm's repayment
  record; other banks see only its public figures.
- **Deposit rates:** a bank below its liquidity target raises its deposit rate by a small step,
  one above lowers it (Caiani's rule); the pass-through from the policy rate emerges.
- **Settlement:** every payment posts to deposits at once; payments between banks are recorded in
  a clearing ledger and settled net in reserves at month end. A bank short of reserves uses its
  excess, then sells bills, then borrows at the standing facility at policy + 0.25 pp against
  collateral (bills, or loans with a haircut); a bank out of collateral is illiquid and goes to
  resolution.
- **Liquidity rule:** a one-month liquidity coverage ratio (reserves + bills ≥ 5% of insured and
  10% of uninsured deposits). A bank below it raises its deposit rate and slows new lending.
- **Runs:** in the bills regime only, depositors with uninsured balances move them to another
  bank when the expected loss (perceived failure probability × loss given failure × uninsured
  balance) exceeds a switching cost, judging from the bank's public figures, private noise and
  outflows they observe. Resolved within the month in up to 21 daily rounds.
- **Failure and resolution:** a bank fails when insolvent (equity < 0) or illiquid. Losses fall
  only on the failed bank's own creditors, in order: shareholders, uninsured deposits, the
  guarantee fund; insured balances are never cut. Default resolution is a sale to the least-cost
  bidding healthy bank, which values the loan book by its own estimates; bridge bank and
  liquidation are arms; the rescue dial as in decision 7.
- **Entry and exit:** households charter a new bank when incumbents' returns beat holding money
  (the stage-3 investor rule, applied to a new charter), with founding capital as in decision 2. A
  dormant bank with no loans is merged into a healthy one. This also removes the stage-3 state in
  which a bank sits at zero equity forever.
- **Interbank (last):** an overnight-style one-month market where short banks borrow from long
  ones at a rate inside the corridor, priced on counterparty risk, with the 25% exposure cap;
  defaults cleared by Eisenberg–Noe; information contagion through depositors' and lenders'
  beliefs, including beliefs about rescue.

## 6. Build order: seven layers, each with an off switch and a test

0. **Bank-labelled books.** Every deposit gets a bank; per-bank books; bail-in confined to the
   failed bank's creditors with insured balances exempt (this also changes the single-bank rule,
   under its own switch). Test: bit-identical with one bank; ten identical banks with fixed
   customers match the one-bank aggregates within seed spread.
1. **Settlement in the natural regime.** Clearing ledger, month-end netting, reserves, the
   treasury at the central bank, the standing facility.
2. **Choice and pricing.** Footprints, reviews and switching, per-bank default estimates and the
   main-bank information advantage, deposit rates. Switching is calibrated here, before anything
   can fail.
3. **Failure and resolution.** Guarantee fund, creditor order, sale to the least-cost bidder,
   bridge, liquidation, rescue dial; validated with stress arms.
4. **Entry and exit.** Household chartering; merger of dormant banks.
5. **The bills regime.** Bills, liquidity rule, deposit competition from funding need, runs.
6. **Interbank and contagion.** The market, counterparty pricing, Eisenberg–Noe clearing,
   information contagion, the Lehman experiment.

Layers 0–2 and 3–4 are planned and built now, as two plans, each ending with its measurements
and a results section. Layers 5–6 are deferred (section 2).

## 7. Checks

The report's check table (section "Build in seven layers") is binding: the identities and
bit-identity as code checks; switching, concentration, deposit-rate pass-through, reserves ÷
deposits, interbank share, failure rate, resolution mix, fund loss, run sizes and destinations,
fund size, entry rate and direct-cascade size as calibration targets, reported against, not tuned
to.

## 8. Known limits

- Banking fragility in this model is limited by how little credit households and firms demand
  (stage-3 open questions); the bills regime and the leveraged arm show what fragility the model
  can produce, but cannot create credit demand.
- No bank bonds, so bail-in skips the bond tiers of real resolution.
- Calm-time failures are expected to be very rare (about 0.1 per decade for ten banks); resolution
  is tested mainly through stress arms over many seeds.
- Several parameters (run-signal noise, switching cost, collateral haircut on loans, guarantee
  premium) have no sourced values; they are swept.

## 9. Left to the builder

Data structures for per-bank books and the clearing ledger; the exact month step for settlement
and the run sub-loop (after clearing, before the bank month end); how bids are computed from each
bidder's own loan valuations.
