# Owners, their debts and failed banks: design

## Why

Under `public_finance`, bank failures jump from 0–15.6 a run to 52.8–126. The diagnosis
(`.superpowers/sdd/2026-12-04-public-finance/bank-failure-diagnosis.md`) found three rules that
no real economy has. Public finance did not create them; it exposed them.

1. **A firm head defaults on its household loan while its own firm holds the cash.** An
   instalment is paid from the head's personal money only. The owner's draw (step 10b) never
   draws to meet it. Of the household loans written off, 78–96% belonged to a head whose firm
   held at least the whole debt. Heads default on 48–67% of their household loans, pooled or not.
   Pooled welfare (2–15 net wages per recipient) hid this behind a large book of sound loans to
   workers. Public finance removed that book, and the banks' equity ran out.
2. **A head borrows on a wage it no longer earns.** Household underwriting reads the trailing
   12-month income, and the months before founding count. A founder with no draws borrows on its
   old wage or welfare.
3. **A bailed-in bank is left at exactly zero equity, for good.** It cannot lend, so it earns
   nothing, so investors never return. Each month the deposit-guarantee premium takes equity
   below 0 and counts a new failure. In `founding_pf` seed 0 all 449 failures in the window are
   such repeats; there is no new failure at all. Three PF arms ran their whole window with no
   bank credit.

The user asked for the most realistic rules. Each rule below follows a real institution, named
with its source.

## Goals

- **Legal form decides what the owner owes and what it may take.** A sole proprietor has one pot.
  A company may pay its owner only what the law on distributions allows.
- **Banks underwrite the self-employed on self-employment income** with a track record.
- **A bail-in recapitalises the bank** to the level the resolution rules require, so it can
  lend again.
- **Failures are counted as events.** Months a bank spends at zero equity are reported apart.
- **Exact accounting:** money stays closed and every identity stays exact.
- **Bit-identical when off:** three switches, each off by default; plan A, plan B and the public
  finance rows are unchanged with them off.

## Non-goals

- **Resolution by sale to a healthy bank** (purchase and assumption) and the merger of dormant
  banks. They are the realistic default for small US banks, and the several-banks design already
  chose them (`2026-11-24-several-banks-design.md`, decision 6 and layers 3–4). They need their
  own plan: deposits, loans and footprints move between banks. This design completes the bail-in
  path the model already runs.
- No change to the welfare regimes, taxes, firm credit pricing or the founding and exit tests.
- No incorporation decision by the owner. Legal form follows the firm's staff (below).

## Anti-goals

- No parameter chosen to bring bank failures, survival or the heads share to a number.
- No rule that forbids or forces a default. Defaults follow from what the owner holds and owes.

## Approaches considered

1. **Bar heads from household credit.** In the diagnosis it removed every failure. Rejected:
   real self-employed people do borrow, and no lender bars them outright.
2. **The owner draws the gap from firm cash, with no limit.** It also removed every failure.
   Rejected as it stands: a company cannot legally pay its owner out of cash it needs for its
   own debts, and the rule ignored that.
3. **Legal form, self-employed underwriting and a full bail-in (chosen).** Each rule is a real
   institution. Together they cover the three defects, in both regimes.

## The design

Three switches:
- `SurvivalConfig.legal_form` (needs `firm_books`);
- `MoneyConfig.self_employed_underwriting` (needs household credit and the trailing windows);
- `BankingConfig.bail_in_amount`, either "loss" (today, the default) or "recapitalise".

Off, nothing changes and nothing is drawn. None of the three draws anything when on, either.

### 1. Legal form (`legal_form`)

**Which form.** A capitalist firm with no staff is a sole proprietorship. A firm with staff is a
company. Most nonemployer businesses are sole proprietorships (Census, Nonemployer Statistics).
Employer firms are mostly incorporated.
**[call: the form follows the staff each month; real firms incorporate once, but the model has
no incorporation decision, and the rule needs one bit per firm and month.]**

**A sole proprietor has one pot** (unlimited liability).
- At step 4, a head short of its household instalments pays them from its money plus its firm's
  cash. The firm-cash part is booked as a draw (below).
- At closure, the owner is liable for the firm's remaining debt out of its money net of
  household debt. That is today's `guarantee` rule (firm-survival layer 2, "Liability").

