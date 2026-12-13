# The Ten Findings of the Outside Review Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the ten findings as the approved design says: two accounting defects of the
model (3.1, 3.3), three recorded choices kept or enforced (3.2, 3.5, 3.8), one rule (3.4), three
measures (3.6, 3.7, 3.9) and one check (3.10). Then re-run documents 10 to 14.

**Architecture:** Each fix sits where its defect is:
- the model: `_economy_capital.py`, `_economy_banking.py`, `economy.py`;
- the rules: `survival.py`, `search.py`;
- the measures: `firms.py`, `banking_measures.py`, `inflation.py`, `survival_measures.py`,
  `money.py`;
- the record: `_economy_record.py`, `record.py`.

The reproductions in `tests/test_logic_review.py` lose their marks as their fixes land, and gain
the cases this plan adds.

**Tech Stack:** Python 3.14, uv, numpy, pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-logic-review-fixes-design.md`, approved as written
on 2026-12-09: decisions 1(a), 2(a), 3(a), 4(a), 5(a) and 6. The reproductions:
`tests/test_logic_review.py` (commit 3cc895d).

## Global Constraints

- **Bit-identical where the design says so.** With `capital_enabled` and `firm_books` off,
  every run is bit-identical: `tests/test_snapshots.py` is not touched, and no fingerprint of a
  run without capital changes. Tasks 3 to 10 change no stored result: every pinned fingerprint
  stays as it is.
- **Whole coins, exact identities.** Money, bank, capital, firm-cash and pool identities stay
  exact every month.
- **Nothing new is drawn.** No fix draws a random number.
- `ruff check` passes; lines at most 100 characters.
- **Commits.** Plain messages with the repository's prefixes (`fix:`, `test:`, `docs:`), no
  attribution line, on `alpha/serene-visvesvaraya-6cf3dc`. Push nothing, merge nothing.
- **The laptop.** The whole suite and every experiment run alone: check
  `pgrep -af "[p]ytest|[e]xperiments/"` in a command of its own first. Stage 4b
  (`elated-herschel-097695`) runs its suite and a 1.5-hour experiment; focused test files are
  fine beside them.
- **Hands off.** `src/econostockes/graph.py`, `src/econostockes/shocks.py`,
  `src/econostockes/transport.py` and `experiments/transport.py` are stage 4b's.

## Review Focus

1. A head whose firm ends and who founds again in the same month: no wear carry, and no coins
   of the old firm's lost order, reach the new firm (Task 1).
2. A bail-in cut of a books firm whose undrawn profit is already negative: it goes further
   below 0, and the owner draws nothing until it is made good (Task 2).
3. `wanted_staff` with rho > 1 at the edges: `price` None, `n_cash` 0, a node that sold
   nothing. The answers stay as today's (Task 3).
4. `frontier` with every row NaN stays empty, and a ring below a point that nothing dominates
   stays off the frontier (Task 5).
5. Measures on records without the new parts: a base-model record in `firm_sizes`, a record
   without a capital part in `_net_nominal`, several-banks records without firm books in
   `switching_rate`. Each gives today's value (Tasks 6 to 8).

---

### Task 1: Wear carries its milli-coins, and an order that buys no unit is a cost (3.1)

**Files:**
- Modify: `src/econostockes/economy.py` (the `_wear_month` allocation near line 1105, the step
  1c paragraph of the module docstring near line 470, `_end_firm` near line 1290)
- Modify: `src/econostockes/_economy_capital.py` (`_wear_step` near line 104, `_buy_capital`
  near line 414)
- Test: `tests/test_logic_review.py`

**Interfaces:**
- Produces: `Economy._wear_milli: np.ndarray`, int64 `(N,)`: the milli-coins of wear each head
  has not yet booked. 0 for every head with no firm.

- [ ] **Step 1: Unmark the two 3.1 reproductions and add three cases**

```python
def test_wear_carry_is_booked_by_a_head_without_vintages():
    e = base_economy(1, capital_enabled=True, depreciation=0.0)
    e.firm_type[HEAD] = CAPITALIST
    e._wear_milli[HEAD] = 2_500
    e._wear_month[:] = 0
    e._wear_step()
    assert (e._wear_month[HEAD], e._wear_milli[HEAD]) == (2, 500)

