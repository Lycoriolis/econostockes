"""The agent-model (M4) prior-predictive bank of Stage 4 (design §6 Stage 4, §9, §11; ruling R44).

M4 is the Python agent model (`econostockes.economy`) run on an 8-node graph of places (owner
decision 2026-12-15, "8 spatial nodes": nodes are markets, not Z.1 sectors; the summaries are
label free, ruling R31). Nothing is fitted to Z.1: every row is a draw from the declared prior
below, and no Z.1 series is read anywhere in this module (spec §6: zero fitted micro-parameters).

Everything a bank row depends on is declared here, in code, before the pilot: the dials and
their ranges (`DIALS`, each with its source), the fixed settings, the seed streams, the burn-in
and its settling check, the failure rules and the size rule. Changing any of them after a bank
result has been seen would be post hoc.

Mapping to J (ruling R44). Per node k and month, the net money node k receives from the rest of
the economy is the per-node identity of `MonthRecord`:
    sum_j flows[:, j, k] - sum_j flows[:, k, j] - taxes[:, k] + welfare[k]
(public wages and purchases are 0: public finance is off). With co-ops and state firms that
identity no longer explains node k's money, because firm cash is not in `node_money` (state
payouts, bailouts, an ended firm's cash and an ended firm's revenue move between firm cash and
the treasury, and none is booked per node). The ruling's remedy is applied: firm cash is booked
at the firm's node, the home of its head. Node k's holdings are then
    H_k = node_money[k] + sum of firm_cash[i] over heads i living at k,
and J_k,month = H_k(month end) - H_k(previous month end). This equals the flow formula above,
exactly and month by month, whenever no firm holds cash (tested), and adds the firm-cash
movements at the head's node otherwise (a head's migration moves its firm's cash with it, like
`flows[MIGRATION]` moves a migrant's money). Months are summed into quarters (3 months each) and
divided by the run's GDP analogue Y_q, the total spending that cleared at all nodes
(`MonthRecord.spent`) over the 12 months ending with the quarter's last month. Sign: positive =
money flows in, as for Z.1 J. The treasury is the 9th (slack) node: J_slack,q = (T at the
quarter's end - T at the previous quarter's end) / Y_q, and sum_k J_k + J_slack = 0 to rounding,
because total money (agents, firm cash and treasury; no bank, no pool in output mode) is
conserved.

Length: `BURN_IN_MONTHS` discarded, then `N_QUARTERS` = 246 quarters (738 months), indexed to the
fit window 1953Q3-2014Q4 by position only.
"""

import math
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import PolicyConfig
from econostockes.record import UNEMPLOYED
from econostockes.search import latin_hypercube
from econostockes.system import SystemConfig

# --- the prior: dials and their documented ranges ---------------------------------------------
# name -> (low, high, source). Order is fixed: it is the column order of the parameter arrays
# and the order in which `latin_hypercube` draws from its generator.
DIALS: dict[str, tuple[float, float, str]] = {
    "income_tax_rate": (0.0, 0.5, "policy-search design (2026-11-19) §4; experiments/economy/"
                                  "policy_search.py DIALS_WITHOUT_COOPS"),
    "progressivity": (0.0, 0.4, "policy-search design §4 (top rate minus flat rate, above 500 "
                                "coins a month); policy_search.py DIALS_WITHOUT_COOPS"),
    "wealth_tax_rate": (0.0, 0.02, "policy-search design §4 (a month, no exemption); "
                                   "policy_search.py DIALS_WITHOUT_COOPS"),
    "estate_tax_rate": (0.0, 1.0, "policy-search design §4 (deaths on at 1/480 a month); "
                                  "policy_search.py DIALS_WITHOUT_COOPS"),
    "state_share": (0.0, 0.2, "policy-search design §4 (state share of new firms); "
                              "policy_search.py DIALS_WITHOUT_COOPS"),
    "bailout_prob": (0.0, 1.0, "policy-search design §4 (bailout chance); policy_search.py "
                               "DIALS_WITHOUT_COOPS"),
    "coop_share": (0.0, 1.0, "policy-search design §4 (co-op share of new firms); "
                             "policy_search.py DIALS_WITH_COOPS"),
    "reach": (0.0, 1.0, "closed-economy design (2026-11-14) rule H1: reach in [0, 1]; "
                        "experiments/economy/regimes.py CAPACITY reach (0, 0.5, 1)"),
    "mobility": (0.0, 0.5, "flow-regimes design (2026-11-17) §6E; experiments/economy/regimes.py "
                           "CAPACITY mobility (0, 0.05, 0.5)"),
    "price_sensitivity": (0.0, 2.0, "experiments/economy/closed_economy.py "
                                    "SWEEP_SENSITIVITIES (0, 0.5, 1, 2), the widest documented "
                                    "sweep (regimes.py STRUCTURE uses 0.25-1.5)"),
}
DIAL_NAMES = tuple(DIALS)
# The categorical dial of the policy search, alternated by row index as policy_search.py
# `_sample_settings` does (index % 2).
WELFARE_TARGETS = ("all", "unemployed")