**A company pays its owner only what the distribution tests allow.**
- At step 4, a head short of its household instalments draws the gap from firm cash, up to the
  most the firm may distribute now. A distribution is unlawful if afterwards the company could
  not pay its debts as they fall due, or its assets would be below its liabilities (Model
  Business Corporation Act §6.40(c), adopted by most US states). In the model:
  - **ability to pay:** cash after the draw ≥ this month's contracted payroll (staff × posted
    wage) + the firm's own debt service due this month (`_firm_due`);
  - **balance sheet:** cash after the draw + the capital book (`_book_coins`) ≥ what the firm
    owes (`_firm_owed`).
  - The owner draws the gap if both tests leave room for all of it. Otherwise it draws
    nothing and the instalment is missed: the instalment is all or nothing, so a part would
    not save the loan.
- At closure, the owner's personal guarantee covers the firm's bank debt out of its money net of
  household debt, again today's `guarantee` rule. In the Fed's Small Business Credit Survey,
  59% of firms with debt gave a personal guarantee, the most common way to secure it.
  **[call: every company's bank debt is guaranteed. The model's firms are all small,
  owner-managed and bank-financed, and the bank has no other collateral it can value. The 41%
  without a guarantee are left out; a sweep could draw the guarantee per firm at 0.59.]**

**How the draw is booked.** It moves `cash_bank` → `deposit_bank`. It comes out of the undrawn
profit first, then out of the owner's equity stake (`_equity`). A draw beyond profit is a
withdrawal of equity. Under a company the balance-sheet test keeps it within book equity.
- The part from undrawn profit is a draw: it is added to `_draws` and booked as the "draws" term
  of the firm-cash identity. It is the owner's income, as a step-10b draw is.
- The part from equity is a return of capital, not income: it is booked as its own out-term,
  "equity_returned", and never enters `_draws`. So it is not the owner's income for household credit at any
  rung (`_income_last` reads `_draws`), nor verified income under section 2, nor in
  `SurvivalRecord.draws` and `owner_sacrifice`. No lender counts a return of
  the owner's own capital as income.

**Amendment (2026-12-06).** The first build counted the whole debt draw, equity withdrawal
included, as `_draws` and so as income. It now counts only the profit part; the ladder of
`docs/results/14-owner-credit.md` was re-run under the amended rule.

**What the owner does not do.** It does not draw early, ahead of the instalment, and it does not
draw for anything but debt due. Plan B's draw rule at 10b is unchanged.

### 2. Self-employed underwriting (`self_employed_underwriting`)

A lender judges the self-employed on their self-employment income, with a track record.
- Fannie Mae asks for two years of self-employment income, or at least a full 12 months from
  the current business (Selling Guide B3-3.2-01).
- A former salary does not count once the borrower runs a business.

In the model, at step 7, for a capitalist head:
- **No track record:** its firm is under `underwriting_months` (12) old. Its verified income is
  0, so it gets no household loan (the trigger needs ybar > 0).
- **With a track record:** its verified income is the trailing mean over the months since
  founding only, which by then is the whole window. That income is the draws (profit only,
  not a return of equity; section 1) plus any other income it had.
- The payment cap (DSTI) and the smoothing trigger read the same verified income.