def test_wear_carry_is_cleared_when_the_firm_ends():
    # a firm with a carry of 700 milli-coins ends (`_end_firm`): the carry is 0
    assert e._wear_milli[HEAD] == 0

def test_lost_order_of_an_ended_firm_is_not_carried():
    # as test_order_that_buys_no_unit_is_a_cost_in_the_firm_books, but the firm ends between
    # 7b and 9 (`_end_firm(HEAD, "bankrupt")`): after `_clear_markets` the carry is 0
    assert e._wear_milli[HEAD] == 0
```

- [ ] **Step 2: Run them: the five fail**

Run: `uv run pytest tests/test_logic_review.py -k "wear or lost_order or buys_no_unit" -q`
Expected: 5 failed (the new attribute does not exist; the two reproductions as today).

- [ ] **Step 3: Implement**

- `_wear_step`: visit every head with vintages or a carry. For each,
  `self._wear_month[head], self._wear_milli[head] = divmod(carry + before - after, 1000)`.
- `_buy_capital`: an order that buys no unit adds `1000 * orders[head]` to
  `self._wear_milli[head]`. Skip a head in `self._orphaned` or no longer `CAPITALIST`.
- `_end_firm`: `self._wear_milli[head] = 0`.
- The docstrings of `_wear_step` and of step 1c say the carry.

- [ ] **Step 4: Run the file and the capital tests**

Run: `uv run pytest tests/test_logic_review.py tests/test_capital_stock.py tests/test_capital_investment.py -q`
Expected: all pass. The 3.1 tests pass. 13 expected failures remain.

- [ ] **Step 5: Find the pins this moves**

Run: `uv run pytest tests/test_snapshots.py tests/test_capital_checks.py tests/test_causal_checks.py tests/test_money_checks.py tests/test_banking_checks.py tests/test_bank_pricing.py tests/test_survival_checks.py tests/test_survival_b_pins.py tests/test_survival_*.py tests/test_public_finance_*.py -q`
Expected: only fingerprints of runs with `capital_enabled` fail. For each failure, read the
run it pins and confirm it has capital on. Refresh those pins with the new digests, and name
each one in the commit message. A pin of a run without capital that fails is a bug: stop.

- [ ] **Step 6: Commit**

```bash
git add src/econostockes/economy.py src/econostockes/_economy_capital.py tests/
git commit -m "fix: wear carries its milli-coins, and the coins of an order that buys no unit are the next month's wear"
```

### Task 2: A bail-in cut of firm cash is a loss in the firm's books (3.3)

**Files:**
- Modify: `src/econostockes/_economy_banking.py` (`_book_firm_cuts` near line 592)
- Test: `tests/test_logic_review.py`

**Interfaces:**
- Consumes: `firms` in `_book_firm_cuts(firms)`, the per-agent cuts of firm cash.

- [ ] **Step 1: Unmark the 3.3 reproduction and add the negative case**

```python
def test_bail_in_cut_of_a_firm_already_in_loss_deepens_it():
    # as the reproduction, with `_undrawn[HEAD] = -50` and `_equity[HEAD] = 1_050`
    assert e._undrawn[HEAD] == -150
    assert owner_draw(int(e.firm_cash[HEAD]), 0, 0, int(e._undrawn[HEAD])) == 0
```

`owner_draw` is `survival.owner_draw(cash, buffer, retention, undrawn)`, the draw step's rule.

- [ ] **Step 2: Run them: both fail.**

- [ ] **Step 3: Implement.** Under `firm_books`, `_book_firm_cuts` subtracts each capitalist
  firm's cut from its `_undrawn`. Founding equity is not touched. The docstring says so.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_survival_books.py tests/test_survival_draws.py -q`.
  Expected: pass. Then the pin command of Task 1, Step 5: only pins of firm-books runs may
  move. Refresh them as in Task 1.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: a bail-in cut of a books firm's cash comes out of its undrawn profit"