# --- fixed settings (everything not a dial stays at the model default) --------------------------
N_NODES = 8                    # owner decision 2026-12-15, "8 spatial nodes"
N_AGENTS = 2000                # EconomyConfig default (closed_economy graph_default, regimes)
GRAPH_KIND = "random"          # policy_search.py / regimes.py
GRAPH_DENSITY = 0.3            # policy_search.py GRAPH_DENSITY, regimes.py DEFAULT_DENSITY
DEATH_RATE = 1 / 480           # policy_search.py DEATH_RATE (the estate tax needs deaths)
TOP_BAND_THRESHOLD = 500       # policy_search.py TOP_BAND_THRESHOLD (progressivity's band)

# --- length ---------------------------------------------------------------------------------------
MONTHS_PER_QUARTER = 3
# Thirty years (ruling R45, owner decision 2026-12-15 "30-year burn-in"; POST HOC, see
# POST_HOC_CHANGES). The first declaration was 120 months (twice the project's standard five-year
# burn-in); its pilot (commit 96fd511) failed the settling check below on 2 of 8 rows. The pilot
# checks this burn-in with the same, unchanged rule; if it fails again the bank is not built.
BURN_IN_MONTHS = 360
BURN_IN_MONTHS_V1 = 120        # the first declaration, kept for the record
N_QUARTERS = 246               # 1953Q3-2014Q4, by position only
FIRST_QUARTER, LAST_QUARTER = "1953Q3", "2014Q4"

# --- seeds ------------------------------------------------------------------------------------------
# Every generator key is [ROOT_SEED, stream, index, part] with part in {1, 2} (never a trailing
# zero: numpy's SeedSequence ignores trailing zeros, which could make two keys equal).
ROOT_SEED = 20261215
STREAM_BANK = 1                # bank row i: graph [ROOT, 1, i, 1], economy [ROOT, 1, i, 2]
STREAM_HELDOUT = 2             # held-out run j: graph [ROOT, 2, j, 1], economy [ROOT, 2, j, 2]
STREAM_LHS = 3                 # LHS block b: [ROOT, 3, b, 1]
STREAM_HELDOUT_PARAMS = 4      # held-out run j's dials: [ROOT, 4, j, 1]
PART_GRAPH, PART_ECONOMY = 1, 2

# --- size ---------------------------------------------------------------------------------------
# The bank's rows are consecutive Latin-hypercube blocks, so a bank of 200, 300 or 500 rows is a
# union of whole blocks and enlarging it leaves rows 0..n-1 unchanged (rows are seeded by index).
LHS_BLOCKS = (200, 100, 200)
BANK_SIZES = tuple(int(s) for s in np.cumsum(LHS_BLOCKS))   # (200, 300, 500)
N_BANK = 300                   # ruling R10
N_BANK_FALLBACK = 200          # the spec's lower bound, if the pilot extrapolates beyond the limit
RUNTIME_LIMIT_HOURS = 3.0      # on PILOT_WORKERS cores
N_HELDOUT = 8                  # stage0_design.STAGE0B_SEEDS_PER_TRUTH bank-truth worlds
HELDOUT_MAX_ATTEMPTS = 16      # held-out indices are used in order; a failed one is recorded
MAX_FAILURE_SHARE = 0.10       # more than this share of bank rows failing stops the bank

# --- pilot ----------------------------------------------------------------------------------------
PILOT_ROWS = 8                 # bank rows 0..7, run in full with the settling aggregates
PILOT_WORKERS = 4
# Settling check (declared before the pilot): for every pilot row and aggregate, with m and s the
# mean and sd (ddof 1) of the aggregate's annual means over the kept years, the mean over the last
# two burn-in years must lie within m +- SETTLE_SDS * s (+ SETTLE_ABS_TOL, for an aggregate that is
# constant, e.g. no firm cash). The annual means over the whole run are reported beside it.
SETTLE_SDS = 3.0
SETTLE_LAST_YEARS = 2
SETTLE_ABS_TOL = 1e-9
AGGREGATES = ("spending_over_money", "unemployed_share", "treasury_share", "firm_cash_share",
              "node_holdings_sd")

# --- changes made after a result was seen ------------------------------------------------------
POST_HOC_CHANGES = (
    "R45 (owner decision 2026-12-15, '30-year burn-in'): BURN_IN_MONTHS 120 -> 360, decided "
    "after the 120-month pilot (results/discovery/abm_bank_pilot.json at commit 96fd511) failed "
    "the declared settling check on 2 of 8 rows (row 1 spending/money 3.26 kept sd, row 6 "
    "firm-cash share 3.11 kept sd). The value was not blind: the 120-month pilot's own annual "
    "means, re-cut in round 1 with later cuts, showed that a 30-year burn-in would pass the "
    "failing rows (row 1 1.16, row 6 1.37 kept sd), and the owner chose 360 months with that "
    "table in view. The settling check (rule, SETTLE_SDS 3, aggregates) is unchanged and was then "
    "run on a fresh 360-month pilot (commit ee2606a), which passed. ERRATUM: the bank meta and "
    "pilot json committed at 6854ebe / ee2606a carry an earlier wording of this entry saying the "
    "burn-in 'was not seen to pass before it was set'; that wording is wrong (ledger erratum).",
)

# --- quick (tests): tiny and short ------------------------------------------------------------
QUICK = dict(n_rows=2, n_heldout=2, n_agents=400, burn_in_months=12, n_quarters=24)


# =================================================================================================
# parameters and seeds