Workers, the jobless and public employees are unchanged. This puts into household credit the
principle the firm windows already follow (spec 4.4, as amended: "no track record, no verified
income").

### 3. A bail-in that recapitalises (`bail_in_amount` "recapitalise")

**Today.** A bail-in converts just enough of the creditors' claims to bring equity back to 0.

**The real rule.** Under the EU Bank Recovery and Resolution Directive (2014/59/EU, Art. 46),
the bail-in amount must restore the bank's capital ratio, and the bank must still meet the
conditions for its authorisation for at least a year. The FDIC's sale to a healthy bank reaches
the same end by another route: the deposits land in a bank that has capital.

**In the model.** When a bank's equity is below 0 at step 15, the bail-in converts claims up to
the recapitalisation amount: loss + max(ceil(`capital_ratio_min` × loans), `equity0`).
- `capital_ratio_min` is the capital requirement already used for lending room.
- `equity0` is the bank's founding capital, standing for the minimum capital needed for a
  banking licence (EU CRD Art. 12).

**The creditors are unchanged.** It is the same waterfall in the same order under
"own_creditors":
1. shareholders (cancelled);
2. uninsured deposits, pro rata;
3. the guarantee fund, up to the bank's insured total.

Under "all_holders" every holder of money is cut, pro rata. Each creditor, and the fund,
receives one new share per coin converted, as now.

**When creditors fall short.** If they cannot cover the whole amount, all they can give is
converted. The rest is the existing insolvent deficit (ruling S4). Investors and the deficit
rules are unchanged.

**What this does to the count.** A bank leaves resolution at its capital requirement, with
positive equity.
- Its lending room reopens as its loans repay, and as profit or investors add equity. Investors
  can qualify, because the bank now holds loans and earns on them.
- The repeat failures of a zero-equity bank cannot occur. A bank that fails again later is a new
  failure.

### 4. Counting failures (always on: a record change, no behaviour)

- `bank_failures` keeps its meaning (`Bank.bail_in` with `failure=True`), so old rows stay
  comparable.
- **New `BanksRecord` fields:**
  - `failure_episodes`, per bank: failures that open an episode. An episode opens at a failure
    and closes when the bank next begins a month with equity above 0 (amended 2026-12-06: the
    first rule, "equity at the previous month end above 0", skipped a first failure from
    exactly 0);
  - `zero_equity`, per bank: equity is at most 0 at month end, so the bank has no lending
    room. Loans still running off do not stop a bank counting.
- **New row fields in the experiments:** `bank_failure_episodes` and `zero_equity_bank_months`.
- **Corrections to `docs/results/13-public-finance.md`:** the failure counts are restated as
  episodes. The PF arms whose banks sat at zero equity are named as runs without bank credit.

## Left to the builder

- **Where the step-4 draw sits:** inside `_instalments_at`, before the all-or-nothing test, or as
  a pass before it in `_household_instalments`. Either way, every lender sees the same funds in
  index order (ruling S9).
- **"This month's contracted payroll" for a company:** the posted wage of each employee, as W1
  will pay it. The founder's own slot is excluded.
- **How the recapitalisation amount meets `pro_rata_cuts`** and the fund's `pay` limit, so that
  the book identity and `coins_out` stay exact.
- **`legal_form` and the existing `guarantee` switch.** `legal_form` implies the closure
  guarantee for both forms. Either reject `guarantee=False` with `legal_form`, or let
  `legal_form` imply it. Both are fine; it must be stated.

## Evaluation

**A ladder on the plan B arms, pooled and PF, seeds 0–4, plan B's sizes.** Each step is
measured against the one before:
1. today;
2. + `legal_form`;
3. + `self_employed_underwriting`;
4. + `bail_in_amount` "recapitalise".

**Measures:**
- bank failure episodes, `bank_failures`, zero-equity bank-months, household and firm
  write-offs, mean loans, the money stock;
- plan B's survival, hazard, heads share and labour-force u;
- the public-finance measures.

**Reference points:**
- **Bank failures:** calm-time failures are rare, about 0.1 a decade for ten banks
  (several-banks spec, section 8). Reported, not tuned.
- **Firm survival:** plan B's and the PF results' targets.

**Expected:**
- fewer household write-offs and more firm-loan defaults (in the diagnosis, firm write-offs in
  `books_pf` rose from 886 to 14,434 coins);
- banks that keep lending in every arm;
- possibly lower firm survival in both regimes. That is reported as a finding, not corrected.

## Sources

- U.S. Census Bureau, Nonemployer Statistics: most nonemployers are sole proprietorships
  (https://www.census.gov/newsroom/press-releases/2024/characteristics-nonemployer-statistics.html).
- Federal Reserve Banks, Small Business Credit Survey, 2026 Report on Employer Firms: 59% of
  firms with debt used a personal guarantee (https://www.fedsmallbusiness.org/2026-report-on-employer-firms).
- Fannie Mae Selling Guide B3-3.2-01, self-employed borrowers: two-year history, a minimum of
  12 months from the current business
  (https://selling-guide.fanniemae.com/sel/b3-3.2-01/underwriting-factors-and-documentation-self-employed-borrower).
- Model Business Corporation Act §6.40(c), equity-insolvency and balance-sheet tests on
  distributions (as enacted, e.g. Mass. G.L. c. 156D §6.40,
  https://malegislature.gov/Laws/GeneralLaws/PartI/TitleXXII/Chapter156D/Section6.40).
- Directive 2014/59/EU (BRRD) Art. 46, the bail-in amount restores the CET1 ratio and the
  conditions for authorisation (https://www.legislation.gov.uk/eudr/2014/59/article/46).
- FDIC Resolutions Handbook: purchase and assumption is the most common and preferred method
  (https://fdic.gov/bank-failures/resolutions-handbook.pdf).