```

### Task 3: `wanted_staff` scans every size when rho > 1 (3.4)

**Files:**
- Modify: `src/econostockes/survival.py` (`wanted_staff` near line 200)
- Test: `tests/test_logic_review.py`

- [ ] **Step 1: Unmark the 3.4 reproduction and add**

```python
def test_wanted_staff_for_rho_above_one_keeps_today_at_the_edges():
    assert wanted_staff(None, 100, 0, 55, 5, 0, 25, 0.5, 1.3) == 5
    assert wanted_staff(50.0, 100, 0, 55, 0, 0, 25, 0.5, 1.3) == 0
    assert wanted_staff(50.0, 0, 0, 55, 5, 0, 25, 0.5, 1.3) == 5  # unit earns the price

def test_wanted_staff_ties_go_to_the_larger_size():
    # a case where two sizes give the same profit: the larger is returned
```

For the tie, pick `wage` so that profit(m) equals profit(m') for two m; compute it in the test
with the module's own `firm_units`, and assert the larger.

- [ ] **Step 2: Run them: the reproduction fails.**

- [ ] **Step 3: Implement.** For `rho > 1`: return the m in 0..n_cash with the largest
  `revenue(firm_units(m + owner, ...)) - m * wage`, ties to the larger m. For `rho <= 1` keep
  the present loop unchanged. The docstring says why: marginal revenue can rise with size, so
  the first m that does not pay is not the last. It mirrors `affordable_staff`.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_survival_*.py -q`.
  Expected: pass, every pin unchanged.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: wanted_staff scans every size the cash allows when rho > 1"
```

### Task 4: `occupational_founding` needs an all-capitalist system (3.5, ruling N17)

**Files:**
- Modify: `src/econostockes/economy.py` (`Economy.__init__`, where the system is known)
- Test: `tests/test_logic_review.py`

- [ ] **Step 1: Make the 3.5 reproduction pin the refusal**

```python
@pytest.mark.parametrize("system", ["cooperative", "state", "mixed"])
def test_occupational_founding_needs_an_all_capitalist_system(system):
    with pytest.raises(ValueError, match="occupational_founding"):
        _system_economy(system, **PLAN_B_ON)