def bank_params(n: int) -> np.ndarray:
    """(n, len(DIALS)) dial values of bank rows 0..n-1: the LHS blocks in order, truncated."""
    if not 1 <= n <= BANK_SIZES[-1]:
        raise ValueError(f"n must be in [1, {BANK_SIZES[-1]}], got {n}")
    bounds = {name: (lo, hi) for name, (lo, hi, _) in DIALS.items()}
    blocks, total = [], 0
    for b, size in enumerate(LHS_BLOCKS):
        if total >= n:
            break
        x = latin_hypercube(size, bounds, np.random.default_rng([ROOT_SEED, STREAM_LHS, b, 1]))
        blocks.append(np.column_stack([x[name] for name in DIAL_NAMES]))
        total += size
    return np.vstack(blocks)[:n]


def heldout_params(j: int) -> np.ndarray:
    """Dial values of held-out run j: an independent uniform draw from the prior box."""
    u = np.random.default_rng([ROOT_SEED, STREAM_HELDOUT_PARAMS, j, 1]).uniform(size=len(DIALS))
    lo = np.array([DIALS[n][0] for n in DIAL_NAMES])
    hi = np.array([DIALS[n][1] for n in DIAL_NAMES])
    return lo + (hi - lo) * u


def row_keys(stream: int, index: int) -> tuple[list[int], list[int]]:
    """(graph key, economy key) of run `index` in `stream` (STREAM_BANK or STREAM_HELDOUT)."""
    if stream not in (STREAM_BANK, STREAM_HELDOUT):
        raise ValueError(f"stream must be STREAM_BANK or STREAM_HELDOUT, got {stream}")
    return ([ROOT_SEED, stream, index, PART_GRAPH], [ROOT_SEED, stream, index, PART_ECONOMY])


def welfare_index(index: int) -> int:
    return index % len(WELFARE_TARGETS)


def configs(params, welfare: int, n_agents: int = N_AGENTS
            ) -> tuple[EconomyConfig, PolicyConfig, SystemConfig]:
    """The model configs of one dial setting (as policy_search.py `setting_to_configs`: co-op +
    state shares above 1 are scaled to sum to 1; progressivity 0 means a flat tax)."""
    p = dict(zip(DIAL_NAMES, (float(v) for v in params)))
    coop, state = p["coop_share"], p["state_share"]
    if coop + state > 1.0:
        weights = (0.0, coop / (coop + state), state / (coop + state))
    else:
        weights = (max(0.0, 1.0 - coop - state), coop, state)
    system = SystemConfig(firm_type_weights=weights, bailout_prob=p["bailout_prob"])
    top = {}
    if p["progressivity"] > 0:
        top = dict(income_tax_high_rate=p["income_tax_rate"] + p["progressivity"],
                   income_tax_threshold=TOP_BAND_THRESHOLD)
    policy = PolicyConfig(income_tax_rate=p["income_tax_rate"], **top,
                          wealth_tax_rate=p["wealth_tax_rate"],
                          welfare_target=WELFARE_TARGETS[welfare], death_rate=DEATH_RATE,
                          estate_tax_rate=p["estate_tax_rate"])
    economy = EconomyConfig(n_agents=n_agents, reach=p["reach"], mobility=p["mobility"],
                            price_sensitivity=p["price_sensitivity"], record_spenders=True)
    return economy, policy, system


# =================================================================================================
# the mapping

def node_holdings(node_money: np.ndarray, firm_cash: np.ndarray, home: np.ndarray) -> np.ndarray:
    """H_k: the money of node k's residents plus the cash of the firms whose head lives at k."""
    k = len(node_money)
    booked = np.bincount(home, weights=firm_cash, minlength=k)
    return np.asarray(node_money, dtype=np.int64) + np.rint(booked).astype(np.int64)


def flow_inflows(record) -> np.ndarray:
    """The MonthRecord per-node identity (int64 (K,)): inflows - outflows over every flow type,
    - taxes leaving the node + welfare received (+ public wages and purchases when present)."""
    flows = record.flows.sum(axis=0)
    out = flows.sum(axis=0) - flows.sum(axis=1) - record.taxes.sum(axis=0) + record.welfare
    if record.public is not None:
        out = out + record.public.public_wages_by_node + record.public.purchases_by_node
    return out.astype(np.int64)


def quarterly(holdings: np.ndarray, treasury: np.ndarray, spending: np.ndarray,
              burn_in: int, n_quarters: int) -> dict:
    """Map month-end series to quarters (module docstring).

    `holdings` (M + 1, K) and `treasury` (M + 1,) are integer stocks, row 0 the state before
    month 1 and row m the state at the end of month m; `spending` (M,) is each month's cleared
    spending (row m - 1 is month m). Quarter q covers months burn_in + 3q + 1 .. burn_in + 3q + 3.
    Returns integer `receipts` (Q, K) and `slack_receipts` (Q,) (sums of the three monthly
    changes), `Y` (Q,) the 12-month spending ending with the quarter, `J` = receipts / Y and
    `J_slack` = slack_receipts / Y, and `quarter_spending` (Q,).
    """
    if burn_in < 12 - MONTHS_PER_QUARTER:
        raise ValueError("burn_in must leave 12 months of spending before the first quarter")
    months = burn_in + MONTHS_PER_QUARTER * n_quarters
    if holdings.shape[0] != months + 1 or treasury.shape[0] != months + 1:
        raise ValueError("holdings and treasury need one row per month plus the initial state")
    if spending.shape[0] != months:
        raise ValueError("spending needs one entry per month")
    monthly = np.diff(holdings, axis=0)[burn_in:]                       # (3Q, K)
    receipts = monthly.reshape(n_quarters, MONTHS_PER_QUARTER, -1).sum(axis=1)
    slack = np.diff(treasury)[burn_in:].reshape(n_quarters, MONTHS_PER_QUARTER).sum(axis=1)
    ends = burn_in + MONTHS_PER_QUARTER * (np.arange(n_quarters) + 1)  # months completed
    cum = np.concatenate([[0], np.cumsum(spending)])
    Y = cum[ends] - cum[ends - 12]
    quarter_spending = cum[ends] - cum[ends - MONTHS_PER_QUARTER]
    with np.errstate(divide="ignore", invalid="ignore"):
        J = receipts / Y[:, None]
        J_slack = slack / Y
    return dict(receipts=receipts, slack_receipts=slack, Y=Y, J=J, J_slack=J_slack,
                quarter_spending=quarter_spending)


