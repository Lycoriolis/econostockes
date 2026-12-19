# Money and Inflation (Plan 3a): the Model Build — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a price index, wages that respond to prices, one lending bank with an exact accounting identity, firm and household credit, a central bank and an issuance control arm to the agent economy, all switched off by default, plus a one-seed smoke run of every stage 3 arm.

**Architecture:** `money.py` holds `MoneyConfig` (passed to `Economy` like `SystemConfig`) and the pure arithmetic (rates, accrual, annuities, the cash-flow test, the Taylor rule, the wage reset). `bank.py` holds the bank's books (loans, equity, recorded money creation) and never holds coins; `Economy` moves the coins and calls the books, so the identity test catches any mismatch. New monthly measures go into a `MonetaryRecord` attached to `MonthRecord`; measure functions over records live in `inflation.py`. Plan 3b (experiments A–F, calibration of `bank_equity_init`, `u_star` and `firm_risk_aversion`, report) builds on this.

**Tech Stack:** Python 3.14, uv, NumPy, SciPy, Matplotlib, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-11-20-money-and-inflation-design.md` (all of it binding). Evidence: `docs/reports/Bank credit and inflation in ABM.md`.

## Global Constraints

- Python `>=3.14`. Dependencies limited to `numpy`, `scipy`, `matplotlib`; dev dependency `pytest`. Run everything through `uv run`.
- **Everything off is bit-identical to today.** `MoneyConfig()` (or `money_config=None`) draws no extra random number and runs no new step; both seeded-regression tests in `tests/test_snapshots.py` pass unmodified. "Off" means `bank_enabled=False`, `price_response_enabled=False`, `issuance_rate == 0`, `issuance_path is None`; other fields are then inert.
- **Accounting identity, exact, every month:** M + E − L = M₀ + E₀ + C, where M = `total_money()` (agents, firm cash, uncleared spending, treasury), E = bank equity, L = loans outstanding, C = recorded money creation (treasury-short recapitalisations + issued − withdrawn coins). With no creation C = 0 and this is the spec's M + E − L = M₀ + E₀. It replaces the conservation check for money runs at zero tolerance.
- E₀ = `floor(bank_equity_init × M₀)`, a book entry, not coins. No reserves, no deposit interest.
- Interest accrues per loan in integer milli-coins: each month `milli += principal × rate_ppb // 1_000_000`, `coins, milli = divmod(milli, 1000)`; rates are stored as monthly parts per 10⁹, `rate_ppb = round(annual × 10⁹ / 12)` (monthly rate = annual / 12). Every balance stays whole coins.
- Money is whole coins; agents' money, firm cash and the treasury never go negative.
- All randomness from the `numpy.random.Generator` passed in.
- Non-default `MoneyConfig` with `revenue_rule="wright"` raises `ValueError`.
- Every `MoneyConfig` field raises `ValueError` naming the field for a bad value, NaN included (bools must be `bool`; whole numbers must be `int`/`np.integer`, not `bool`).
- Not modified: `tests/test_snapshots.py`, every other existing test, earlier experiments and result documents, `docs/foundation.md`, `docs/roadmap.md`, `policy.py`, `system.py`. Modified: `economy.py`, `record.py`.
- Tests marked `@pytest.mark.slow` up to 30 seconds each; all others under 1 second with margin.
- Commit messages are plain: no `Co-Authored-By` line or other attribution trailer.
- Built-in results (money growth → inflation one-for-one; borrowers gain under fixed instalments; real-wage dip = lag × inflation × (1 − θ); credit lowers closures; first spenders gain) are only ever tested as consistency checks.

**`MoneyConfig` fields (spec values verbatim; "valid" is what validation accepts):**