```

Keep the reproduction's run under capitalism as a positive case: it builds, and steps a month.

- [ ] **Step 2: Run: it fails.**

- [ ] **Step 3: Implement.** In `Economy.__init__`, after the system is set:
  `if survival.occupational_founding and not system.all_capitalist: raise
  ValueError("occupational_founding in the survival config needs an all-capitalist system
  (ruling N17)")`.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_survival_founding.py tests/test_system.py -q`.
  Expected: pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: occupational_founding refuses a system that is not all-capitalist (ruling N17)"
```

### Task 5: The frontier is never empty (3.8)

**Files:**
- Modify: `src/econostockes/search.py` (`frontier` near line 38)
- Modify: `docs/results/07-policy-search.md` (one sentence where the dominance rule is stated,
  near lines 81 to 90)
- Test: `tests/test_logic_review.py`

- [ ] **Step 1: Unmark the 3.8 reproduction, tighten it to `== [0, 1, 2]`, and add**

```python
def test_frontier_keeps_only_the_top_ring():
    # two rings of three, every member of the first dominating every member of the second
    assert frontier(means, sds).tolist() == [0, 1, 2]

def test_frontier_leaves_a_ring_below_an_undominated_point_off():
    # the review's ring plus a fourth row that dominates all three: frontier == [3]

def test_frontier_of_nan_rows_is_empty():
    assert frontier(np.full((2, 3), np.nan), np.ones((2, 3))).size == 0
```

- [ ] **Step 2: Run: the ring cases fail.**

- [ ] **Step 3: Implement.** When the present loop keeps no row and some row is valid: find the
  strongly connected parts of the dominance graph among the valid rows. Return, sorted, the
  rows of the parts that no row outside them dominates. Otherwise return the present result.
  The docstring says this is a guard: a non-empty frontier is the rule's.

- [ ] **Step 4: Document 07.** One sentence after the non-transitivity sentence: dominance
  within noise can close into rings (3 to 8 groups in each frontier's candidates of the stored
  search); a point that only its ring dominates stays off the frontier, and if the rule leaves
  no point the top rings are the frontier. No number changes.

- [ ] **Step 5: Run** `uv run pytest tests/test_logic_review.py tests/test_search.py tests/test_policy_search*.py -q`.
  Expected: pass.

- [ ] **Step 6: Commit**

```bash
git commit -am "fix: the frontier returns the top rings of dominance when the rule leaves no point"
```

### Task 6: Firm sizes are the model's producers, and a public employer is not a firm (3.6)

**Files:**
- Modify: `src/econostockes/firms.py` (module docstring, `_heads`, `_working_people`,
  `firm_sizes`, `firm_exit_hazard`, `type_shares` docstring)
- Modify: `experiments/systems.py` (its copy of the size count near line 330)
- Test: `tests/test_logic_review.py`, `tests/test_firms.py`

**Interfaces:**
- Produces: `firms.FIRM_TYPES = (CAPITALIST, COOPERATIVE, STATE)`.

- [ ] **Step 1: Unmark the two 3.6 reproductions and add**

```python
def test_firm_sizes_of_a_base_model_record_are_today():
    # a base-model run (`Economy(EconomyConfig(n_agents=300), ...)`, capitalism, 24 months):
    # firm_sizes equals the present count, staff plus the head unless capitalist
def test_a_firm_with_no_producer_has_no_size():
    # the public-finance run of the reproduction: no size is below 1
def test_firm_exit_hazard_leaves_public_employers_out():
    # two hand-made records where only a public employer disappears: hazard 0
```

- [ ] **Step 2: Run: the 3.6 cases fail.**

- [ ] **Step 3: Implement.**
  - `_heads` keeps the heads typed one of `FIRM_TYPES`.
  - `_working_people` reads `record.survival.producers[heads]` when the record has a survival
    part, else the present count.
  - `firm_sizes` returns the sizes above 0.
  - `firm_exit_hazard` counts presence by `FIRM_TYPES`.
  - `type_shares` keeps its three keys. Its docstring says a public employer is not a firm
    here, and that public employment is `survival_measures.public_shares`'s
    `public_employment_share`.
  - `experiments/systems.py` calls the module's count instead of its own copy.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_firms.py tests/test_systems*.py -q`.
  Expected: pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: firm sizes count the model's producers, and a public employer or a firm with no producer has no size"
```

### Task 7: The switching rate follows the account that is the firm's (3.7)

**Files:**
- Modify: `src/econostockes/record.py` (`BanksRecord`: new field and its docstring line)
- Modify: `src/econostockes/_economy_record.py` (the banks record near line 122)
- Modify: `src/econostockes/banking_measures.py` (`_firm_accounts`, `switching_rate` docstring)
- Test: `tests/test_logic_review.py`

**Interfaces:**
- Produces: `BanksRecord.cash_accounts: np.ndarray | None = None`, bool `(N,)`. It is
  `Economy._cash_accounts()` at month end: the heads whose firm's main bank is its cash account
  (co-ops; capitalist firms under `firm_books`).

- [ ] **Step 1: Unmark the 3.7 reproduction and add**

```python
def test_switching_rate_without_firm_books_is_today():
    # a several-banks run without firm books (the `layer2_banks5` arm at 300 agents, 36
    # months): both kinds equal the values computed with `cash_accounts` set to None
```

- [ ] **Step 2: Run: the reproduction fails.**

- [ ] **Step 3: Implement.** `_firm_accounts` takes the cash accounts from `banks.cash_accounts`
  (or `firm_type == COOPERATIVE` when None). A capitalist head with staff counts on its deposit
  account only if its firm is not on a cash account. Each firm on a cash account is labelled
  by `cash_bank`.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_banking_measures.py tests/test_several_banks*.py -q`.
  Expected: pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: the switching rate reads a books firm's bank from its cash account"
```

### Task 8: Net worth stops at the company and keeps a former owner's debt (3.9, decision 6)

**Files:**
- Modify: `src/econostockes/_economy_record.py` (`_capital_record` near line 269)
- Modify: `src/econostockes/record.py` (`CapitalRecord.net_worth` docstring)
- Modify: `src/econostockes/inflation.py` (`_net_nominal`, `real_net_wealth` docstrings)
- Modify: `tests/test_capital_checks.py::test_exits_and_births_recorded`,
  `tests/test_capital_stock.py::test_capital_month_keeps_identities` (their net-worth
  expectations)
- Test: `tests/test_logic_review.py`

- [ ] **Step 1: Unmark the three 3.9 reproductions and add**

```python
def test_net_worth_under_a_guarantee_keeps_the_company_loss():
    # as the limited-liability case with `guarantee=True`: 350
def test_net_nominal_without_a_capital_part_is_today():
    # a money run without capital records: _net_nominal equals today's formula
```

- [ ] **Step 2: Run: the 3.9 cases fail.**

- [ ] **Step 3: Implement.**
  - `_capital_record`: for a capitalist head the company is `book - owed + firm_cash`, floored
    at 0 when the owner is not liable (`firm_books` without `guarantee`). Every other agent
    has `money - household debt - owed`, with `owed` 0 for a co-op head (co-op debt is the
    firm's).
  - `_net_nominal`: when `record.capital` is present it is `capital.net_worth - welfare
    received - bank payout received`; otherwise today's formula.

- [ ] **Step 4: Update the two existing tests.** Their expected net worth for agents heading
  no firm subtracts the firm debt still owed. Run
  `uv run pytest tests/test_logic_review.py tests/test_capital_checks.py tests/test_capital_stock.py tests/test_inflation*.py -q`.
  Expected: pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: net worth stops at a company its owner is not liable for, and keeps the debt of a closed firm"
```

### Task 9: `narrative_gap` is no longer reported as a check (3.10)

**Files:**
- Modify: `src/econostockes/survival_measures.py` (`public_shares`: drop `narrative_gap`, and
  the docstring)
- Modify: `experiments/public_finance.py` (the check entry near line 138, the module docstring
  near line 30)
- Modify: `experiments/trace_public_finance.py` (line 137), `experiments/trace_owner_credit.py`
  (line 68)
- Modify: `tests/test_public_finance_experiment.py::test_narrative_pool_lines`,
  `tests/test_survival_checks.py::test_identities_everything_on_pf` (drop the gap assertions)
- Modify: `docs/results/13-public-finance.md` (lines 159, 524 to 525, 542),
  `docs/results/14-owner-credit.md` (lines 685, 745)
- Test: `tests/test_logic_review.py`

- [ ] **Step 1: Unmark the 3.10 reproduction, tighten it to**
  `assert "narrative_gap" not in public_shares([rec], 0)`, **and run it: it fails.**

- [ ] **Step 2: Implement.** Remove the key and its computation, and keep `narrative_saving` and
  `narrative_public_net`. Then the check entry, the two trace lines and the two test
  assertions.

- [ ] **Step 3: The documents.** Each sentence that cites `narrative_gap` says instead that the
  narrative form follows from the pool identity, exact every month, and that
  `tests/test_public_purchases.py` checks its public terms against independent record totals.
  No number changes.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_public_finance_*.py tests/test_survival_checks.py tests/test_public_purchases.py -q`.
  Expected: pass.

- [ ] **Step 5: Commit**

```bash
git commit -am "fix: the pool's narrative form is no longer reported as a check, since it cannot fail"
```

### Task 10: The price level says what it does with spread, and coins per unit sits beside it (3.2, decision 2a)

**Files:**
- Modify: `src/econostockes/money.py` (`price_level` docstring; new `coins_per_unit`)
- Modify: `docs/superpowers/specs/2026-11-20-money-and-inflation-design.md` (one sentence at
  the price level, near line 138)
- Modify: `experiments/capital_a.py` (`_row` near line 312), `experiments/survival_a.py`
  (`_row` near line 399): `mean_unit_price` beside `mean_price`
- Test: `tests/test_logic_review.py`, and the experiments' tests where they list row keys

**Interfaces:**
- Produces: `money.coins_per_unit(price: np.ndarray, goods_sold: np.ndarray) -> float`: sum
  p g / sum g over priced nodes; NaN with no priced node or no unit sold.

- [ ] **Step 1: Rewrite the 3.2 reproduction to pin the ruling, and add the measure's test**

```python
def test_price_level_is_the_spending_weighted_mean():
    assert price_level(np.array([50.0, 5_000.0]), np.array([100, 1])) == 2_525.0
def test_coins_per_unit_sold():
    assert coins_per_unit(np.array([50.0, 5_000.0]), np.array([100, 1])) == pytest.approx(10_000 / 101)
    assert math.isnan(coins_per_unit(np.array([np.nan]), np.array([0])))
```

- [ ] **Step 2: Run: `coins_per_unit` does not exist.**

- [ ] **Step 3: Implement.** Write `coins_per_unit`. The `price_level` docstring says it
  equals coins per unit times (1 + the squared relative spread of node prices weighted by
  units), so it rises when prices spread; it is the model's index by ruling (money plan;
  ruling T4). The spec gains the same sentence. The two rows gain
  `"mean_unit_price": _nanmean(coins_per_unit(r.price, r.goods_sold) for r in window)`.

- [ ] **Step 4: Run** `uv run pytest tests/test_logic_review.py tests/test_money*.py tests/test_capital_a*.py tests/test_survival_a*.py tests/test_survival_b_experiment.py tests/test_public_finance_experiment.py tests/test_owner_credit_experiment.py -q`.
  Expected: pass. A test that lists the row keys gains `mean_unit_price`.

- [ ] **Step 5: Commit**

```bash
git commit -am "feat: coins per unit sold beside the price level, whose docstring says what it does with price spread"
```

### Task 11: Check the branch

- [ ] **Step 1: Quick runs, before and after.** Export the old tree (`git archive 3cc895d`)
  into the scratchpad. When the laptop is free, run there and on the branch, with `--quick
  --out <dir>` each: `calibrate_mixed`, `systems`, `policy_search`, `several_banks`,
  `money_smoke`, `public_finance`, `capital_a`, `survival_a`, `survival_b`, `owner_credit`.
  Compare the JSON leaf by leaf, timing fields left out.
  Expected:
  - the first five are equal;
  - `public_finance` differs only by `narrative_gap` gone and `mean_unit_price` added, plus
    what Tasks 1 and 2 move;
  - the last four differ in their capital and books arms only.
- [ ] **Step 2: The whole suite, alone.** `uv run pytest -q`. Expected: all pass, no expected
  failure left.
- [ ] **Step 3:** `ruff check`. Expected: All checks passed.
- [ ] **Step 4:** The hand-over note in the shared notes folder: commits, refreshed pins, the
  quick-run comparison.

### Task 12: Re-run documents 10 to 14 (decision 1a), when stage 4b's experiment has finished

The runs below take about 4 hours in all on 8 workers, alone. Each experiment reads the
JSON written before it, so they run in this order in the branch's `results/`:

1. `uv run python -m experiments.capital_a --workers 8 --out results`, then
   `experiments.capital_a_diagnostics`.
2. `uv run python -m experiments.survival_a --workers 8 --out results`, then
   `experiments.survival_a_diagnostics`.
3. `uv run python -m experiments.survival_b --workers 8 --out results`.
4. `uv run python -m experiments.public_finance --workers 8 --out results`.
5. `uv run python -m experiments.owner_credit --workers 8 --out results`.

- [ ] **Step 1:** Run the five in order, each with its exit code and wall time kept.
- [ ] **Step 2:** For each document, compare the new JSON with the stored one leaf by leaf.
  Rewrite every number that moved, and each statement about the seed spread whose side
  changed. Add a re-run note naming 3.1 and 3.3.
- [ ] **Step 3:** Documents 12 to 14: their trace scripts pass on the edited text.
- [ ] **Step 4:** A result that moved outside its old seed spread is reported as a finding in
  its document. One commit per document.