def quarter_labels(n_quarters: int, last: str = LAST_QUARTER) -> list[str]:
    """Positional labels: the last `n_quarters` quarters ending with `last`."""
    year, q = int(last[:4]), int(last[-1])
    idx = year * 4 + q - 1
    return [f"{(i // 4)}Q{i % 4 + 1}" for i in range(idx - n_quarters + 1, idx + 1)]


# =================================================================================================
# one run

def _aggregates(record, holdings: np.ndarray, n_agents: int) -> np.ndarray:
    total = float(record.total_money)
    return np.array([
        float(record.spent.sum()) / total,
        float(record.class_counts[:, UNEMPLOYED].sum()) / n_agents,
        float(record.treasury) / total,
        float(record.firm_cash.sum()) / total,
        float(np.std(holdings / holdings.sum())),
    ])


def simulate(params, welfare: int, keys: tuple, *, n_agents: int = N_AGENTS,
             burn_in: int = BURN_IN_MONTHS, n_quarters: int = N_QUARTERS,
             aggregates: bool = False) -> dict:
    """One run of the agent model, mapped to quarters (`quarterly`), plus diagnostics.

    Raises AssertionError if total money is not conserved or the treasury identity fails (a
    mapping bug, never a run failure). `flow_gap` is sum |H change - flow identity| over the kept
    months over sum |H change| (0 when no firm holds cash): the share of the firm-cash booking.
    """
    economy_cfg, policy, system = configs(params, welfare, n_agents)
    graph = build_graph(N_NODES, GRAPH_KIND, np.random.default_rng(keys[0]), density=GRAPH_DENSITY)
    economy = Economy(economy_cfg, graph, np.random.default_rng(keys[1]), policy, system=system)
    months = burn_in + MONTHS_PER_QUARTER * n_quarters
    K = N_NODES
    holdings = np.zeros((months + 1, K), dtype=np.int64)
    treasury = np.zeros(months + 1, dtype=np.int64)
    spending = np.zeros(months, dtype=np.int64)
    holdings[0] = node_holdings(np.bincount(economy.home, weights=economy.money, minlength=K)
                                .astype(np.int64), economy.firm_cash, economy.home)
    treasury[0] = economy.treasury
    money0 = economy.total_money()
    gap = np.zeros(months, dtype=np.int64)
    agg = np.zeros((months, len(AGGREGATES))) if aggregates else None
    for m in range(months):
        r = economy.step_month()
        holdings[m + 1] = node_holdings(r.node_money, r.firm_cash, r.agent_home)
        treasury[m + 1] = r.treasury
        spending[m] = int(r.spent.sum())
        assert int(holdings[m + 1].sum()) + int(r.treasury) == money0 == r.total_money, \
            "total money (node holdings + treasury) not conserved"
        gap[m] = int(np.abs(holdings[m + 1] - holdings[m] - flow_inflows(r)).sum())
        if aggregates:
            agg[m] = _aggregates(r, holdings[m + 1], n_agents)
    out = quarterly(holdings, treasury, spending, burn_in, n_quarters)
    assert np.array_equal(out["receipts"].sum(axis=1), -out["slack_receipts"]), \
        "9-node identity: sum_k receipts + treasury change != 0"
    moved = np.abs(np.diff(holdings, axis=0)[burn_in:]).sum()
    out["flow_gap"] = float(gap[burn_in:].sum() / moved) if moved else 0.0
    if aggregates:
        out["aggregates"] = agg
    return out


def failure_reason(out: dict) -> str | None:
    """The declared failure rules, checked in this order (None: the run is kept)."""
    if (out["Y"] <= 0).any():
        return "collapse: no spending over a 12-month window"
    if (out["quarter_spending"] <= 0).any():
        return "collapse: no spending in a kept quarter"
    if not (np.isfinite(out["J"]).all() and np.isfinite(out["J_slack"]).all()):
        return "non-finite J"
    return None