| Field | Default | Spec range | Valid |
|---|---|---|---|
| `bank_enabled` | `False` | off/on | bool |
| `price_response_enabled` | `False` (on in every stage 3 arm) | off/on | bool |
| `firm_credit_enabled` | `True` (acts only when the bank is on) | off/on | bool |
| `hh_credit_enabled` | `True` (acts only when the bank is on) | off/on | bool |
| `capital_ratio_min` | 0.08 | 0.03–0.105 | (0, 1] |
| `capital_fragility` (β) | 1.0 | 0–2 | finite ≥ 0 |
| `bank_equity_init` | 0.03 (provisional; 3b calibrates it so the steady capital ratio is near 0.18) | 0.01–0.1 | [0, 1] |
| `bank_payout` | 0.6 | 0.3–1 | [0, 1] |
| `bank_owner` | `"households"` (by money held) | households / treasury | one of the two |
| bank tax | the existing profit tax (`income_tax(profit, policy)`); no field | — | — |
| `firm_credit_cap` | 1.5 (months of last month's sales) | 0.5–6 | finite > 0 |
| `firm_loan_term` | 1 (month, renewable) | 1–12 | whole ≥ 1 |
| `firm_amortisation_months` | 12 (M: the line is revolving, so the cash-flow test scores it as if repaid over a year; decision of the plan review) | 1–24 | whole ≥ 1 |
| `firm_pd_target` | 0.004 | 0.002–0.01 | (0, 0.5) |
| `firm_risk_aversion` (ς) | 3.92 (Caiani; 3b calibrates it to `firm_pd_target`) | Caiani sweep 1–10 | finite ≥ 0 |
| `firm_spread` | 0.02 (2 pp annual) | 0.01–0.04 | [0, 1] |
| `firm_risk_premium` | `True` | off/on | bool |
| `legal_cost` | 0.10 | 0–0.2 | [0, 1] |
| `hh_borrow_trigger` | 1.0 (months of expected income) | 0.5–2 | finite ≥ 0 |
| `hh_borrow_target` | 2.0 | 1–3 | finite ≥ 0 |
| `hh_debt_cap` | 3.0 | 1–6 | finite ≥ 0 |
| `hh_dsti_cap` | 0.40 | 0.35–0.60 | [0, 1] |
| `hh_loan_term` | 24 (months) | 6–60 | whole ≥ 1 |
| `hh_spread` | 0.10 (12% at a 2% policy rate) | 0.04–0.20 | [0, 1] |
| `hh_chargeoff_months` | 3 | 2–6 | whole ≥ 1 |
| `hh_credit_ban` | 60 (months) | 24–120 | whole ≥ 0 |
| `price_index_months` (spec `price_index`) | 3 | 1–6 | whole ≥ 1 |
| `wage_reset_months` | 12 | 3, 6, 12 | whole ≥ 1 |
| `wage_indexation` (θ) | 0.6 | 0–1 | [0, 1] |
| `wage_catchup` | 0.4 | 0–0.5 | [0, 1] |
| `wage_slack_beta` | 0.3 (annual points per point of u − u*) | 0.2–0.4 | finite ≥ 0 |
| `u_star` | 0.25 (provisional: the default model measured 24.8% unemployed, 500 agents, 6 markets, seed 0, months 25–132; 3b sets it from the no-bank run) | — | [0, 1] |
| `wage_floor` | `True` | on/off | bool |
| `new_firm_wage_index` | `"mean"` (decision 10; `"one"` for experiment C's turnover split) | mean / one | one of the two |
| `index_thresholds` | `True` (decision 8; `False` is the nominal experiment) | on/off | bool |
| `policy_rate_rule` | `"taylor"` | fixed / taylor | one of the two |
| `policy_rate` | 0.02 (fixed rate, and neutral rate in the rule) | 0–0.06 | [0, 1] |
| `inflation_target` (π*) | 0.02 | 0–0.10 | [0, 1] |
| `taylor_gamma_pi`, `taylor_gamma_u` | 1.1, 1.1 | 1–1.5, 0–1.5 | finite ≥ 0 |
| `rate_smoothing` (ρ) | 0.9 | 0.7–0.97 | [0, 1] |
| `issuance_rate` | 0.0 (share of M a month) | 0–0.01 | [0, 1] |
| `issuance_target` | `"everyone"` | everyone / treasury / employers | one of the three |
| `issuance_path` | `None`; else a tuple of whole coins per month (month t uses entry t, 0 beyond the end) | — | tuple of ints; not with `issuance_rate > 0` |

## Review Focus

1. **The bank starts with no equity** (`bank_equity_init=0`). Lending room is 0, no loan is made, nothing divides by zero, the identity holds.
2. **A month in which no market has a price.** The price index carries its last value; inflation that month is 0; wage resets and the Taylor rule see no NaN.
3. **A household with no income last month** (unemployed, no welfare). Its caps are 0, it borrows nothing, and it is left out of debt-service ratios instead of dividing by zero.
4. **A negative issuance month larger than the group's money.** Each member loses at most what it holds; `withdrawn` records what was actually taken; nobody goes negative.
5. **A borrower dies owing more than the estate.** The bank takes everything, the estate tax is 0, the shortfall is written off, the heir starts with no debt, no missed months and no ban.

## Month order (decision; the spec leaves it to the builder)

Fixed in Task 3, filled in by later tasks. Steps marked † are new; the rest exist today.

| # | Step | Owner |
|---|---|---|
| 1 | Save last month's per-agent income and per-head revenue and wage bill, then reset the month's counters | Task 3 |
| 2 † | January (month % 12 == 0, month ≥ 12): index the tax thresholds | Task 5 |
| 3 † | Issuance arm: issue or withdraw this month's coins | Task 4 |
| 4 † | Household interest accrual and instalments; charge-offs | Task 7 |
| 5 † | Firm credit lines for the month (cash-flow test on last month) | Task 6 |
| 6 † | Wage resets due this month; then the mean wage index, ⟨w⟩, state wage, co-op floor | Task 5 |
| 7 † | Household borrowing | Task 7 |
| 8 | Activations (H1, migration, E1, production, F1, W1); W1 draws on the line before a wage it cannot pay | Tasks 5–7 |
| 9 | Clearing | — |
| 10 † | Firm interest accrual and repayment, rollover or default | Task 6 |
| 11 | Co-op month end (may draw its line to top up the income floor) | Task 6 |
| 12–14 | State month end; wealth tax; deaths (bank claim first) | Task 7 |
| 15 † | Bank month end: profit, bank tax, payout, recapitalisation | Task 8 |
| 16 | Welfare | — |
| 17 † | Price index from this month's clearing; reference prices of firms founded this month; policy rate for next month | Tasks 3, 5 |
| 18 | Record | Task 3 |

So: interest and instalments before spending, lending before wages, firm repayment after clearing, dividends at month end before welfare (a treasury-owned bank's payout is paid out the same month), Taylor update at month end.

## File Structure

| File | Responsibility |
|---|---|
| `src/econostockes/money.py` (create) | `MoneyConfig`; pure functions for rates, accrual, annuities, the cash-flow test, the Taylor rule, the wage reset, the monthly price level |
| `src/econostockes/bank.py` (create) | `Bank`, `HouseholdLoan`, `BankMonth`: the bank's books, never coins |
| `src/econostockes/record.py` (modify) | `MonetaryRecord`; `MonthRecord.monetary: MonetaryRecord | None = None` (last field) |
| `src/econostockes/economy.py` (modify) | The new month steps, the wage index, credit in H1/F1/W1, deaths, identity |
| `src/econostockes/inflation.py` (create) | Measures over records: real net wealth, its Gini, top share and mobility, credit summary, growth rates, paired gains |
| `experiments/money_smoke.py` (create) | One seed of each stage 3 arm, results JSON |
| Tests | `tests/test_money.py`, `tests/test_bank.py`, `tests/test_economy_money.py`, `tests/test_economy_wages.py`, `tests/test_economy_firm_credit.py`, `tests/test_economy_household_credit.py`, `tests/test_inflation.py`, `tests/test_money_checks.py`, `tests/test_money_smoke.py` |

Test helper used below (each economy test file defines it):

```python
def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system, money_config=money)
BANK = dict(bank_enabled=True, price_response_enabled=True)
```

---

### Task 1: `MoneyConfig` and the pure rules

**Files:**
- Create: `src/econostockes/money.py`
- Modify: `src/econostockes/economy.py` (constructor only)
- Test: `tests/test_money.py`

**Interfaces:**
- Produces: `MoneyConfig` (frozen dataclass, fields and defaults as in Global Constraints); properties `is_default -> bool` (everything off, see Global Constraints), `credit_on -> bool` (`bank_enabled and (firm_credit_enabled or hh_credit_enabled)`).
- `monthly_rate_ppb(annual: float) -> int`
- `accrue_interest(principal: int, rate_ppb: int, milli: int) -> tuple[int, int]`: (whole coins charged, milli-coins left).
- `annuity_instalment(principal: int, rate_ppb: int, term: int) -> int`: ceil of P·r / (1 − (1 + r)⁻ⁿ), exact with `Fraction`; ceil(P / n) at r = 0; 0 for P = 0.
- `max_principal(budget: int, rate_ppb: int, term: int) -> int`: the largest whole P with `annuity_instalment(P) <= budget` (0 if budget ≤ 0).
- `default_probability(cash_flow: float, debt_service: float, risk_aversion: float) -> float`: Caiani's 1 / (1 + exp((cash_flow − ς·ds) / ds)); 0 when ds ≤ 0; no overflow warning for large exponents.
- `line_limit(cash_flow: int, sales: int, rate_ppb: int, config: MoneyConfig) -> int`: min(floor(`firm_credit_cap` × sales), largest X with `default_probability(cash_flow, X × (1/A + r), ς) <= firm_pd_target`), i.e. floor(cash_flow / ((ς + ln((1 − p*)/p*)) × (1/A + r))), with A = `firm_amortisation_months` (not the term: with A = 1 the line would be about a tenth of monthly cash flow and the sales cap would never bind); 0 if cash_flow ≤ 0 or sales ≤ 0.
- `risk_premium(pd: float) -> float`: annual, 12 × pd / (1 − pd) (loss given default 1: no collateral).
- `lending_room(equity: int, loans: int, bad_share: float, config: MoneyConfig) -> int`: max(floor(equity / (`capital_ratio_min` × (1 + β × bad_share))) − loans, 0); 0 when equity ≤ 0. (The fragility cap implies the capital floor, so one formula covers both.)
- `taylor_rate(last: float, inflation: float, unemployment: float, config: MoneyConfig) -> float`: max(0, ρ·last + (1 − ρ)·(`policy_rate` + γπ(π − π*) − γu(u − u*))).
- `wage_reset_growth(inflation_since_reset: float, shortfall: float, unemployment: float, config: MoneyConfig) -> float`: θ·π + catchup·max(shortfall, 0) − β·(u − u*)·`wage_reset_months`/12.
- `price_level(price: np.ndarray, goods_sold: np.ndarray) -> float`: spending-weighted mean of node prices, Σ p²g / Σ pg over priced nodes (spending at a node is p·g); NaN if no node has a price.
- `Economy.__init__(..., money_config: MoneyConfig | None = None)`: stores `self.money_config`; raises for a non-`MoneyConfig` and for non-default with Wright mode.

- [ ] **Step 1: Write the failing tests**

```python
import math
import numpy as np
import pytest
from econostockes.money import (MoneyConfig, monthly_rate_ppb, accrue_interest, annuity_instalment,
    max_principal, default_probability, line_limit, risk_premium, lending_room, taylor_rate,
    wage_reset_growth, price_level)

NAN = float("nan")
BAD = [("bank_enabled", 1), ("price_response_enabled", "on"), ("firm_credit_enabled", None),
       ("hh_credit_enabled", 0), ("capital_ratio_min", 0.0), ("capital_ratio_min", NAN),
       ("capital_fragility", -0.1), ("bank_equity_init", 1.5), ("bank_payout", NAN),
       ("bank_owner", "bank"), ("firm_credit_cap", 0), ("firm_loan_term", 0),
       ("firm_loan_term", 1.5), ("firm_amortisation_months", 0), ("firm_amortisation_months", 2.5),
       ("firm_pd_target", 0.0), ("firm_pd_target", 0.5),
       ("firm_risk_aversion", NAN), ("firm_spread", -0.01), ("firm_risk_premium", 1),
       ("legal_cost", 1.2), ("hh_borrow_trigger", -1), ("hh_borrow_target", NAN),
       ("hh_debt_cap", math.inf), ("hh_dsti_cap", 1.1), ("hh_loan_term", 0), ("hh_spread", NAN),
       ("hh_chargeoff_months", 0), ("hh_credit_ban", -1), ("hh_credit_ban", True),
       ("price_index_months", 0), ("wage_reset_months", 0), ("wage_indexation", 1.1),
       ("wage_catchup", NAN), ("wage_slack_beta", -0.1), ("u_star", 1.5), ("wage_floor", "yes"),
       ("new_firm_wage_index", "two"), ("index_thresholds", None), ("policy_rate_rule", "auto"),
       ("policy_rate", NAN), ("inflation_target", -0.01), ("taylor_gamma_pi", NAN),
       ("taylor_gamma_u", -1), ("rate_smoothing", 1.5), ("issuance_rate", NAN),
       ("issuance_target", "banks"), ("issuance_path", (1, 2.5)), ("issuance_path", (True,)),
       ("issuance_path", [1, 2])]

@pytest.mark.parametrize("name,value", BAD)
def test_bad_value_raises_naming_the_field(name, value):
    with pytest.raises(ValueError, match=name):
        MoneyConfig(**{name: value})

def test_rate_and_path_together_raise():
    with pytest.raises(ValueError, match="issuance_path"):
        MoneyConfig(issuance_rate=0.01, issuance_path=(5,))

def test_defaults_are_off_and_pinned():
    c = MoneyConfig()
    assert c.is_default and not c.credit_on
    assert (c.capital_ratio_min, c.bank_payout, c.firm_credit_cap, c.hh_debt_cap, c.hh_loan_term,
            c.wage_indexation, c.rate_smoothing) == (0.08, 0.6, 1.5, 3.0, 24, 0.6, 0.9)
    assert not MoneyConfig(price_response_enabled=True).is_default
    assert not MoneyConfig(issuance_path=(0,)).is_default
    assert MoneyConfig(firm_credit_cap=4.0, policy_rate_rule="fixed").is_default

def test_accrual_in_milli_coins():
    r = monthly_rate_ppb(0.12)
    assert r == 10_000_000
    assert accrue_interest(100, r, 0) == (1, 0)
    coins, milli = accrue_interest(50, r, 0)
    assert (coins, milli) == (0, 500) and accrue_interest(50, r, milli) == (1, 0)

def test_annuity():
    r = monthly_rate_ppb(0.12)
    assert annuity_instalment(150, r, 24) == 8 and annuity_instalment(90, r, 24) == 5
    assert annuity_instalment(100, 0, 24) == 5 and annuity_instalment(0, r, 24) == 0
    assert max_principal(8, r, 24) == 169 and max_principal(20, r, 24) == 424
    assert max_principal(2, r, 24) == 42 and max_principal(0, r, 24) == 0

def test_cash_flow_test():
    assert default_probability(10.0, 0.0, 3.92) == 0.0
    assert default_probability(3.92 * 50, 50.0, 3.92) == pytest.approx(0.5)
    assert default_probability(1e6, 1.0, 3.92) < 1e-9
    assert default_probability(-1e6, 1.0, 3.92) == pytest.approx(1.0)
    r = monthly_rate_ppb(0.04)
    assert line_limit(400, 1000, r, MoneyConfig()) == 489
    assert line_limit(400, 1000, r, MoneyConfig(firm_amortisation_months=1)) == 42
    assert line_limit(100, 100, r, MoneyConfig(firm_risk_aversion=0.5, firm_loan_term=12)) == 150
    assert line_limit(0, 1000, r, MoneyConfig()) == 0
    assert risk_premium(0.004) == pytest.approx(12 * 0.004 / 0.996)

def test_lending_room():
    c = MoneyConfig()
    assert lending_room(80, 0, 0.0, c) == 1000 and lending_room(80, 0, 0.5, c) == 666
    assert lending_room(80, 1000, 0.0, c) == 0 and lending_room(0, 0, 0.0, c) == 0
    assert lending_room(-5, 0, 0.0, c) == 0

def test_taylor_rule():
    c = MoneyConfig()
    assert taylor_rate(0.02, 0.02, 0.25, c) == pytest.approx(0.02)
    assert taylor_rate(0.02, 0.04, 0.25, c) == pytest.approx(0.9 * 0.02 + 0.1 * 0.042)
    assert taylor_rate(0.0, -0.5, 0.25, c) == 0.0

def test_wage_reset_growth():
    c = MoneyConfig()
    assert wage_reset_growth(0.10, 0.0, 0.25, c) == pytest.approx(0.06)
    assert wage_reset_growth(0.10, 0.05, 0.25, c) == pytest.approx(0.08)
    assert wage_reset_growth(0.0, -0.2, 0.35, c) == pytest.approx(-0.03)

def test_price_level():
    assert price_level(np.array([2.0, 4.0, NAN]), np.array([10, 5, 0])) == pytest.approx(3.0)
    assert math.isnan(price_level(np.array([NAN, NAN]), np.array([0, 0])))
```

Add to the same file an economy test: `test_economy_rejects_bad_money_config` — `money_config="x"` raises `ValueError` matching `money_config`; `MoneyConfig(bank_enabled=True)` with `revenue_rule="wright"` raises matching `wright`; `MoneyConfig(firm_credit_cap=4.0)` with Wright mode is accepted (it is default).

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_money.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `money.py` and the constructor argument.** Reuse the `_require_range` style of `system.py` (copy, do not import a private name). `issuance_path` must be a `tuple`; store it as a tuple of Python ints.

- [ ] **Step 4: Run tests to verify they pass**, then `uv run pytest -q` (both seeded-regression tests unmodified).

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/money.py src/econostockes/economy.py tests/test_money.py
git commit -m "feat: money configuration and the pure credit and price rules"
```

---

### Task 2: The bank's books

**Files:**
- Create: `src/econostockes/bank.py`
- Test: `tests/test_bank.py`

**Interfaces:**
- Consumes: `accrue_interest`, `annuity_instalment`, `lending_room` (Task 1).
- `HouseholdLoan` (mutable dataclass): `principal: int`, `instalment: int`, `rate_ppb: int`, `milli: int = 0`.
- `BankMonth` (dataclass, all int, zero at month start): `new_loans`, `principal_repaid`, `interest_paid`, `interest_capitalised`, `firm_write_offs`, `hh_write_offs`, `legal_costs`, `bank_tax`, `bank_payout`, `recap_from_treasury`, `recap_created`, `bank_failures`, `firm_defaults`, `hh_chargeoffs`.
- `Bank(equity: int, n_agents: int)`. Attributes: `equity`, `equity0`, `loans`, `created` (recapitalisation coins created), `coins_out` (net coins the bank has put into M, cumulative); per agent/head arrays `firm_debt`, `firm_milli`, `firm_rate_ppb` (int64), `firm_had_debt` (bool, this month), `hh_missed`, `ban_until` (int64; credit allowed from that month on); `hh_loans: dict[int, list[HouseholdLoan]]`; `month: BankMonth`.
- Methods (each raises `ValueError` for a negative amount or one larger than the balance it reduces); the caller moves the coins:
  - `start_month() -> None`: new `BankMonth`, clear `firm_had_debt` except heads still in debt; push last month's write-offs into the 3-month window.
  - `lend_firm(head, amount)`; `lend_household(agent, principal, rate_ppb, term) -> HouseholdLoan` (instalment from `annuity_instalment`): L += amount, `coins_out` += amount, `new_loans` += amount.
  - `accrue_firm(head) -> int`; `accrue_household(loan) -> int`: whole coins of interest now due (milli remainder kept).
  - `firm_payment(head, interest, principal)`; `household_payment(agent, loan, interest, principal)`: E += interest, L −= principal, `coins_out` −= both; a household loan at principal 0 is removed.
  - `firm_capitalise(head, interest)`; `household_capitalise(loan, interest)`: E += interest, L += interest (`interest_capitalised`).
  - `firm_write_off(head) -> int`; `household_write_off(agent) -> int`: the whole balance; L −= it, E −= it.
  - `pay_out(coins, kind)` with kind in `"tax"`, `"payout"`, `"legal"`: E −= coins, `coins_out` += coins.
  - `recapitalise(from_treasury, created)`: E += both, `coins_out` −= from_treasury, `self.created` += created, `bank_failures` += 1.
  - `household_debt(agent) -> int`, `household_debts() -> np.ndarray` (N,), `instalments_due(agent) -> int`, `banned(agent, month) -> bool`, `bad_debt_share() -> float` (write-offs W of this month and the two before ÷ (W + loans now), 0 when both are 0; Dosi's ratio over one quarter), `room(config) -> int` (`lending_room` with that share), `profit() -> int` (this month: interest paid + interest capitalised − write-offs − legal costs), `identity_gap() -> int` (`equity − loans + coins_out − equity0 − created`, always 0).

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pytest
from econostockes.bank import Bank
from econostockes.money import MoneyConfig, monthly_rate_ppb

def test_every_operation_keeps_the_books():
    b = Bank(equity=100, n_agents=5)
    b.lend_firm(0, 50); b.firm_payment(0, interest=2, principal=30)
    loan = b.lend_household(1, 90, monthly_rate_ppb(0.12), 24)
    assert loan.instalment == 5 and b.loans == 110
    b.household_payment(1, loan, interest=1, principal=4); b.household_capitalise(loan, 1)
    b.firm_write_off(0); b.pay_out(3, "payout"); b.recapitalise(from_treasury=5, created=7)
    assert b.identity_gap() == 0 and b.loans == 87 and b.firm_debt[0] == 0
    assert b.equity == 100 + 2 + 1 + 1 - 20 - 3 + 12 and b.created == 7
    assert b.month.new_loans == 140 and b.month.bank_failures == 1

def test_paid_off_loan_is_removed():
    b = Bank(equity=10, n_agents=2)
    loan = b.lend_household(0, 5, 0, 1)
    b.household_payment(0, loan, interest=0, principal=5)
    assert b.hh_loans.get(0, []) == [] and b.household_debt(0) == 0

@pytest.mark.parametrize("call", [
    lambda b: b.lend_firm(0, -1), lambda b: b.firm_payment(0, 0, 1), lambda b: b.pay_out(-2, "tax"),
    lambda b: b.pay_out(1, "gift")])
def test_bad_amounts_raise(call):
    with pytest.raises(ValueError):
        call(Bank(equity=10, n_agents=2))

def test_room_tightens_with_bad_debt():
    b = Bank(equity=80, n_agents=2)
    assert b.room(MoneyConfig()) == 1000 and b.bad_debt_share() == 0.0
    b.lend_firm(0, 100); b.firm_write_off(0)
    assert b.bad_debt_share() == pytest.approx(1.0)
    assert b.equity < 0 and b.room(MoneyConfig()) == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_bank.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `bank.py`.**

- [ ] **Step 4: Run tests to verify they pass.**

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/bank.py tests/test_bank.py
git commit -m "feat: the bank's books with an exact identity"
```

---

### Task 3: Month order, price index, central bank, monetary record

**Files:**
- Modify: `src/econostockes/economy.py`, `src/econostockes/record.py`
- Test: `tests/test_economy_money.py`

**Interfaces:**
- Consumes: Tasks 1–2.
- `MonetaryRecord` (frozen dataclass in `record.py`): floats `price_level`, `price_index`, `inflation_month` (NaN in month 1), `inflation_year` (NaN before 13 months of index), `policy_rate` (annual, in force this month), `mean_wage_index`; ints `money_stock`, `money_change` (M this month end − M last month end; M₀ for the first), `loans`, `bank_equity`, `created` (C, cumulative), `identity_gap`, `issued`, `withdrawn`, `firms` (capitalist and co-op heads at month end), `firms_with_loan` (heads in debt at some point this month), `households_with_debt`, and every `BankMonth` field; per-agent `(N,)` arrays `agent_debt`, `agent_instalments` (due this month), `agent_income` (expected income used this month), `agent_bank_payout`, `firm_debt` (per head, month end), `wage_index` (per head). Fields not yet produced stay 0 / zeros / ones (wage index) until their task.
- `MonthRecord.monetary: MonetaryRecord | None = None` (new last field); `None` when `money_config.is_default`.
- Step 1 saves, per agent/head, `_income_last` (Task 7's expected income), `_revenue_last` and `_wages_paid_last` (Task 6's sales and cash flow), and `_unemployment_last` (unemployed share at last month end; Task 5).
- `_inflation_month` is the value behind `MonetaryRecord.inflation_month`.
- `Economy`: `bank: Bank | None` (when `bank_enabled`, `Bank(floor(bank_equity_init × M₀), N)`); `price_index: float` (NaN until the first price); `policy_rate: float` (starts at `policy_rate`); `money_identity_gap() -> int` (M + E − L − (M₀ + E₀ + C)); private `_money_month_start()` (steps 1–7, in order, each a method; later tasks fill them) and `_money_month_end()` (steps 15 and 17), both skipped entirely when `is_default`; `_update_price_index()`; `_update_policy_rate()`.
- Price index: `price_level` of this month's clearing; the index is the mean of the last `price_index_months` non-NaN levels; a month without prices adds nothing (the index keeps its value, inflation that month 0). Inflation for the Taylor rule: index_t / index_{t−12} − 1, and π* (no gap) before 12 months. Unemployment: unemployed share at month end. Fixed rule: the rate stays `policy_rate`.

- [ ] **Step 1: Write the failing tests**

```python
def test_no_record_by_default():
    assert economy().step_month().monetary is None

def test_price_index_is_the_mean_of_recent_levels():
    recs = run(economy(MoneyConfig(price_response_enabled=True), n=300, k=3), 8)
    levels = [r.monetary.price_level for r in recs]
    assert recs[5].monetary.price_index == pytest.approx(np.nanmean(levels[3:6]))
    assert all(math.isnan(r.monetary.inflation_year) for r in recs)

def test_month_without_prices_keeps_the_index():
    e = economy(MoneyConfig(price_response_enabled=True), n=100)
    rec = e.step_month(); before = e.price_index
    e._month_price[:] = np.nan; e._month_goods_sold[:] = 0
    e._update_price_index()
    assert e.price_index == before and e._inflation_month == 0.0
    e._update_policy_rate()
    assert math.isfinite(e.policy_rate)

def test_starting_equity_and_identity():
    e = economy(MoneyConfig(bank_enabled=True, firm_credit_enabled=False,
                            hh_credit_enabled=False, bank_equity_init=0.05), n=400)
    assert e.bank.equity == 2_000
    for rec in run(e, 12):
        assert rec.monetary.identity_gap == 0 and rec.monetary.bank_equity == 2_000

def test_fixed_rate_stays_and_taylor_follows_the_rule():
    fixed = run(economy(MoneyConfig(price_response_enabled=True, policy_rate_rule="fixed")), 15)
    assert all(r.monetary.policy_rate == 0.02 for r in fixed)
    recs = run(economy(MoneyConfig(price_response_enabled=True), n=300), 15)
    r13, r14 = recs[13].monetary, recs[14].monetary
    u = recs[13].class_counts[:, UNEMPLOYED].sum() / 300
    assert r14.policy_rate == pytest.approx(
        taylor_rate(r13.policy_rate, r13.inflation_year, u, MoneyConfig()))
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_economy_money.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement** the month order table's skeleton (steps 1–18 as named methods, empty where a later task fills them), the price index, the policy rate, the record and the identity. Add a "Money and prices" section to the module docstring stating the month order; each later task adds its rules there.

- [ ] **Step 4: Run tests to verify they pass**, then `uv run pytest -q`.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py src/econostockes/record.py tests/test_economy_money.py
git commit -m "feat: month order for money, price index, policy rate and monetary record"
```

---

### Task 4: Issuance control arm

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: additions to `tests/test_economy_money.py`

**Interfaces:**
- `Economy._issuance_step() -> None` (month step 3). This month's amount x: `floor(issuance_rate × total_money())` under the rate, else `issuance_path[month]` (0 past its end). Group: `"everyone"` all agents (to `money`); `"treasury"` the treasury; `"employers"` every firm head with staff (capitalist head's `money`, co-op and state `firm_cash`). x + carry is split in equal whole shares; the indivisible remainder is carried to next month's amount (`_issue_carry`, not money). A negative amount takes the share from each member, capped at what it holds; the cap's shortfall is not carried. This month's `_issued`, `_withdrawn` go to the record; C += issued − withdrawn. No group member (no employers) → nothing issued, the amount carried.

- [ ] **Step 1: Write the failing tests**

```python
def test_rate_issuance_to_everyone():
    e = economy(MoneyConfig(issuance_rate=0.01), n=400)
    e._issuance_step()
    assert (e.money == 101).all() and e._issued == 400 and e.money_identity_gap() == 0

def test_issuance_to_treasury_and_employers():
    e = economy(MoneyConfig(issuance_rate=0.01, issuance_target="treasury"), n=400)
    e._issuance_step(); assert e.treasury == 400
    e = economy(MoneyConfig(issuance_path=(400,), issuance_target="employers"),
                n=400, system=SystemConfig(firm_type_weights=(0.5, 0.5, 0)))
    e._hire(0, 2); e.firm_type[0] = CAPITALIST; e._hire(1, 3); e.firm_type[1] = COOPERATIVE
    e._issuance_step()
    assert e.money[0] == 300 and e.firm_cash[1] == 200

def test_path_carries_the_remainder_and_ends():
    e = economy(MoneyConfig(issuance_path=(250, 250)), n=200)
    e._issuance_step(); assert (e.money == 101).all() and e._issue_carry == 50
    e.month = 1; e._issuance_step(); assert e._issue_carry == 100
    e.month = 2; e._issuance_step(); assert e._issued == 0

def test_withdrawal_is_capped_at_money():
    e = economy(MoneyConfig(issuance_path=(-40_000,)), n=200)
    e.money[:100] = 0; e.money[100:] = 150
    e._issuance_step()
    assert (e.money == 0).all() and e._withdrawn == 15_000 and e.money_identity_gap() == 0
```

- [ ] **Step 2: Run to verify they fail.** `uv run pytest tests/test_economy_money.py -v -k "issuance or path or withdrawal"` — FAIL.

- [ ] **Step 3: Implement `_issuance_step`.**

- [ ] **Step 4: Run to verify they pass**, then `uv run pytest -q`.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_money.py
git commit -m "feat: issuance control arm with rate, target group and money path"
```

---

### Task 5: Wage index and price response

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_wages.py`

**Interfaces:**
- Consumes: `wage_reset_growth` (Task 1); the price index (Task 3); `_credit_money(head)` (defined here as `int(money[head])`, extended in Tasks 6–7).
- `Economy.wage_index: np.ndarray` (N,) float, 1.0; per head private `_founded_month`, `_index_at_found` (W₀), `_price_at_found` (P₀), `_price_at_reset` (P at last reset).
- Founding (capitalist): W = staff-weighted mean index of capitalist firms (1.0 if none) when `new_firm_wage_index == "mean"`, else 1.0; P₀ and P at last reset are set at month step 17 of the founding month (the index at that month's end).
- W1 for a capitalist firm: draw u from [`wage_min`, `wage_max`] as today; w = `round(W × u)` (with W = 1.0 exactly u, so the draw stream is unchanged).
- `_wage_resets()` (step 6): a capitalist firm resets at the start of month t when t > founded and (t − founded) % `wage_reset_months` == 0. g = `wage_reset_growth(P/P_reset − 1, W₀·P_reset/(P₀·W) − 1, u_last, config)` with P the index at the end of last month and u_last last month's unemployed share; a NaN price ratio counts as 0. If `wage_floor` and g < 0 and the firm can pay (`_credit_money(head) >= staff × round(W × average_wage)`), g = 0. W ← W × (1 + g); P_reset ← P. The shortfall is the real gap left at the previous reset, so this period's inflation enters through θ only.
- Then (decision 11): mean index Ī (staff-weighted over capitalist firms, 1.0 if none); `_two_avg_wage = round(Ī × (wage_min + wage_max))`; the marginal-revenue test uses Ī × `average_wage`; state wage `round((1 + state_wage_premium) × Ī × average_wage)`, at least 1; co-op floor `ceil(coop_income_floor × Ī × average_wage)`. When `price_response_enabled` is off none of these is recomputed (today's constants stay).
- `_index_thresholds()` (step 2, `price_response_enabled` and `index_thresholds`): reference index I_ref = the index at the end of month 12; each January from month 12 on, `self.policy` becomes `dataclasses.replace(base_policy, income_tax_threshold=round(base × I/I_ref), wealth_tax_exemption=round(base × I/I_ref))` (a `None` threshold stays `None`). Welfare amounts need no rule: they follow the treasury's take.
- H1 and F1 compare `2 × _credit_money(c)` with `_two_avg_wage` instead of `2 × money[c]` (identical while `_credit_money` is money).

- [ ] **Step 1: Write the failing tests**

```python
PR = MoneyConfig(price_response_enabled=True)

def test_wages_scale_with_the_index():
    e = economy(PR, wage_min=50, wage_max=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0; e.money[0] = 500
    e._wage_payment_rule(0)
    assert e.money[1] == 100 + 100                 # 100 at the start plus a wage of 2 x 50

def test_reset_on_the_anniversary():
    e = economy(PR, n=50)
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e._founded_month[0] = 0
    e._price_at_found[0] = e._price_at_reset[0] = 10.0; e._index_at_found[0] = 1.0
    e.price_index = 11.0; e._unemployment_last = 0.25
    e.month = 11; e._wage_resets(); assert e.wage_index[0] == 1.0
    e.month = 12; e._wage_resets(); assert e.wage_index[0] == pytest.approx(1.06)
    e.price_index = 11.0; e.month = 24; e._wage_resets()
    assert e.wage_index[0] == pytest.approx(1.06 * (1 + 0.4 * (1.1 / 1.06 - 1)))

def test_wage_floor_unless_the_firm_cannot_pay():
    def cut(money):
        e = economy(PR, n=50); e._hire(0, 1); e.firm_type[0] = CAPITALIST
        e._founded_month[0] = 0; e._price_at_found[0] = e._price_at_reset[0] = 10.0
        e._index_at_found[0] = 1.0; e.price_index = 10.0; e._unemployment_last = 0.45
        e.money[0] = money; e.month = 12; e._wage_resets()
        return e.wage_index[0]
    assert cut(1000) == 1.0 and cut(0) == pytest.approx(1 - 0.3 * 0.2)

def test_new_firm_index_and_mean_wage():
    for mode, expected in (("mean", 2.0), ("one", 1.0)):
        e = economy(MoneyConfig(price_response_enabled=True, new_firm_wage_index=mode), n=50)
        e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0
        e.money[:] = 0; e.money[2] = 500
        e._hiring_rule(3)                          # only agent 2 can be drawn; it founds a firm
        assert e.employer[3] == 2 and e.wage_index[2] == expected

def test_mean_index_moves_thresholds_and_state_wage():
    e = economy(PR, n=50, system=SystemConfig(firm_type_weights=(0.5, 0, 0.5)))
    e._hire(0, 1); e.firm_type[0] = CAPITALIST; e.wage_index[0] = 2.0
    e.month = 1; e._wage_resets()
    assert e._two_avg_wage == 200 and e._state_wage == 110
    e.money[:] = 0; e.money[2] = 60; e._hiring_rule(3)
    assert e.employer[3] == -1                     # 60 coins no longer exceed <w> = 100

def test_thresholds_indexed_each_january():
    pol = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.3, income_tax_threshold=500,
                       wealth_tax_rate=0.01, wealth_tax_exemption=100)
    e = economy(PR, policy=pol); e._index_ref = 10.0; e.price_index = 12.0
    e.month = 24; e._index_thresholds()
    assert e.policy.income_tax_threshold == 600 and e.policy.wealth_tax_exemption == 120
    e = economy(MoneyConfig(price_response_enabled=True, index_thresholds=False), policy=pol)
    e._index_ref = 10.0; e.price_index = 12.0; e.month = 24; e._index_thresholds()
    assert e.policy.income_tax_threshold == 500
```

(Adjust the private names to the implementation if needed, keeping each assertion. `_index_ref` is I_ref.)

- [ ] **Step 2: Run to verify they fail.** `uv run pytest tests/test_economy_wages.py -v` — FAIL.

- [ ] **Step 3: Implement** the wage index, resets, mean-wage rules and threshold indexation.

- [ ] **Step 4: Run to verify they pass**, then `uv run pytest -q`.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_wages.py
git commit -m "feat: employer wage index, staggered resets and price-indexed thresholds"
```

---

### Task 6: Firm credit

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_firm_credit.py`

**Interfaces:**
- Consumes: `line_limit`, `default_probability`, `risk_premium`, `monthly_rate_ppb` (Task 1); `Bank` (Task 2); `_credit_money` (Task 5).
- `Economy.firm_line: np.ndarray` (N,) int64, set at step 5; `_unused_line(head) -> int` = max(line − debt, 0).
- `_set_firm_lines()` (step 5; bank and `firm_credit_enabled`): for every capitalist and co-op head not banned, with base rate r = policy rate + `firm_spread`: line = `line_limit(OCF, sales, r)` where sales = last month's revenue of the firm (capitalist: owner's revenue; co-op: firm revenue) and OCF = sales − last month's wage bill (co-op: member distributions). State firms, heads without a firm, firms founded this month and banned heads get 0. The line's rate: r + `risk_premium(PD)` when `firm_risk_premium`, PD = `default_probability(OCF, balance × (1/A + r), ς)` evaluated at repayment on the balance drawn (premium ≤ 12·p*/(1 − p*) by construction of the line); stored in `bank.firm_rate_ppb`.
- `_borrow_for_wage(head, shortfall) -> bool`: borrows the whole shortfall if it fits both the unused line and `bank.room()`, crediting the owner's `money` (capitalist) or `firm_cash` (co-op); else borrows nothing. W1 for a capitalist firm: when `money < w`, call it before Wright's [0, m] fallback; if it succeeds pay w.
- Co-op: in `_coop_month_end`, when the income-floor top-up exceeds the reserve, the co-op borrows the gap through `_borrow_for_wage`.
- `_credit_money(c)` += `_unused_line(c)` (H1 cash condition and F1 affordability; H1 weights still use `money`).
- `_firm_repayments()` (step 10): for each head with debt: interest = `bank.accrue_firm(head)`; due = interest + ceil(balance / `firm_loan_term`); account = owner's `money` (capitalist, also a closed capitalist firm: the owner is liable) or `firm_cash` (live co-op). First pay min(due, this month's revenue, account), interest first. If something is unpaid and the firm is alive and passes the test on this month (PD of the balance ≤ `firm_pd_target` with this month's OCF, and balance ≤ cap × this month's sales), the rest rolls: unpaid interest is capitalised. Otherwise the whole balance falls due and is paid from what is left in the account; any shortfall is a **default**: unpaid interest capitalised, balance written off, `floor(legal_cost × written-off)` paid from equity to the treasury (`pay_out(.., "legal")`; the identity needs the resolution cost to land somewhere, and the treasury is the court), head banned until month + `hh_credit_ban`, `firm_defaults` += 1. The firm then continues or closes under Wright's rules.
- Co-op ending (`_end_firm` of a co-op with debt, before the asset lock): the bank takes up to the debt from `firm_cash`, the rest is written off with the legal cost; members are not liable.
- `bank_equity_init = 0` gives room 0: no line is ever drawn.

- [ ] **Step 1: Write the failing tests**

```python
FIRM = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1)

def firm(e, head=0, staff=(1,), money=0, sales=1000, wages=600):
    for w in staff: e._hire(head, w)
    e.firm_type[head] = CAPITALIST; e.money[head] = money
    e._revenue_last[head] = sales; e._wages_paid_last[head] = wages; e._founded_month[head] = -1

def test_line_follows_the_cash_flow_test():
    e = economy(FIRM); firm(e); e._set_firm_lines()
    assert e.firm_line[0] == 489
    e.bank.ban_until[0] = 99; e._set_firm_lines(); assert e.firm_line[0] == 0

def test_state_firms_get_no_line():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 0, 1)))
    firm(e); e.firm_type[0] = STATE; e._set_firm_lines()
    assert e.firm_line[0] == 0

def test_firm_borrows_the_wage_shortfall():
    e = economy(FIRM, wage_min=50, wage_max=50); firm(e, money=10); e.firm_line[0] = 42
    e._wage_payment_rule(0)
    assert e.money[1] == 150 and e.bank.firm_debt[0] == 40 and e.money_identity_gap() == 0

def test_no_borrowing_when_the_line_is_short():
    e = economy(FIRM, wage_min=50, wage_max=50); firm(e, money=10); e.firm_line[0] = 30
    e._wage_payment_rule(0)
    assert e.bank.firm_debt[0] == 0 and 100 <= e.money[1] <= 110

def test_bank_without_equity_lends_nothing():
    e = economy(MoneyConfig(bank_enabled=True, bank_equity_init=0.0), wage_min=50, wage_max=50)
    firm(e, money=10); e.firm_line[0] = 42; e._wage_payment_rule(0)
    assert e.bank.loans == 0 and e.money_identity_gap() == 0

def test_hiring_and_firing_count_the_unused_line():
    e = economy(FIRM); firm(e, staff=(1, 2), money=50); e.firm_line[0] = 50
    e._firing_rule(0); assert len(e.employees_of(0)) == 2
    e.firm_line[0] = 0; e._firing_rule(0); assert len(e.employees_of(0)) == 1
    e = economy(FIRM); firm(e, money=30); e.money[1:] = 0; e.firm_line[0] = 30
    e._hiring_rule(5); assert e.employer[5] == 0

def borrowed(e, amount, keep):
    """Lend `amount` to head 0 as coins in its account, then move all but `keep` to agent 2."""
    e.bank.lend_firm(0, amount); e.money[0] += amount
    e.money[2] += e.money[0] - keep; e.money[0] = keep

def test_repayment_rollover_and_default():
    # paid from this month's revenue (100 coins at 4%/yr accrue 333 milli: no whole coin yet)
    e = economy(FIRM); firm(e); borrowed(e, 100, keep=600); e._agent_revenue[0] = 500
    e._firm_repayments()
    assert e.bank.firm_debt[0] == 0 and e.money[0] == 500 and e.money_identity_gap() == 0
    # nothing in the account, but this month's cash flow passes the test: rolled
    e = economy(FIRM); firm(e); borrowed(e, 20, keep=0)
    e._agent_revenue[0] = 1000; e._agent_wages_paid[0] = 0; e._firm_repayments()
    assert e.bank.firm_debt[0] == 20 and e.bank.month.firm_defaults == 0
    # short and fails: owner pays all it has, 70 written off, 7 legal cost to the treasury, ban
    e = economy(FIRM); firm(e); borrowed(e, 100, keep=30); e._agent_revenue[0] = 0
    t0 = e.treasury; e._firm_repayments()
    assert e.money[0] == 0 and e.bank.firm_debt[0] == 0 and e.bank.month.firm_write_offs == 70
    assert e.treasury - t0 == e.bank.month.legal_costs == 7 and e.bank.month.firm_defaults == 1
    assert e.bank.ban_until[0] == e.month + 60 and e.money_identity_gap() == 0

def test_coop_debt_is_recovered_from_its_reserve():
    e = economy(FIRM, system=SystemConfig(firm_type_weights=(0, 1, 0)))
    e._hire(0, 1); e.firm_type[0] = COOPERATIVE
    e.bank.lend_firm(0, 50); e.firm_cash[0] = 30; e.money[2] += 20; t0 = e.treasury
    e._dissolve(0)
    assert e.bank.firm_debt[0] == 0 and e.bank.month.firm_write_offs == 20
    assert e.treasury - t0 == 2 and e.money_identity_gap() == 0

def test_identity_every_month_with_firm_credit():
    e = economy(FIRM, n=300, k=3)
    recs = run(e, 24)
    assert all(r.monetary.identity_gap == 0 for r in recs)
    assert sum(r.monetary.new_loans for r in recs) > 0
```

(`_revenue_last`/`_wages_paid_last` are last month's per-head revenue and wage bill saved at step 1; `_agent_revenue`/`_agent_wages_paid` are this month's. This month's sales are this month's revenue.)

- [ ] **Step 2: Run to verify they fail.** `uv run pytest tests/test_economy_firm_credit.py -v` — FAIL.

- [ ] **Step 3: Implement** lines, borrowing in W1 and the co-op top-up, the line in H1/F1, repayment, rollover, default, co-op recovery.

- [ ] **Step 4: Run to verify they pass**, then `uv run pytest -q`.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_firm_credit.py
git commit -m "feat: firm working-capital credit with cash-flow test, rollover and default"
```

---

### Task 7: Household credit and death

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: `tests/test_economy_household_credit.py`

**Interfaces:**
- Consumes: `annuity_instalment`, `max_principal` (Task 1); `Bank` (Task 2); `_credit_money` (Tasks 5–6).
- Expected income `_income_last[i]` (saved at step 1): last month's gross wage income + co-op member income + welfare + max(revenue − wages paid, 0).
- `_household_instalments()` (step 4, bank and `hh_credit_enabled`): per agent, interest of each loan accrues (`bank.accrue_household`); the month's total due is Σ min(instalment, principal + interest). If money covers it all, every loan is paid (interest first) and `hh_missed` resets; otherwise none is paid, each loan's interest is capitalised and `hh_missed` += 1; at `hh_chargeoff_months` all the agent's loans are written off (`hh_chargeoffs` += 1) and the agent is banned until month + `hh_credit_ban`. `agent_instalments` records the total due.
- `_household_borrowing()` (step 7): an agent not banned with income y > 0 and money < `hh_borrow_trigger` × y borrows X = min(floor(`hh_borrow_target` × y) − money, floor(`hh_debt_cap` × y) − debt, `max_principal(floor(hh_dsti_cap × y) − instalments, r, term)`, `bank.room()`), if X ≥ 1, at r = policy rate + `hh_spread` (fixed for the loan's life), term `hh_loan_term`. Loans stack. Agents are served in index order.
- `_credit_money(c)` −= `bank.household_debt(c)` (decision 7, also in F1).
- `_bank_claim_at_death(agent)` (in `_die`, before the estate tax): claim = Σ principal + whole coins of accrued interest; the estate pays min(claim, money), interest first; the shortfall is written off. Then estate tax on what is left, then the heir, who starts with no loans, `hh_missed` 0 and no ban. The dead agent's firm line stays with the firm (the heir keeps the firm).

- [ ] **Step 1: Write the failing tests**

```python
HH = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.1)

def test_household_borrows_to_its_target():
    e = economy(HH); e._income_last[0] = 50; e.money[0] = 10
    e._household_borrowing()
    loan, = e.bank.hh_loans[0]
    assert e.money[0] == 100 and loan.principal == 90 and loan.instalment == 5
    assert e.money_identity_gap() == 0

def test_payment_cap_binds():
    e = economy(HH); e._income_last[0] = 50; e.money[0] = 0
    e.bank.lend_household(0, 100, monthly_rate_ppb(0.12), 24); e.bank.hh_loans[0][0].instalment = 18
    e._household_borrowing()
    assert e.bank.household_debt(0) == 100 + 42

def test_no_loan_without_income_when_banned_or_above_trigger():
    e = economy(HH); e._income_last[0] = 0; e.money[0] = 0
    e._income_last[1] = 50; e.bank.ban_until[1] = 99; e.money[1] = 0
    e._income_last[2] = 50; e.money[2] = 60
    e._household_borrowing()
    assert e.bank.loans == 0 and e.money[0] == 0

def borrow_90(e):
    """Agent 0 borrows 90 at 12%/yr over 24 months (instalment 5) and holds 100 coins."""
    e._income_last[0] = 50; e.money[0] = 10; e._household_borrowing()

def move_out(e, keep):
    e.money[1] += e.money[0] - keep; e.money[0] = keep

def test_instalments_and_charge_off():
    e = economy(HH); borrow_90(e); move_out(e, 0)
    for month in range(3):
        e.month = month; e._household_instalments()
    assert e.bank.household_debt(0) == 0 and e.bank.month.hh_chargeoffs == 1
    assert e.bank.ban_until[0] == 2 + 60 and e.money_identity_gap() == 0

def test_missed_count_resets_after_a_payment():
    e = economy(HH); borrow_90(e); move_out(e, 0)
    e._household_instalments(); e._household_instalments()   # 1 coin of interest capitalised
    e.money[0] = 100; e.money[1] -= 100; e._household_instalments()
    assert e.bank.hh_missed[0] == 0 and e.money[0] == 95 and e.bank.household_debt(0) == 87

def test_hiring_test_is_net_of_consumer_debt():
    e = economy(HH); e.money[:] = 0; e.money[2] = 80
    e.bank.lend_household(2, 60, 0, 24)
    e._hiring_rule(3)
    assert e.employer[3] == -1

DEATH = PolicyConfig(death_rate=0.5, estate_tax_rate=0.5)

def test_death_pays_the_bank_first():
    e = economy(HH, policy=DEATH); borrow_90(e)          # no interest accrued yet: claim 90
    e._die(0)
    assert e.money[0] == 5 and e.treasury == 5          # estate 10, tax 5, heir 5
    assert e.bank.household_debt(0) == 0 and e.money_identity_gap() == 0

def test_death_with_debt_above_estate():
    e = economy(HH, policy=DEATH); borrow_90(e); move_out(e, 30)
    e.bank.hh_missed[0] = 2; e.bank.ban_until[0] = 50
    e._die(0)
    assert e.money[0] == 0 and e.treasury == 0 and e.bank.month.hh_write_offs == 60
    assert e.bank.hh_missed[0] == 0 and not e.bank.banned(0, 1) and e.money_identity_gap() == 0

def test_identity_every_month_with_household_credit():
    pol = PolicyConfig(income_tax_rate=0.2, welfare_target="unemployed", death_rate=0.01,
                       estate_tax_rate=0.3)
    recs = run(economy(HH, n=300, k=3, policy=pol), 24)
    assert all(r.monetary.identity_gap == 0 for r in recs)
    assert max(r.monetary.households_with_debt for r in recs) > 0
```

- [ ] **Step 2: Run to verify they fail.** `uv run pytest tests/test_economy_household_credit.py -v` — FAIL.

- [ ] **Step 3: Implement** instalments, borrowing, the net-of-debt tests and the death order.

- [ ] **Step 4: Run to verify they pass**, then `uv run pytest -q`.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_household_credit.py
git commit -m "feat: household instalment credit, charge-off, credit ban and claims at death"
```

---

### Task 8: Bank month end

**Files:**
- Modify: `src/econostockes/economy.py`
- Test: additions to `tests/test_economy_money.py`

**Interfaces:**
- `_bank_month_end()` (step 15, bank on): profit = `bank.profit()`. If profit > 0: tax = `income_tax(profit, policy)` when `policy.income_tax_on`, else 0, to the treasury (`bank_tax`, and `taxes[PROFIT_TAX]` is **not** touched: the bank has no node); payout = floor(`bank_payout` × (profit − tax)), capped at the equity so it stays ≥ 0; to the treasury (`bank_owner="treasury"`) or to agents by money held, each `floor(payout × money_i / Σ money)` (the remainder stays in equity), recorded in `agent_bank_payout`. Then, if equity < 0: target = ceil(`capital_ratio_min` × loans); need = target − equity; from the treasury min(need, treasury), the rest created (`recap_created`, C += it); `bank_failures` += 1.
- `MonetaryRecord.money_change` must equal `new_loans − principal_repaid − interest_paid + bank_tax + bank_payout + legal_costs − recap_from_treasury + issued − withdrawn` every month (tested in Task 10).

- [ ] **Step 1: Write the failing tests**

```python
BK = MoneyConfig(bank_enabled=True, bank_equity_init=0.0)

def earn_100(e):
    """The bank lends 100 to head 5 and is paid 100 of interest: profit 100, equity 100."""
    e.bank.lend_firm(5, 100); e.bank.firm_payment(5, interest=100, principal=0)

def test_tax_and_payout_by_money_held():
    e = economy(BK, policy=PolicyConfig(income_tax_rate=0.3)); earn_100(e)
    e.money[:] = 0; e.money[0] = 100; e.money[1] = 300
    e._bank_month_end()                    # tax 30; payout floor(0.6 * 70) = 42, 10 + 31 paid
    assert e.treasury == 30 and e.money[0] == 110 and e.money[1] == 331
    assert e.bank.equity == 29 and e.bank.identity_gap() == 0

def test_state_bank_pays_the_treasury():
    e = economy(MoneyConfig(bank_enabled=True, bank_equity_init=0.0, bank_owner="treasury"))
    earn_100(e); e._bank_month_end()
    assert e.treasury == 60 and e.bank.equity == 40

def test_no_payout_without_profit():
    e = economy(BK); e.bank.lend_firm(5, 5); e.money[5] += 5; e.bank.firm_write_off(5)
    e._bank_month_end()
    assert e.bank.month.bank_payout == 0 and e.bank.month.bank_tax == 0

def test_recapitalisation_from_treasury_then_creation():
    e = economy(BK); e.bank.lend_firm(0, 1000); e.money[0] += 1000
    e.bank.lend_firm(1, 50); e.money[1] += 50; e.bank.firm_write_off(1)   # equity -50, loans 1000
    e.money[2] -= 100; e.treasury += 100
    e._bank_month_end()                    # target ceil(0.08 * 1000) = 80: 100 + 30 created
    assert e.bank.equity == 80 and e.treasury == 0 and e.bank.created == 30
    assert e.bank.month.recap_from_treasury == 100 and e.bank.month.bank_failures == 1
    assert e.money_identity_gap() == 0
```

- [ ] **Step 2: Run to verify they fail.** `uv run pytest tests/test_economy_money.py -v -k "payout or recap or state_bank"` — FAIL.

- [ ] **Step 3: Implement `_bank_month_end`.**

- [ ] **Step 4: Run to verify they pass**, then `uv run pytest -q`.

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/economy.py tests/test_economy_money.py
git commit -m "feat: bank profit tax, payout and treasury recapitalisation"
```

---

### Task 9: Measures of section 4

**Files:**
- Create: `src/econostockes/inflation.py`
- Test: `tests/test_inflation.py`

**Interfaces:**
- Consumes: `MonthRecord.monetary` (Task 3).
- `real_net_wealth(record) -> np.ndarray`: (money − welfare received − bank payout received − household debt − firm debt of a capitalist head) / price index, at the stage 2b fixed point (before the month-end payouts). Raises `ValueError` if the record has no monetary part.
- `net_gini(values) -> float`, `net_top_share(values, fraction=0.01) -> float`: negative values allowed; `ValueError` unless the total is positive.
- `net_mobility(records, lag_months) -> float`: mean of 1 − Spearman of real net wealth at t − lag and t.
- `inflation_series(records) -> dict[str, np.ndarray]`: `price_index`, `inflation_month`, `inflation_year`, `money_stock`, `loans`, `bank_equity`, `policy_rate`.
- `annual_growth(series, months_per_year=12) -> float`: least-squares slope of log(series) per month, × 12.
- `real_value_loss(extra_inflation, years) -> float`: 1 − (1 + π)⁻ʸ.
- `credit_summary(records) -> dict[str, float]`: `firms_with_loan_share` (Σ firms_with_loan / Σ firms), `households_with_debt_share`, `firm_default_rate` (Σ firm_defaults / Σ firms_with_loan, per month), `hh_chargeoff_rate` (Σ hh_chargeoffs / Σ households_with_debt), `write_offs_to_loans` (monthly), `median_dsr` and `share_dsr_above_40` (debtors with income > 0, pooled), `loans_to_money`, `capital_ratio` (mean E / L over months with L > 0), `bank_failures`; NaN where a denominator is 0.
- `capitalist_closure_rate(records) -> float`: capitalist heads present in a month and absent the next, over capitalist firm-months.
- `paired_gains(treated, control, start, end) -> dict`: gain of agent i = change in real net wealth from `start` to `end` in the treated run minus the same in the control run; `"decile"`: 10 means by decile of control real net wealth at `start`; `"class"`: means keyed `capitalists`, `workers`, `unemployed` by class at `start` in the control run.

- [ ] **Step 1: Write the failing tests**

```python
def test_real_value_loss_is_39_percent():
    assert real_value_loss(0.05, 10) == pytest.approx(0.3861, abs=1e-4)

def test_net_gini_allows_debt():
    assert net_gini(np.array([1.0, 1.0, 1.0])) == pytest.approx(0.0)
    assert net_gini(np.array([-1.0, 0.0, 4.0])) > net_gini(np.array([0.0, 0.0, 3.0]))
    with pytest.raises(ValueError):
        net_gini(np.array([-2.0, 1.0]))
    assert net_top_share(np.array([-1.0] * 99 + [199.0]), 0.01) == pytest.approx(199 / 100)

def test_annual_growth():
    assert annual_growth(1.01 ** np.arange(36)) == pytest.approx(12 * np.log(1.01))

def test_measures_on_a_credit_run():
    recs = run(economy(MoneyConfig(bank_enabled=True, price_response_enabled=True,
                                   bank_equity_init=0.1), n=300, k=3), 24)
    s = credit_summary(recs)
    assert {"firms_with_loan_share", "firm_default_rate", "median_dsr", "capital_ratio"} <= set(s)
    w = real_net_wealth(recs[-1]); assert w.shape == (300,) and np.isfinite(w).all()
    assert 0 <= net_mobility(recs, 3) <= 2

def test_paired_gains_of_identical_runs_are_zero():
    a = run(economy(MoneyConfig(price_response_enabled=True), n=200), 6)
    b = run(economy(MoneyConfig(price_response_enabled=True), n=200), 6)
    g = paired_gains(a, b, 1, 5)
    assert len(g["decile"]) == 10 and all(x == 0 for x in g["decile"] if not np.isnan(x))
    assert set(g["class"]) == {"capitalists", "workers", "unemployed"}
```

- [ ] **Step 2: Run to verify they fail.** `uv run pytest tests/test_inflation.py -v` — FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `inflation.py`.**

- [ ] **Step 4: Run to verify they pass.**

- [ ] **Step 5: Commit**

```bash
git add src/econostockes/inflation.py tests/test_inflation.py
git commit -m "feat: inflation, credit and real net wealth measures"
```

---

### Task 10: The code checks of section 5

**Files:**
- Test: `tests/test_money_checks.py`
- Modify: only to fix bugs these checks find (say which).

**Interfaces:**
- Consumes everything above. The fingerprint constants are imported with `from test_snapshots import FINGERPRINT_SEED7, FINGERPRINT_POLICY_SEED7` (the tests directory is on `sys.path` under pytest's default import mode).

- [ ] **Step 1: Write the tests**

- `test_everything_off_is_bit_identical`: repeat both fingerprint computations of `tests/test_snapshots.py` (same seeds, graphs, policy, hashed arrays) once with `money_config=MoneyConfig()` and once with `MoneyConfig(firm_credit_cap=4.0, issuance_target="treasury", policy_rate_rule="fixed", wage_reset_months=3)`; each digest equals its constant.
- `test_identity_every_month_with_everything_on` (slow): 500 agents, 6 markets, seed 3, 60 months; `MoneyConfig(bank_enabled=True, price_response_enabled=True, bank_equity_init=0.02, issuance_path=tuple([300, -300] * 30))`; system `(0.8, 0.15, 0.05)`; policy two-band income tax (0.1/0.4 at 80), wealth tax 0.02 over 100, welfare to the unemployed, deaths 0.01, estate tax 0.3. Every month: `identity_gap == 0`; `money_change` equals the component sum of Task 8; `agent_money`, `firm_cash`, `treasury` ≥ 0; at least one new loan, one instalment and one bank payout in the run.
- A module-scoped fixture runs two economies, 500 agents, 6 markets, seed 1, 132 months, `price_response_enabled=True, wage_indexation=1.0, wage_catchup=0.0, wage_slack_beta=0.0`: control with no issuance, treated with `issuance_rate = 1.05 ** (1 / 12) - 1` to everyone.
- `test_issuance_price_growth_matches_money_growth` (slow): over months 25–132, `annual_growth(price_index treated / price_index control)` is within 0.01 of `annual_growth(money_stock treated)`; mean output per head over the same months, treated ÷ control, in [0.95, 1.05] (steady output).
- `test_full_surprise_inflation_cuts_nominal_value_by_39_percent` (slow): loss = 1 − (P_c(132)/P_c(12)) / (P_t(132)/P_t(12)) using 12-month means of the price index around those months; 0.34 ≤ loss ≤ 0.44, against `real_value_loss(0.05, 10)` ≈ 0.386.

- [ ] **Step 2: Run them.** `uv run pytest tests/test_money_checks.py -v` — Expected: PASS. A failure is a bug in Tasks 3–8 (or, for the two economic checks, a reason to report), not a reason to loosen a tolerance; fix the cause and say what it was.

- [ ] **Step 3: Run the whole suite.** `uv run pytest -q` — all PASS, `tests/test_snapshots.py` unmodified (`git diff --stat tests/test_snapshots.py` empty).

- [ ] **Step 4: Commit**

```bash
git add tests/test_money_checks.py
git commit -m "test: accounting identity, bit-identity and inflation code checks"
```

---

### Task 11: Smoke run of every arm

**Files:**
- Create: `experiments/money_smoke.py`
- Test: `tests/test_money_smoke.py`

**Interfaces:**
- `ARMS: tuple[str, ...] = ("off", "no_bank", "firm_credit", "household_credit", "both", "fixed_rate", "state_bank", "issuance_rate", "path_everyone", "path_treasury", "path_employers", "pulse")`.
- `arm_config(arm: str, *, both_path: tuple[int, ...] = (), pulse_month: int = 24, m0: int = 0) -> MoneyConfig`: `off` = `MoneyConfig()`; `no_bank` = price response only; `firm_credit` / `household_credit` / `both` = bank and price response with the other channel off / neither off; `fixed_rate` = both with `policy_rate_rule="fixed"`; `state_bank` = both with `bank_owner="treasury"`; `issuance_rate` = price response with `issuance_rate=0.004` to everyone; `path_*` = price response with `issuance_path=both_path` to that group; `pulse` = price response with a path of zeros and `round(0.1 × m0)` at `pulse_month`. Unknown arm → `ValueError` naming `arm`.
- `run_smoke(out_dir: pathlib.Path, *, seed: int = 0, quick: bool = False) -> dict`: capitalism, `MIXED_ECONOMY_POLICY`, random graph; full 1,000 agents, 10 markets, 120 months; quick 300 agents, 4 markets, 36 months, pulse at month 12. Arms run in `ARMS` order in one process (the path arms replay `both`'s `money_change` series). Per arm: `config` (`dataclasses.asdict`), and window means over the second half of the run of: unemployment, output per head, annual inflation, `annual_growth` of money, loans ÷ money, capital ratio, `credit_summary`, capitalist closure rate, `net_gini` and `net_top_share` of real net wealth, `net_mobility` at 1, 3, 6 months, mean policy rate; `max_abs_identity_gap`. Top level: `"checks"` with `identity_exact` (all gaps 0), `off_matches_no_money` (the `off` arm's final money, homes and employers equal a run with `money_config=None`), `replay_money_close` (each path arm's final money stock within 1% of `both`'s); `"targets"`: section 5 calibration targets copied verbatim with their source (`docs/reports/Bank credit and inflation in ABM.md`). NaN stored as `null`. Writes `out_dir / "money_smoke.json"`.
- Command line: `uv run python experiments/money_smoke.py [--quick] [--seed 0] [--out results]`.

- [ ] **Step 1: Write the failing test**

```python
import json
import pytest
from experiments.money_smoke import run_smoke, arm_config, ARMS

def test_arm_configs():
    assert arm_config("off").is_default
    assert arm_config("no_bank").price_response_enabled and not arm_config("no_bank").bank_enabled
    assert arm_config("path_treasury", both_path=(5, -5)).issuance_path == (5, -5)
    with pytest.raises(ValueError, match="arm"):
        arm_config("helicopter")

@pytest.mark.slow
def test_quick_smoke_writes_every_arm(tmp_path):
    result = run_smoke(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "money_smoke.json").read_text()) == result
    assert set(result["arms"]) == set(ARMS)
    assert result["checks"]["identity_exact"] and result["checks"]["off_matches_no_money"]
    for row in result["arms"].values():
        assert {"unemployment", "annual_inflation", "credit", "max_abs_identity_gap"} <= set(row)
```

- [ ] **Step 2: Run to verify it fails.** `uv run pytest tests/test_money_smoke.py -v` — FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement**, then run the full smoke (`uv run python experiments/money_smoke.py`) and report its wall time and, per arm, inflation, share of firms with a loan, households with debt, firm default and household charge-off rates, closure rate and capital ratio against the section 5 targets. These are one seed and uncalibrated: report them, do not tune anything.

- [ ] **Step 4: Run the whole suite.** `uv run pytest -q` — all PASS.

- [ ] **Step 5: Commit**

```bash
git add experiments/money_smoke.py tests/test_money_smoke.py results/money_smoke.json
git commit -m "feat: money and inflation smoke run of every arm"
```

---

## Done when

- `uv run pytest -q` passes, slow tests included; `tests/test_snapshots.py` unmodified and passing.
- The identity holds to zero every month in every arm of `results/money_smoke.json`.
- The smoke numbers are reported to the owner as one-seed, uncalibrated values; calibration and experiments A–F are plan 3b.
