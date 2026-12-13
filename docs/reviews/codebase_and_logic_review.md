# Econostockes — Whole-Logic & Codebase Review

**Audited Revision:** `739c037` (`main`) · **Scope:** 41 core modules (`12,800+` LOC in `src/econostockes/`), 23 experiment & trace scripts, 118 test modules (`1,623` tests; `1,490` fast + `133` slow), and all 14 empirical stage reports ([01-baselines.md](../../docs/results/01-baselines.md) through [14-owner-credit.md](../../docs/results/14-owner-credit.md)).

> [!IMPORTANT]
> **Verdict on the "Digital Twin of the Economy" Claim:** `econostockes` is **not** a digital twin of a real economy—and its own founding document ([foundation.md](../../docs/foundation.md#L37-L42)) explicitly lists country calibration, forecasting, and financial-market microstructure as *non-goals*. What it actually is: an unusually disciplined, exact-integer **stock-flow-consistent (SFC) exploratory agent-based model (ABM)** built by grafting modern labor, banking, firm-accounting, Bayesian learning, and welfare rules onto Ian Wright's (2005) econophysics model of random coin collisions on a spatial market graph. While its accounting rigor and scientific honesty are exemplary, **fundamental econophysics carryovers** (lottery household spending, a single perishable good with unit-elastic monthly clearing, 100%-reserve outside-money dominance, broken interest-rate transmission, zero fixed operating costs, and no sovereign bond or capital-goods sector) prevent it from behaving like a macroeconomically faithful digital twin.

---

## 1. Executive Scorecard

| Dimension | Rating | Assessment |
|---|---|---|
| **Stock-Flow Accounting & Determinism** | **9.5 / 10** | Integer coins, milli-coin interest accumulators, `Fraction`-exact rates, isolated spawned RNG streams, and 5 monthly accounting identity checks (`money_identity_gap`, `bank_identity_gaps`, `capital_identity_gap`, `firm_cash_gap`, Kalecki profit pool) that hold to the single coin. |
| **Scientific & Experimental Integrity** | **9.0 / 10** | Rare intellectual honesty: negative results are reported rather than tuned away, paired-seed diffs are traced automatically (`trace_*.py`), and the original Navier–Stokes / carrying-capacity thesis was openly revised when experiments falsified parts of it. |
| **Microeconomic & Behavioral Realism** | **4.0 / 10** | Production, firm books, wage search, and Kalman-filter exit learning were carefully upgraded in Stages 10–14, *but* household consumption (`E1`) is still a blind `U[0, cap]` lottery, only one homogeneous perishable good exists (no IO network, no inventories, no rationing), and zero fixed operating costs cause massive self-employment bloat (`22–56%` vs `10–15%` real). |
| **Macro, Monetary & Fiscal Realism** | **3.5 / 10** | Money is ~`96%` initial outside coins (`loans / M ≈ 4–7%`, `reserves / deposits ≈ 94%`), turning commercial banks into narrow-bank vaults with tiny payday gap loans. Interest rates do not enter household saving/consumption at all. Firms cannot borrow to invest. Government cannot issue debt/bonds. |
| **Cross-Stage & Cross-Feature Coherence** | **4.0 / 10** | Stages 3–7 (`flows`, `policies`, `regimes`, `systems`, `policy_search`) were evaluated on the primitive Stage 2a Wright model (`23–28%/month` firm death churn, `54.5%` unpaid worker-months) and never re-run on the modern architecture. Combining `SystemConfig` (`cooperative`, `state`, `scale_exponent > 1`) with modern `SurvivalConfig` flags silently breaks. |
| **Codebase Architecture & Scalability** | **6.0 / 10** | Clean pure-function helpers, strong input validation, zero `ruff` warnings, and solid recent hot-path optimizations—held back by a ~150-attribute shared-state `Economy` God class split across 7 mixins, `60+` backward-compatibility switches, and `O(N)` Python activation loops capping practical scale around `N = 1,000–2,000` agents. |

---

## 2. Monthly Causal Architecture

```mermaid
flowchart TD
    S1["Steps 1–1d: Save Last Month, Bank Reviews, Capital Wear, Reservation Decay"] --> S2["Steps 2–3: January Tax/Wage Indexation & Fiat Issuance"]
    S2 --> S4["Step 4: Household Loan Interest, Legal-Form Draws & Instalments"]
    S4 --> S5["Steps 5–6c: Firm Credit Lines, Wage Resets/Raises & Vacancy Posting"]
    S5 --> S7["Steps 7–7b: Household Gap Borrowing & Internal-Funds Capital Orders"]
    S7 --> S8["Step 8: N Random Agent Activations (Search/Found, Migrate, E1 Spend, Produce, F1 Fire, Payroll Slots)"]
    S8 --> S9["Step 9: Public Purchases + Per-Node Unit-Elastic Market Clearing (P = Spent / Goods)"]
    S9 --> S10["Step 10: Firm Loan Interest, Repayment, Rollover or Default"]
    S10 --> S10B["Step 10b: Push Windows, Kalman Belief Update, Firm Exits, Type Drift, Customer Stock & Owner Draws"]
    S10B --> S11["Steps 11–14: Co-op & State Month-End, Wealth Tax, Deaths & Inheritance"]
    S11 --> S15["Step 15: Bank Deposit Interest, DGS Premiums, Bank Tax, Dividends & Bail-In / Recap"]
    S15 --> S16["Step 16: Pooled Welfare OR Public Finance (UI, Assistance, Public Payroll & Next Budget)"]
    S16 --> S17["Steps 17–18: Price Index, Taylor Policy Rate, Bank Equity Investors, Reserve Settlement & Record"]
```

---

## 3. Empirically Verified Code, Accounting & Mathematical Bugs

Every issue below was reproduced and verified directly against commit `739c037` on `main`.

### 3.1 Capital Depreciation Vanishes via Uncarried Milli-Coin Truncation (Accounting & Tax Bug)
- **Location:** [_economy_capital.py](../../src/econostockes/_economy_capital.py#L104-L128), [capital.py](../../src/econostockes/capital.py#L126-L131), [_economy_survival.py](../../src/econostockes/_economy_survival.py#L1020-L1027), [economy.py](../../src/econostockes/economy.py#L2061-L2071)
- **Mechanism:** Unlike loan interest (`firm_milli`) and deposit interest (`_deposit_milli`, `_cash_milli`), `_wear_step` computes monthly depreciation in milli-coins (`before - after`) and floors directly to whole coins with `(before - after) // 1000` **without carrying `(before - after) % 1000` forward**.
- **Verified Impact:** With `book_life = 106` months, any firm holding `< 106` coins of original-cost capital (e.g., 2 units bought at 50 coins each = `100,000` milli-coins) loses `943` or `944` milli-coins of book value per month when no unit physically fails (`p = 0.0094`). Because `944 // 1000 == 0`, **`_wear_month[head]` is `0` in all 106 months**:
  1. Book value falls from `100` coins to `0` coins, yet cumulative recorded wear is **`0` coins**.
  2. The firm loses **100% of its depreciation tax shield** in `_profit_tax`.
  3. `_firm_profit_window` and Kalman observations (`_real_value_added`) omit the wear cost.
  4. `_undrawn[head]` never deducts the `100` coins of consumed capital—allowing the owner to later extract `100` coins out of founding equity (`_equity`) as tax-free "profit draws" (`_owner_draws`).
- **Related Zero-Unit Order Leak:** In `_buy_capital` ([_economy_capital.py](../../src/econostockes/_economy_capital.py#L414-L424)), if clearing price jumps above `last_price` so `allocate_units` assigns `0` units to an order, the spent coins permanently leave `firm_cash`, no vintage is ever created, and `_undrawn[head]` is never reduced by the lost cash.

### 3.2 Expenditure-Weighted `price_level` Computes the Contraharmonic Price Instead of the GDP Deflator (Math Bug)
- **Location:** [money.py](../../src/econostockes/money.py#L325-L332), [_economy_survival.py](../../src/econostockes/_economy_survival.py#L1172-L1224)
- **Mechanism:** `price_level` weights node prices $p_k = S_k / g_k$ linearly by nominal node spending $S_k = p_k g_k$:
  $$P_{\text{code}} = \frac{\sum_k p_k S_k}{\sum_k S_k} = \frac{\sum_k p_k^2 g_k}{\sum_k p_k g_k} \ge \frac{\sum_k p_k g_k}{\sum_k g_k} = P_{\text{deflator}}$$
  An expenditure-share Paasche index requires the *harmonic* mean of prices weighted by nominal spending shares, $\left(\sum_k w_k p_k^{-1}\right)^{-1} = \frac{\sum_k S_k}{\sum_k g_k}$, or equivalently the *quantity-weighted* arithmetic mean.
- **Verified Impact:** If Node 0 sells `100` units for `5,000` coins ($p_0 = 50$) and a thin Node 1 sells `1` unit for `5,000` coins ($p_1 = 5,000$), `101` units sold for `10,000` coins gives a true price per unit of **`99.01`**, whereas `money.price_level` reports **`2,525.00`** (`25.5x` upward distortion). When `_real_value_added` deflates nominal firm revenue by `P_code`, total "real output" across the entire economy collapses to `10,000 / 2,525 = 3.96` real units instead of `101` units—corrupting inflation, the Taylor rule, tax-bracket indexation, and every owner's Kalman filter whenever a thin node experiences a price spike.

### 3.3 Bank Bail-In Cuts `firm_cash` Without Reducing `_undrawn` or `_equity` (Accounting Bug)
- **Location:** [_economy_banking.py](../../src/econostockes/_economy_banking.py#L543-L547), [_economy_banking.py](../../src/econostockes/_economy_banking.py#L592-L697)
- **Mechanism:** When a capitalist `firm_books` firm receives deposit interest (`L390–393`) or bank dividends (`L543–546`), `_undrawn` is incremented alongside `_cash_flow`. When a bank failure bails in the firm's uninsured `firm_cash` (`_bail_in_bank` / `_bail_in_all_holders`), `_book_firm_cuts` logs `_cash_flow("bail_in", ...)` (keeping `firm_cash_gap() == 0`) **but never deducts the cut from `_undrawn` or `_equity`**. Subsequent dividends on the compensatory `firm_shares` are then *added* to `_undrawn`, double-counting phantom retained profit.

### 3.4 `wanted_staff` Breaks Increasing Returns to Scale (`rho > 1`) via Premature Loop Termination (Logic Bug)
- **Location:** [survival.py](../../src/econostockes/survival.py#L200-L242) vs [survival.py](../../src/econostockes/survival.py#L245-L276)
- **Mechanism:** `affordable_staff` explicitly handles convex output for `rho > 1` (`if rho > 1: return next(n for n in range(top, -1, -1) if passes(n))`). Immediately above it, `wanted_staff` scans `m = 1 .. n_cash` and executes `if more - earned < wage: break` on the very first `m` that falls short.
- **Verified Impact:** At `rho = 1.3`, `price = 50`, `node_units = 100`, `wage = 55`, `m = 1` yields marginal revenue `49.50 < 55`, whereas `m = 2..5` yield marginal revenues `70.65..88.98 > 55` and average revenue `74.96/worker > 55`. `wanted_staff` breaks at `m = 1` and returns **`0`**, blocking profitable increasing-returns firms from hiring.

### 3.5 `occupational_founding` Silently Turns Cooperative and State Economies into Capitalist Economies (Cross-Feature Bug)
- **Location:** [_economy_survival.py](../../src/econostockes/_economy_survival.py#L622-L623), [_economy_survival.py](../../src/econostockes/_economy_survival.py#L830-L851), [economy.py](../../src/econostockes/economy.py#L885-L940)
- **Mechanism:** `Economy.__init__` accepts any `SystemConfig` alongside `SurvivalConfig(occupational_founding=True)` without error. At runtime, `_search_fallback` disables `H1` founding (`if self._occupational_on: return`, retiring all co-op and state foundings), while `_occupational_found` hardcodes `self.firm_type[a] = CAPITALIST` (`L845`), ignoring `system.firm_type_weights`.
- **Verified Impact:** Running `system=SYSTEMS["cooperative"]` (`firm_type_weights=(0.0, 1.0, 0.0)`) with `occupational_founding=True` produces **`0` cooperative firm-months and `1,123` capitalist firm-months** over 24 months.

### 3.6 `firms.py` Measures Crash or Misclassify Under `working_owner` and `public_finance` (Measurement Bug)
- **Location:** [firms.py](../../src/econostockes/firms.py#L16-L45), [firms.py](../../src/econostockes/firms.py#L98-L127)
- **Mechanism & Verified Impact:**
  1. `_working_people` assumes capitalist owners never produce (`people - (record.firm_type[heads] == CAPITALIST)`). Under `working_owner=True`, all ~`80%` solo capitalist firms report `firm_sizes == 0`, causing `size_tail_exponent(firm_sizes(rec))` to crash with `ValueError: sizes must be a non-empty 1-D array of positive finite values` and undercounting every staffed capitalist firm by 1 producer.
  2. Under `public_finance=True`, `PUBLIC = 3` heads are included in `_heads(rec)` and `firm_sizes(rec)` (even though public agencies produce `0` goods), while `_TYPE_NAMES` in `type_shares(rec)` omits `PUBLIC`, excluding public workers from the denominator.

### 3.7 `banking_measures.switching_rate` Tracks the Wrong Bank Account Under `firm_books` (Measurement Bug)
- **Location:** [banking_measures.py](../../src/econostockes/banking_measures.py#L15-L52) vs [_economy_record.py](../../src/econostockes/_economy_record.py#L134-L150)
- **Mechanism:** Commit `977a0c6` fixed `Economy._lender_totals` to read `cash_bank` for capitalist firms when `firm_books=True`, but `banking_measures._firm_accounts` still does `np.where(coop, banks.cash_bank, banks.deposit_bank)`.
- **Verified Impact:** Under `firm_books=True`, a capitalist firm's business account is `cash_bank` and the owner's `deposit_bank` reviews as a household ([_economy_banking.py](../../src/econostockes/_economy_banking.py#L285-L287)). When a `firm_books` capitalist firm switches its `cash_bank`, `switching_rate(records, "firms")` reports **`0.0`**, while personal household switches by the owner are miscounted as firm switches.

### 3.8 `search.dominates` Allows Condorcet Cycles That Produce an Empty Pareto Frontier (Algorithmic Bug)
- **Location:** [search.py](../../src/econostockes/search.py#L22-L57)
- **Mechanism:** `dominates(a_mean, a_sd, b_mean, b_sd)` sets `tol = np.maximum(a_sd, b_sd)` and requires `a_mean >= b_mean - tol` everywhere and `a_mean > b_mean + tol` somewhere. Because a candidate's **own** high noise `a_sd` relaxes the threshold on objectives where `a` performs poorly, noisy candidates can eliminate stable superior ones, and 3-way cycles $A \succ B \succ C \succ A$ occur.
- **Verified Impact:** On valid finite inputs `means = [[10, 0, 5], [5, 10, 0], [0, 5, 10]]` with `sds = [[0.1, 11, 0.1], [0.1, 0.1, 11], [11, 0.1, 0.1]]`, `A` dominates `B`, `B` dominates `C`, and `C` dominates `A`—so `frontier(means, sds)` returns **`[]` (an empty frontier)**.

### 3.9 Wealth & Net-Worth Misreporting in `inflation.py` and `_economy_record.py` (Measurement Bug)
- **Location:** [inflation.py](../../src/econostockes/inflation.py#L20-L37), [_economy_record.py](../../src/econostockes/_economy_record.py#L282-L286)
- **Mechanism:**
  1. `inflation._net_nominal` (`real_net_wealth`) subtracts `m.firm_debt` from every non-co-op owner **without adding `firm_cash`, capital `book` value, or bank shares**, and ignores limited liability (`firm_books=True, guarantee=False`). An owner who puts `300` coins of equity into `firm_cash` and whose firm borrows `100` coins into `firm_cash` (net worth `300`) is scored as having lost `400` coins of wealth.
  2. `_capital_record` computes `net_worth = self.money - debt + np.where(capitalist, book - owed + self.firm_cash, 0)`: under limited liability (`firm_books=True, guarantee=False`) it fails to floor negative company equity `book - owed + firm_cash` at `0`; conversely, under unlimited liability (`firm_books=False`), once a firm closes with unpaid `owed > 0`, `capitalist` becomes `False` and the former owner's remaining firm liability disappears from `CapitalRecord.net_worth`.

### 3.10 Tautological `narrative_gap` Check in `survival_measures.py` (Verification Bug)
- **Location:** [survival_measures.py](../../src/econostockes/survival_measures.py#L553-L560)
- **Mechanism:** `public_shares` defines `s_n = s.nonowner_net_saving + pn` and immediately checks `s.owner_spending + s.investment + s.government_spending + pn - s_n - s.noncapitalist_revenue`. Because `+ pn - (s.nonowner_net_saving + pn)` algebraically cancels `pn` for *any* value of `pn`, `narrative_gap` never actually tests whether `public_wages`, `transfers`, or `nonowner_taxes` reconcile with non-owner balance changes.

---

## 4. Deep Economic Logic Critique: Why It Fails as a "Digital Twin"

### 4.1 Household Behavior & Consumption (`E1` Lottery)
In [economy.py](../../src/econostockes/economy.py#L1613-L1653), whenever agent `a` is activated, a random bystander `b != a` is picked and forced to spend an integer drawn uniformly from `[0, _spend_cap(b)]`.
- **Zero intertemporal optimization or marginal propensity to consume (MPC) heterogeneity:** Rich and poor agents alike lose on average **50% of their unprotected liquid cash every single time they are sampled** (~once per month). In real economies, top-decile households have low MPC out of liquid wealth and hold yielding assets, whereas bottom-decile hand-to-mouth households have high MPC out of income.
- **Zero price or interest-rate elasticity of aggregate demand:** Aggregate monthly nominal spending is mechanically ~$\frac{1}{2} \sum_b \text{cap}_b$ regardless of whether inflation is `-10%` or `+50%` or whether the policy interest rate is `0%` or `50%`. Shoppers only choose *which adjacent node* gets their already-drawn coins (`(1 / last_price) ** price_sensitivity`).

### 4.2 Goods Market, Production & Spatial Graph
- **Single homogeneous perishable good with forced monthly market clearing:** [market.py](../../src/econostockes/market.py#L4-L28) sets `price = spent / total_goods`. Every market has a forced unit-elastic demand curve every month: there are **no inventories**, **no unsatisfied demand / rationing**, **no price stickiness in goods**, and **no multi-sector input-output supply chain** (despite citing Acemoglu et al. 2012 in [foundation.md](../../docs/foundation.md#L138-L141)).
- **Capital is eaten out of the perishable soup:** At step 7b ([_economy_capital.py](../../src/econostockes/_economy_capital.py#L394-L424)), investing firms throw coins into the exact same consumer market pool, crowding out consumers dollar-for-dollar and raising the consumer price in the same month without any dedicated capital-goods sector.
- **No fixed operating costs + linear production:** At `scale_exponent = 1.0`, a 1-person solo firm is just as productive per worker as a 20-person firm, with zero rent or overhead. Once `public_finance` stopped paying unemployed agents `2–15x` the net wage, self-employment exploded to **`22–56%` of agents** (`40.6%` of employed in `founding_pf` vs `10–15%` real; [13-public-finance.md](../../docs/results/13-public-finance.md#L479-L490)).
- **Graph potential is a random-walk degree artifact:** As Stage 4 ([03-flows.md](../../docs/results/03-flows.md)) honestly discovered, `96%` of the Hodge spending potential is simply $\frac{1}{\text{deg}(k) + 1}$ because shoppers pick among `{home} ∪ neighbors` without normalizing for degree. Money flows to high-degree hubs and flows back via cross-border wages—a graph-topology artifact, not capital chasing economic returns.

### 4.3 Monetary System, Banking & Credit Transmission
- **100%-reserve outside-money world:** At `t = 0`, all `M0` coins exist free of debt, and `Bank.__init__` ([bank.py](../../src/econostockes/bank.py#L121)) endows banks with `reserves = deposits + equity` (`103–110%` reserve backing!). Across Stages 9–14, total loans average `4,200–8,700` coins against `~105,000` total money (`loans / M ≈ 4–8%`, `reserves / deposits ≈ 94%`), whereas in real economies bank credit is `80–150%` of GDP and reserves are a fraction of deposits. Consequently, settlement netting, standing facilities, liquidity constraints, and bank runs are completely inert ([09-several-banks-a.md](../../docs/results/09-several-banks-a.md#L148-L160)).
- **Severed monetary policy transmission:** The Taylor rule ([money.py](../../src/econostockes/money.py#L290-L298)) moves `policy_rate` (sometimes violently, up to `49.4%/yr` in `founding`; [14-owner-credit.md](../../docs/results/14-owner-credit.md#L531)), yet:
  - Households do **not** save more when deposit rates rise (`E1` ignores interest rates).
  - Firms **cannot borrow to buy capital** (`_investment_budget` is strictly internal funds; `firm_line` only covers emergency payroll shortfalls).
  - There is **no housing/mortgage market**, **no corporate bond/equity market** (outside emergency bank share recapitalization), and **no asset-price channel**.
- **Pre-tax firm credit underwriting:** `_set_firm_lines` ([_economy_credit.py](../../src/econostockes/_economy_credit.py#L803)) and `_repay_head` (`L1271`) judge firm cash flow as `sales - wages`, ignoring profit taxes (`30–50%`) that are deducted at clearing *before* step 10 loan repayment.

### 4.4 Public Finance & Tax-Base Distortions
- **No government debt, bonds, or automatic deficit stabilizers:** Under `public_finance` ([_economy_public.py](../../src/econostockes/_economy_public.py#L93-L180)), the state is strictly coin-constrained (`available = treasury - reserve_target`). It cannot issue sovereign bonds (which in real economies also serve as banks' safe liquid collateral) and instead pro-rata haircuts UI benefits and fires public workers if the treasury runs dry.
- **Severe tax-base asymmetries:**
  1. **Wealth & estate taxes exempt corporate and financial wealth:** `_wealth_tax_step` ([economy.py](../../src/econostockes/economy.py#L2073-L2090)) taxes worker cooperatives' `firm_cash`, yet completely exempts capitalist `firm_books` `firm_cash`, physical capital `_vintages`, and `bank.shares`. Likewise, `_die` (`L2107`) applies `estate_tax` only to personal `money[agent]`, letting heirs inherit stuffed corporate treasuries, capital stock, and bank shares `100%` tax-free (explaining why estate tax had zero detectable effect!).
  2. **Tax-free rentier income & misapplied corporate bracket:** Deposit interest is deducted from `bank.profit()` ([bank.py](../../src/econostockes/bank.py#L478)) and never taxed when paid to households ([_economy_banking.py](../../src/econostockes/_economy_banking.py#L376-L402)). Bank dividends (`_agent_bank_payout`) are untaxed at the household level and omitted from `_income_last` ([_economy_credit.py](../../src/econostockes/_economy_credit.py#L131-L136)). Meanwhile, `bank_month_end_at` (`L515`) taxes an entire bank's aggregate profit using a single *individual* progressive `income_tax_threshold`.

### 4.5 Empirical Stylized Facts Still Missed (Stages 1–14)
Even at the top of the Stage 14 ladder (`founding_pf_legal_uw_recap` in [14-owner-credit.md](../../docs/results/14-owner-credit.md#L172-L188)):
- **Employer firm survival (1 / 5 / 10 yr):** `56.4% / 34.3% / 23.1%` vs BLS targets `79.6% / 50.6% / 34.7%` (and all-firm 1-yr survival is only `~13.5%`).
- **Monthly layoff & exit churn:** Step-6c layoffs run ~`13–15%` of employment per month (`~10x` the US `1–1.5%` rate), driving UI spending to `1.0–4.0%` of GDP (`2–4x` target).
- **No Phillips or Beveridge curve:** [11-survival-a.md](../../docs/results/11-survival-a.md) and [12-survival-b.md](../../docs/results/12-survival-b.md) fail to produce a stable downward-sloping Beveridge curve or upward-sloping Phillips curve.
- **Capital-to-output ratio:** ~`0.17` months of output in Capital A ([10-capital-a.md](../../docs/results/10-capital-a.md)) vs `24–36` months in real economies, and `capital_output_months` is not even reported in Stages 12–14.
- **Public employment bloat:** `35.7%` of all jobs in `founding_pf` (target `15–20%`).
- **Unrun Stage 3 core experiments & obsolete Stages 3–7:** The original inflation & Cantillon money-injection experiments (`2026-11-20-money-and-inflation-design.md` Experiments B–F) remain unrun, and Stages 3–7 (flows, taxes, regimes, systems comparison, policy search) reflect only the pre-credit, pre-survival Stage 2a toy model.

---

## 5. Software Engineering & Codebase Review

### 5.1 What Is Done Exceptionally Well
- **Invariant-first engineering:** Every stage adds explicit conservation/balance-sheet gap methods (`total_money`, `money_identity_gap`, `bank_identity_gaps`, `capital_identity_gap`, `firm_cash_gap`, `_pool_record`) asserted across every month of every experiment run.
- **Exact arithmetic & RNG hygiene:** Avoiding floating-point drift on balances via `int64` coins, milli-coin carries, `Fraction` rate conversions, power-of-two `as_integer_ratio()` largest-remainder splits ([firm_learning.py](../../src/econostockes/firm_learning.py#L51-L81)), and `rng.spawn(1)` per subsystem is textbook simulation craftsmanship.
- **Auditability & zero-dependency bloat:** Only `numpy`, `scipy`, and `matplotlib` in runtime dependencies; clean `ruff check`; and end-to-end JSON-to-prose provenance verification via `trace_survival_b.py`, `trace_public_finance.py`, and `trace_owner_credit.py`.

### 5.2 Structural Debt & Maintainability Risks
1. **Shared-State Mixin Monolith:** Splitting `Economy` into [economy.py](../../src/econostockes/economy.py) plus six `_economy_*.py` mixins reduced file length (`7,393` LOC across the 7 files) without encapsulating state. All 7 classes mutate ~`150` `self._*` arrays/dicts across a delicate 25-substep monthly sequence (`1, 1b, 1c, 1d, 2..10, 10b, 11..17, 17b, 17c, 18`), where subtle ordering couplings (such as step-17c SLF interest mutating `bank.equity` *after* step-15 insolvency resolution and step-17b `equity_window` recording) are difficult to reason about locally.
2. **Backward-Compatibility Flag Explosion (`2^60` State Space):** Because every new mechanism was gated behind default-off booleans to preserve bit-identical regression pins back to Stage 2a, `EconomyConfig` + `PolicyConfig` + `SystemConfig` + `MoneyConfig` + `BankingConfig` + `CapitalConfig` + `SurvivalConfig` expose **60+ switches/modes**, while tests and experiments exercise only a single linear ladder of arms—leaving off-ladder combinations (like `SystemConfig` + `occupational_founding`, `rho > 1` + `wanted_staff`, `firm_books` + `banking_measures`, `firm_books` + `bail_in`) broken.
3. **Throughput Ceiling:** Agent activations (`step_month`), vacancy ticket construction (`_best_offer`), and firm loops run in per-agent Python loops (`~15–20 s` per 360-month run at `N = 1,000`). Scaling to `N = 100,000+` agents (needed to eliminate thin-node cobweb noise and `N = 200` finite-size floors like Stage 7's failed yard-sale test) would require vectorized batch phases or Numba/Rust kernels.

---

## 6. Recommended Priority Roadmap

1. **Fix the 10 verified code/math/measurement bugs first:**
   - Carry milli-coin wear remainders (`_wear_milli`) in `_wear_step` and expense `0`-unit capital orders against `_undrawn`.
   - Replace `money.price_level` with the true quantity-weighted GDP deflator `sum(spending) / sum(goods_sold)` (or keep both and deflate real value added by the true deflator).
   - Deduct `_book_firm_cuts` bail-in losses from `_undrawn` / `_equity`.
   - Fix `wanted_staff` for `rho > 1` (scan up to `n_cash` rather than breaking on the first dip).
   - Validate or wire `SystemConfig.firm_type_weights` inside `occupational_founding`.
   - Update `firms.py`, `banking_measures.py`, `inflation.py`, and `_economy_record.py` for `firm_books`, `working_owner`, and `PUBLIC`, and replace `search.dominates` with a transitive confidence-bound Pareto dominance rule.
2. **Close the core economic realism gaps before calling it an economic twin:**
   - Replace `E1` uniform wealth-lottery spending with a **buffer-stock consumption rule** (high MPC out of income + low MPC out of liquid wealth, sensitive to real interest rates).
   - Add **fixed operating overhead** (to cure the `22–56%` solo-firm self-employment distortion) and **inventories / price adjustment** (to cure forced monthly unit-elastic market clearing).
   - Introduce **investment credit & inside-money initialization** (capital Plan B + sovereign/treasury bills) so loans and bonds form the bulk of bank assets instead of `94%` idle CB reserves, and tax corporate equity / bank shares consistently under wealth and estate taxes.