def run_task(task: tuple) -> dict:
    """Pool worker: task = (label, index, stream, params, welfare, n_agents, burn_in,
    n_quarters, aggregates). Never raises for a run failure: an exception is a recorded
    failure (an AssertionError, a mapping bug, is recorded as such and stops the bank)."""
    label, index, stream, params, welfare, n_agents, burn_in, n_quarters, aggregates = task
    t0 = time.perf_counter()
    keys = row_keys(stream, index)
    base = dict(label=label, index=index, stream=stream, params=np.asarray(params, float),
                welfare=welfare, keys=keys)
    try:
        out = simulate(params, welfare, keys, n_agents=n_agents, burn_in=burn_in,
                       n_quarters=n_quarters, aggregates=aggregates)
    except AssertionError as err:
        return {**base, "failure": f"identity: {err}", "bug": True,
                "seconds": time.perf_counter() - t0}
    except Exception as err:  # noqa: BLE001 - a model failure is recorded, not raised
        return {**base, "failure": f"exception: {type(err).__name__}: {err}",
                "seconds": time.perf_counter() - t0}
    return {**base, **out, "failure": failure_reason(out), "seconds": time.perf_counter() - t0}


# =================================================================================================
# pilot and the size rule

def settled(aggregates: np.ndarray, burn_in: int = BURN_IN_MONTHS) -> dict:
    """The declared settling check on one run's monthly aggregates (months, len(AGGREGATES))."""
    years = aggregates.shape[0] // 12
    annual = aggregates[:years * 12].reshape(years, 12, -1).mean(axis=1)
    b = burn_in // 12
    kept = annual[b:]
    m, s = kept.mean(axis=0), kept.std(axis=0, ddof=1)
    last = annual[b - SETTLE_LAST_YEARS:b].mean(axis=0)
    ok = np.abs(last - m) <= SETTLE_SDS * s + SETTLE_ABS_TOL
    return {"passed": bool(ok.all()),
            "by_aggregate": {name: {"passed": bool(ok[i]), "last_burn_in_years_mean": last[i],
                                    "kept_mean": m[i], "kept_sd": s[i],
                                    "gap_in_kept_sd": (abs(last[i] - m[i]) / s[i]
                                                       if s[i] > 0 else 0.0),
                                    "annual_means": annual[:, i]}
                             for i, name in enumerate(AGGREGATES)}}


def bank_size_rule(seconds_per_run_wall: float) -> dict:
    """R10: N_BANK rows unless N_BANK + N_HELDOUT runs extrapolate beyond the limit, then the
    fallback. `seconds_per_run_wall` is the pilot's wall time per run on PILOT_WORKERS cores."""
    hours = seconds_per_run_wall * (N_BANK + N_HELDOUT) / 3600
    n = N_BANK if hours <= RUNTIME_LIMIT_HOURS else N_BANK_FALLBACK
    return {"extrapolated_hours_for_n_bank": hours, "limit_hours": RUNTIME_LIMIT_HOURS,
            "n_bank": n}


def _tasks(label: str, stream: int, indices, params_of, n_agents, burn_in, n_quarters,
           aggregates=False) -> list[tuple]:
    return [(label, int(i), stream, params_of(i), welfare_index(i), n_agents, burn_in,
             n_quarters, aggregates) for i in indices]


def _map(fn, tasks: list, workers: int, started: float) -> list[dict]:
    """Default pool: `fn` over `tasks` in order (same signature as experiments.common.run_pool,
    which the CLI passes in to log each run)."""
    if workers <= 1:
        return [fn(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, tasks))


def _pool(tasks: list, workers: int, pool: Callable | None) -> list[dict]:
    if not tasks:
        return []
    return (pool or _map)(run_task, tasks, workers, time.perf_counter())


def run_pilot(*, workers: int = PILOT_WORKERS, pool: Callable | None = None) -> dict:
    """Time PILOT_ROWS full bank rows on `workers` processes; settling check on each."""
    from econostockes.discovery.stage0_config import git_state
    sha, dirty = git_state()
    params = bank_params(PILOT_ROWS)
    tasks = _tasks("pilot row", STREAM_BANK, range(PILOT_ROWS), lambda i: params[i], N_AGENTS,
                   BURN_IN_MONTHS, N_QUARTERS, aggregates=True)
    t0 = time.perf_counter()
    runs = _pool(tasks, workers, pool)
    wall = time.perf_counter() - t0
    per_run = wall / PILOT_ROWS
    rows = []
    for r in runs:
        row = {"index": r["index"], "params": dict(zip(DIAL_NAMES, r["params"])),
               "welfare_target": WELFARE_TARGETS[r["welfare"]], "seconds": r["seconds"],
               "failure": r["failure"]}
        if "aggregates" in r:
            row["settling"] = settled(r["aggregates"])
        rows.append(row)
    kept = [row for row in rows if row["failure"] is None]
    passed = bool(kept) and all(row.get("settling", {}).get("passed", False) for row in kept)
    return {"git_sha": sha, "git_dirty": dirty, "workers": workers, "pilot_rows": PILOT_ROWS,
            "wall_seconds": wall, "wall_seconds_per_run": per_run,
            "mean_run_seconds": float(np.mean([r["seconds"] for r in runs])),
            "size_rule": bank_size_rule(per_run),
            "burn_in_months": BURN_IN_MONTHS, "post_hoc_changes": list(POST_HOC_CHANGES),
            "settling_rule": {"sds": SETTLE_SDS, "last_burn_in_years": SETTLE_LAST_YEARS,
                              "abs_tol": SETTLE_ABS_TOL, "aggregates": list(AGGREGATES)},
            "burn_in_settled": passed, "rows": rows}


# =================================================================================================
# the bank

def declarations() -> dict:
    """Every declared setting, for the meta file."""
    return {
        "dials": {n: {"low": lo, "high": hi, "source": src} for n, (lo, hi, src) in DIALS.items()},
        "welfare_target": {"values": list(WELFARE_TARGETS), "rule": "row index % 2 "
                           "(policy_search.py _sample_settings)"},
        "fixed": {"n_nodes": N_NODES, "n_agents": N_AGENTS, "graph_kind": GRAPH_KIND,
                  "graph_density": GRAPH_DENSITY, "death_rate": DEATH_RATE,
                  "top_band_threshold": TOP_BAND_THRESHOLD,
                  "other": "every other setting at the model default (no bank, no capital, no "
                           "survival, no public finance); record_spenders on"},
        "seeds": {"root": ROOT_SEED, "bank_graph": "[root, 1, row, 1]",
                  "bank_economy": "[root, 1, row, 2]", "heldout_graph": "[root, 2, j, 1]",
                  "heldout_economy": "[root, 2, j, 2]", "lhs_block": "[root, 3, block, 1]",
                  "heldout_params": "[root, 4, j, 1] (uniform on the dial box)"},
        "lhs_blocks": list(LHS_BLOCKS), "bank_sizes": list(BANK_SIZES),
        "n_heldout": N_HELDOUT, "heldout_max_attempts": HELDOUT_MAX_ATTEMPTS,
        "max_failure_share": MAX_FAILURE_SHARE,
        "failure_rules": ["exception in the model", "collapse: no spending over a 12-month "
                          "window", "collapse: no spending in a kept quarter", "non-finite J",
                          "non-finite summaries"],
        "mapping": "J_k,q = change over quarter q of H_k = node_money_k + firm cash of heads "
                   "living at k, over Y_q = cleared spending at all nodes over the 12 months "
                   "ending with the quarter; J_slack,q = treasury change / Y_q; sum_k J_k + "
                   "J_slack = 0 (ruling R44; firm cash booked at the head's node)",
        "months_per_quarter": MONTHS_PER_QUARTER,
        "burn_in_months_v1": BURN_IN_MONTHS_V1,
        "post_hoc_changes": list(POST_HOC_CHANGES),
    }


def build_bank(n_rows: int, *, workers: int = 1, quick: bool = False,
               pool: Callable | None = None) -> tuple[dict, dict]:
    """Run bank rows 0..n_rows-1 and the held-out runs; returns (arrays for the npz, meta)."""
    from econostockes.discovery.stage0_config import git_state
    from econostockes.discovery.summaries import flow_summaries, summary_names
    sha, dirty = git_state()
    if quick:
        n_agents, burn_in, n_q = QUICK["n_agents"], QUICK["burn_in_months"], QUICK["n_quarters"]
        n_heldout = QUICK["n_heldout"]
    else:
        if n_rows not in BANK_SIZES:
            raise ValueError(f"n_rows must be one of {BANK_SIZES} (whole LHS blocks)")
        n_agents, burn_in, n_q, n_heldout = N_AGENTS, BURN_IN_MONTHS, N_QUARTERS, N_HELDOUT
    params = bank_params(n_rows)
    t0 = time.perf_counter()
    tasks = _tasks("bank row", STREAM_BANK, range(n_rows), lambda i: params[i], n_agents,
                   burn_in, n_q)
    tasks += _tasks("heldout", STREAM_HELDOUT, range(n_heldout), heldout_params, n_agents,
                    burn_in, n_q)
    runs = _pool(tasks, workers, pool)
    bank_runs, held = runs[:n_rows], runs[n_rows:]
    attempt = n_heldout
    while sum(r["failure"] is None for r in held) < n_heldout and attempt < HELDOUT_MAX_ATTEMPTS:
        need = n_heldout - sum(r["failure"] is None for r in held)
        more = range(attempt, min(attempt + need, HELDOUT_MAX_ATTEMPTS))
        held += _pool(_tasks("heldout", STREAM_HELDOUT, more, heldout_params, n_agents, burn_in,
                             n_q), workers, pool)
        attempt = more.stop
    wall = time.perf_counter() - t0

    def summarise(rs: list[dict]) -> np.ndarray:
        ok = [r for r in rs if r["failure"] is None]
        if not ok:
            return np.zeros((0, len(summary_names())))
        S = flow_summaries(np.stack([r["J"] for r in ok]))
        for r, s in zip(ok, S):
            if not np.isfinite(s).all():
                r["failure"] = "non-finite summaries"
        return S[np.isfinite(S).all(axis=1)]

    S_bank = summarise(bank_runs)
    S_held = summarise(held)
    ok_bank = [r for r in bank_runs if r["failure"] is None]
    ok_held = [r for r in held if r["failure"] is None][:n_heldout]
    S_held = S_held[:n_heldout]

    def failures(rs):
        return [{"index": r["index"], "stream": r["stream"], "reason": r["failure"],
                 "params": dict(zip(DIAL_NAMES, r["params"])),
                 "welfare_target": WELFARE_TARGETS[r["welfare"]], "keys": list(r["keys"])}
                for r in rs if r["failure"] is not None]

    bank_failures, held_failures = failures(bank_runs), failures(held)
    share = len(bank_failures) / n_rows
    bugs = [r for r in runs if r.get("bug")]
    status = "ok"
    if bugs:
        status = "stopped: identity violated (mapping bug)"
    elif share > MAX_FAILURE_SHARE:
        status = f"stopped: failure share {share:.3f} > {MAX_FAILURE_SHARE}"
    elif len(ok_held) < n_heldout:
        status = "stopped: fewer held-out runs than needed"

    def keys_of(rs):
        return np.array([r["keys"] for r in rs], dtype=np.int64).reshape(len(rs), 2, 4)

    arrays = {
        "J": np.stack([r["J"] for r in ok_bank]) if ok_bank else np.zeros((0, n_q, N_NODES)),
        "J_slack": (np.stack([r["J_slack"] for r in ok_bank]) if ok_bank
                    else np.zeros((0, n_q))),
        "Y": np.stack([r["Y"] for r in ok_bank]).astype(float) if ok_bank else np.zeros((0, n_q)),
        "params": np.array([r["params"] for r in ok_bank]).reshape(len(ok_bank), len(DIALS)),
        "welfare_target": np.array([r["welfare"] for r in ok_bank], dtype=np.int64),
        "row_index": np.array([r["index"] for r in ok_bank], dtype=np.int64),
        "keys": keys_of(ok_bank),
        "summaries": S_bank,
        "flow_gap": np.array([r["flow_gap"] for r in ok_bank], dtype=float),
        "J_heldout": (np.stack([r["J"] for r in ok_held]) if ok_held
                      else np.zeros((0, n_q, N_NODES))),
        "J_slack_heldout": (np.stack([r["J_slack"] for r in ok_held]) if ok_held
                            else np.zeros((0, n_q))),
        "params_heldout": np.array([r["params"] for r in ok_held]).reshape(len(ok_held),
                                                                           len(DIALS)),
        "welfare_target_heldout": np.array([r["welfare"] for r in ok_held], dtype=np.int64),
        "heldout_index": np.array([r["index"] for r in ok_held], dtype=np.int64),
        "keys_heldout": keys_of(ok_held),
        "summaries_heldout": S_held,
        "params_attempted": params,
        "ok_attempted": np.array([r["failure"] is None for r in bank_runs], dtype=bool),
        "param_names": np.array(DIAL_NAMES),
        "summary_names": np.array(summary_names()),
        "quarters": np.array(quarter_labels(n_q)),
    }
    for name, a in arrays.items():
        if a.dtype.kind == "f" and not np.isfinite(a).all():
            raise AssertionError(f"non-finite values in {name}")
    if ok_bank:
        resid = np.abs(arrays["J"].sum(axis=2) + arrays["J_slack"]).max()
        assert resid < 1e-9, f"9-node identity residual {resid}"
    meta = {
        "status": status, "mode": "quick" if quick else "full",
        "git_sha": sha, "git_dirty": dirty,
        "n_rows_attempted": n_rows, "n_rows": len(ok_bank),
        "n_failed": len(bank_failures), "failure_share": share, "failures": bank_failures,
        "n_heldout": len(ok_held), "heldout_failures": held_failures,
        "heldout_attempts": attempt,
        "burn_in_months": burn_in, "n_quarters": n_q, "n_agents": n_agents,
        "first_quarter": quarter_labels(n_q)[0], "last_quarter": LAST_QUARTER,
        "quarters_indexing": "positional only; no Z.1 data enters the bank",
        "runtime_seconds": wall, "workers": workers,
        "mean_run_seconds": float(np.mean([r["seconds"] for r in runs])),
        "firm_cash_booking": {
            "flow_gap_mean": float(arrays["flow_gap"].mean()) if ok_bank else 0.0,
            "flow_gap_max": float(arrays["flow_gap"].max()) if ok_bank else 0.0,
            "rows_with_firm_cash_booking": int((arrays["flow_gap"] > 0).sum()),
            "note": "flow_gap = sum |H change - MonthRecord flow identity| / sum |H change| "
                    "over kept months; 0 when no firm holds cash"},
        "identity_max_residual": (float(np.abs(arrays["J"].sum(axis=2)
                                               + arrays["J_slack"]).max()) if ok_bank else 0.0),
        "declarations": declarations(),
        "npz_keys": sorted(arrays),
    }
    if not math.isfinite(meta["mean_run_seconds"]):
        meta["mean_run_seconds"] = None
    return arrays, meta


# =================================================================================================
# writing the bank (never overwrite a good bank with a stopped or partial one)

BANK_FILES = ("abm_bank.npz", "abm_bank_meta.json")
STOPPED_FILES = ("abm_bank_stopped.npz", "abm_bank_stopped_meta.json")


def write_bank(out, arrays: dict, meta: dict) -> tuple:
    """Write the npz and meta to temporary files in `out`, then rename them into place: to
    BANK_FILES when meta["status"] is "ok", otherwise to STOPPED_FILES (the committed bank is
    left untouched). A crash before the rename leaves only the temporary files. Returns the two
    paths written."""
    import json
    import os
    import pathlib

    from econostockes.discovery.stage0_config import jsonable
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bad: list = []
    text = json.dumps(jsonable(meta, bad), indent=1, allow_nan=False) + "\n"
    if bad:
        raise ValueError(f"non-finite values in the meta: {bad}")
    names = BANK_FILES if meta.get("status") == "ok" else STOPPED_FILES
    tmp_npz, tmp_meta = out / f".{names[0]}.tmp", out / f".{names[1]}.tmp"
    with open(tmp_npz, "wb") as f:
        np.savez_compressed(f, **arrays)
    tmp_meta.write_text(text)
    final = (out / names[0], out / names[1])
    os.replace(tmp_npz, final[0])
    os.replace(tmp_meta, final[1])
    return final


# =================================================================================================
# drift inside the kept window (fix round 1, review M-3), from the stored bank only

DRIFT_THRESHOLD_SD = 1.5
DRIFT_NULL_SEED = 20261216
DRIFT_NULL_DRAWS = 20000


def _trend_in_sd(v: np.ndarray) -> np.ndarray:
    """Per row of v (rows, years): the fitted linear change over the window, slope * (years - 1),
    in units of the sd (ddof 1) of the annual values."""
    n = v.shape[1]
    t = np.arange(n) - (n - 1) / 2
    slope = ((v - v.mean(axis=1, keepdims=True)) * t).sum(axis=1) / (t**2).sum()
    sd = v.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, slope * (n - 1) / sd, 0.0)


def drift_statistics(J: np.ndarray, Y: np.ndarray, params: np.ndarray, *,
                     quarters=None, total_money: int | None = None, row_index=None) -> dict:
    """Within-window drift of a stored bank (review M-3), computed from J (n, Q, 8), Y (n, Q) and
    params (n, len(DIALS)) only.

    Annual spending/money is Y at each Q4 quarter whose 12 months lie inside the kept window
    (Y is the trailing 12-month spending) over total money (constant: no creation in this model
    scope; N_AGENTS * money_per_agent unless given). Per row, `spending_trend_sd` is the fitted
    linear change over those years in sd of the annual values (`_trend_in_sd`), beside a
    white-noise null of the same length (DRIFT_NULL_SEED). `j_sd_ratio` is the sd of J over
    the second half of the quarters over the first half (all nodes pooled). `corr_with_dials`
    is the correlation of the signed trend with each dial. Rows are named by `row_index` (the
    npz's, bank row numbers) when given, else by position.
    """
    J, Y, params = np.asarray(J, float), np.asarray(Y, float), np.asarray(params, float)
    n_rows, n_q = Y.shape
    rows = np.arange(n_rows) if row_index is None else np.asarray(row_index, dtype=int)
    labels = quarter_labels(n_q) if quarters is None else [str(q) for q in quarters]
    q4 = np.array([q for q in range(MONTHS_PER_QUARTER, n_q) if labels[q].endswith("Q4")])
    if total_money is None:
        total_money = N_AGENTS * EconomyConfig().money_per_agent
    v = Y[:, q4] / (12 * total_money)
    trend = _trend_in_sd(v)
    null = np.abs(_trend_in_sd(np.random.default_rng(DRIFT_NULL_SEED).standard_normal(
        (DRIFT_NULL_DRAWS, v.shape[1]))))
    a = np.abs(trend)
    worst = int(np.argmax(a))
    k = min(10, v.shape[1] // 2)
    first, last = float(v[worst, :k].mean()), float(v[worst, -k:].mean())
    h = n_q // 2
    ratio = J[:, h:].std(axis=(1, 2)) / J[:, :h].std(axis=(1, 2))
    lag1 = [np.corrcoef(r[:-1], r[1:])[0, 1] for r in v if r.std() > 0]
    corr = {}
    for c, name in enumerate(DIAL_NAMES):
        x = params[:, c]
        corr[name] = (float(np.corrcoef(trend, x)[0, 1])
                      if x.std() > 0 and trend.std() > 0 else 0.0)
    return {
        "n_rows": n_rows, "n_years": int(v.shape[1]),
        "definition": "fitted linear change of annual spending/money over the kept years, in sd "
                      "of the annual values",
        "spending_trend_sd": trend,
        "abs_trend_quantiles": {"50": float(np.quantile(a, 0.5)), "90": float(np.quantile(a, 0.9)),
                                "99": float(np.quantile(a, 0.99)), "max": float(a.max())},
        "white_noise_null_quantiles": {"50": float(np.quantile(null, 0.5)),
                                       "90": float(np.quantile(null, 0.9)),
                                       "99": float(np.quantile(null, 0.99))},
        "threshold_sd": DRIFT_THRESHOLD_SD,
        "n_above_threshold": int((a > DRIFT_THRESHOLD_SD).sum()),
        "rows_above_threshold": [int(rows[i]) for i in np.flatnonzero(a > DRIFT_THRESHOLD_SD)],
        "expected_above_under_null": float((null > DRIFT_THRESHOLD_SD).mean() * n_rows),
        "median_lag1_autocorr": float(np.median(lag1)) if lag1 else math.nan,
        "worst_row": {"row": int(rows[worst]), "trend_sd": float(trend[worst]),
                      "first_years_mean": first, "last_years_mean": last,
                      "relative_change": last / first - 1 if first else math.nan,
                      "params": dict(zip(DIAL_NAMES, params[worst].tolist()))},
        "corr_with_dials": corr,
        "j_sd_ratio_quantiles": {"5": float(np.quantile(ratio, 0.05)),
                                 "50": float(np.quantile(ratio, 0.5)),
                                 "95": float(np.quantile(ratio, 0.95))},
    }
