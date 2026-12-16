"""Task 8: the agent-model (M4) bank: the mapping to J, determinism of rows and seeds, the
declared checks, and a --quick end-to-end run. Tiny runs only (a few hundred agents, a few
years)."""

import json
import pathlib
import subprocess
import sys

import numpy as np
import pytest
from econostockes.discovery import abm_bank as ab
from econostockes.discovery.summaries import flow_summaries
from econostockes.economy import Economy
from econostockes.graph import build_graph

TINY = dict(n_agents=240, burn_in=12, n_quarters=20)


def dials(**over) -> np.ndarray:
    base = dict(income_tax_rate=0.3, progressivity=0.2, wealth_tax_rate=0.01,
                estate_tax_rate=0.5, state_share=0.0, bailout_prob=0.5, coop_share=0.0,
                reach=0.6, mobility=0.3, price_sensitivity=0.8)
    base.update(over)
    return np.array([base[n] for n in ab.DIAL_NAMES])


NO_FIRM_CASH = dials()
FIRM_CASH = dials(coop_share=0.5, state_share=0.2)


@pytest.fixture(scope="module")
def firm_run():
    return ab.simulate(FIRM_CASH, 1, ab.row_keys(ab.STREAM_BANK, 3), **TINY)


@pytest.fixture(scope="module")
def plain_run():
    return ab.simulate(NO_FIRM_CASH, 0, ab.row_keys(ab.STREAM_BANK, 4), **TINY)


# --- the mapping ----------------------------------------------------------------------------------

def test_mapped_J_has_one_row_per_quarter_and_eight_nodes(firm_run):
    assert firm_run["J"].shape == (TINY["n_quarters"], ab.N_NODES)
    assert firm_run["J_slack"].shape == (TINY["n_quarters"],)
    assert np.isfinite(firm_run["J"]).all() and ab.failure_reason(firm_run) is None


def test_quarters_sum_three_months_and_Y_is_the_trailing_twelve_months():
    rng = np.random.default_rng(0)
    burn, nq, k = 12, 5, 8
    months = burn + 3 * nq
    monthly = rng.integers(-50, 50, size=(months, k))
    holdings = np.vstack([np.full(k, 1000), 1000 + np.cumsum(monthly, axis=0)])
    tmonthly = -monthly.sum(axis=1)
    treasury = np.concatenate([[0], np.cumsum(tmonthly)])
    spending = rng.integers(1, 100, size=months)
    out = ab.quarterly(holdings, treasury, spending, burn, nq)
    for q in range(nq):
        a = burn + 3 * q
        np.testing.assert_array_equal(out["receipts"][q], monthly[a:a + 3].sum(axis=0))
        assert out["Y"][q] == spending[a + 3 - 12:a + 3].sum()
        assert out["quarter_spending"][q] == spending[a:a + 3].sum()
        np.testing.assert_allclose(out["J"][q], monthly[a:a + 3].sum(axis=0) / out["Y"][q])
    np.testing.assert_allclose(out["J"].sum(axis=1) + out["J_slack"], 0.0, atol=1e-15)


def test_without_firm_cash_J_is_the_record_flow_identity_month_by_month(plain_run):
    """No co-op or state firm: H change == MonthRecord's flows - taxes + welfare, each month,
    so the quarter's receipts are the three months of that identity summed."""
    economy_cfg, policy, system = ab.configs(NO_FIRM_CASH, 0, TINY["n_agents"])
    keys = ab.row_keys(ab.STREAM_BANK, 4)
    graph = build_graph(ab.N_NODES, ab.GRAPH_KIND, np.random.default_rng(keys[0]),
                        density=ab.GRAPH_DENSITY)
    economy = Economy(economy_cfg, graph, np.random.default_rng(keys[1]), policy, system=system)
    months = TINY["burn_in"] + 3 * TINY["n_quarters"]
    flows = np.array([ab.flow_inflows(economy.step_month()) for _ in range(months)])
    kept = flows[TINY["burn_in"]:].reshape(TINY["n_quarters"], 3, ab.N_NODES).sum(axis=1)
    np.testing.assert_array_equal(plain_run["receipts"], kept)
    assert plain_run["flow_gap"] == 0.0
    assert plain_run["slack_receipts"].any()  # taxes and welfare do move the treasury


def test_nine_node_identity_closes_with_firm_cash_booked_at_the_head(firm_run):
    np.testing.assert_array_equal(firm_run["receipts"].sum(axis=1), -firm_run["slack_receipts"])
    np.testing.assert_allclose(firm_run["J"].sum(axis=1) + firm_run["J_slack"], 0.0, atol=1e-14)
    assert firm_run["flow_gap"] > 0  # the firm-cash booking was needed in this run


def test_node_holdings_book_firm_cash_at_the_heads_node():
    node_money = np.array([10, 20, 30])
    firm_cash = np.array([0, 5, 0, 7])
    home = np.array([2, 0, 1, 0])
    np.testing.assert_array_equal(ab.node_holdings(node_money, firm_cash, home), [22, 20, 30])


def test_flow_summaries_are_scale_invariant_on_the_mapped_J(firm_run):
    J = firm_run["J"]
    a = flow_summaries(J)
    assert np.isfinite(a).all()
    np.testing.assert_allclose(flow_summaries(37.5 * J), a, rtol=1e-9, atol=1e-12)


def test_failure_rules():
    good = dict(Y=np.array([5, 6]), quarter_spending=np.array([1, 2]),
                J=np.zeros((2, 8)), J_slack=np.zeros(2))
    assert ab.failure_reason(good) is None
    assert ab.failure_reason({**good, "Y": np.array([5, 0])}).startswith("collapse")
    assert ab.failure_reason({**good, "quarter_spending": np.array([0, 2])}).startswith("collapse")
    assert ab.failure_reason({**good, "J": np.full((2, 8), np.nan)}) == "non-finite J"


def test_quarter_labels_are_positional_ending_2014Q4():
    labels = ab.quarter_labels(ab.N_QUARTERS)
    assert labels[0] == ab.FIRST_QUARTER == "1953Q3" and labels[-1] == "2014Q4"
    assert len(labels) == 246 and len(set(labels)) == 246


# --- determinism, seeds, sizes --------------------------------------------------------------------

def test_the_same_row_index_gives_the_same_J():
    t = ("bank row", 5, ab.STREAM_BANK, ab.bank_params(6)[5], ab.welfare_index(5),
         TINY["n_agents"], TINY["burn_in"], TINY["n_quarters"], False)
    a, b = ab.run_task(t), ab.run_task(t)
    np.testing.assert_array_equal(a["J"], b["J"])
    np.testing.assert_array_equal(a["J_slack"], b["J_slack"])


def test_enlarging_the_bank_leaves_earlier_rows_unchanged():
    p500 = ab.bank_params(500)
    np.testing.assert_array_equal(ab.bank_params(200), p500[:200])
    np.testing.assert_array_equal(ab.bank_params(300), p500[:300])
    np.testing.assert_array_equal(ab.bank_params(7), p500[:7])
    assert ab.row_keys(ab.STREAM_BANK, 42) == ([ab.ROOT_SEED, 1, 42, 1], [ab.ROOT_SEED, 1, 42, 2])
    assert ab.BANK_SIZES == (200, 300, 500) and ab.N_BANK in ab.BANK_SIZES


def test_each_lhs_block_is_a_latin_hypercube_inside_the_declared_ranges():
    p = ab.bank_params(500)
    start = 0
    for size in ab.LHS_BLOCKS:
        block = p[start:start + size]
        for c, name in enumerate(ab.DIAL_NAMES):
            lo, hi, _ = ab.DIALS[name]
            assert (block[:, c] >= lo).all() and (block[:, c] <= hi).all()
            strata = np.floor((block[:, c] - lo) / (hi - lo) * size).astype(int)
            assert sorted(np.minimum(strata, size - 1)) == list(range(size))
        start += size


def test_heldout_seeds_never_coincide_with_bank_seeds():
    bank = {tuple(k) for i in range(ab.BANK_SIZES[-1]) for k in ab.row_keys(ab.STREAM_BANK, i)}
    held = {tuple(k) for j in range(ab.HELDOUT_MAX_ATTEMPTS)
            for k in ab.row_keys(ab.STREAM_HELDOUT, j)}
    assert not bank & held
    states = {tuple(np.random.SeedSequence(list(k)).generate_state(4)) for k in bank}
    held_states = {tuple(np.random.SeedSequence(list(k)).generate_state(4)) for k in held}
    assert not states & held_states and len(states) == len(bank)
    hp = np.array([ab.heldout_params(j) for j in range(ab.HELDOUT_MAX_ATTEMPTS)])
    assert not (hp[:, None, :] == ab.bank_params(500)[None]).all(axis=2).any()


def test_size_rule_and_settling_check():
    assert ab.bank_size_rule(10.0)["n_bank"] == ab.N_BANK
    assert ab.bank_size_rule(3600.0)["n_bank"] == ab.N_BANK_FALLBACK
    rng = np.random.default_rng(1)
    months = 360
    flat = 1.0 + 0.01 * rng.standard_normal((months, len(ab.AGGREGATES)))
    assert ab.settled(flat, burn_in=120)["passed"]
    drift = flat.copy()
    drift[:120, 0] += np.linspace(5.0, 1.0, 120)  # still far from the kept level at year 10
    res = ab.settled(drift, burn_in=120)
    assert not res["passed"] and not res["by_aggregate"][ab.AGGREGATES[0]]["passed"]
    const = np.zeros((months, len(ab.AGGREGATES)))
    assert ab.settled(const, burn_in=120)["passed"]


NO_Z1_SCRIPT = """
import pathlib, sys, tempfile
from econostockes.discovery import abm_bank, contenders, panel, z1io
RAW = pathlib.Path(panel.RAW).resolve()
DATA = RAW.parent
opened = []

def hook(event, args):
    if event == "open" and isinstance(args[0], (str, bytes, pathlib.Path)):
        path = pathlib.Path(args[0] if not isinstance(args[0], bytes) else args[0].decode())
        try:
            path = path.resolve()
        except OSError:
            return
        if path == DATA or DATA in path.parents:
            opened.append(str(path))

sys.addaudithook(hook)
called = []
for mod, name in ((z1io, "load_z1"), (z1io, "load_fred"), (panel, "load_discovery_panel"),
                  (contenders, "build_contender_tensors")):
    def trap(*a, _n=name, **k):
        called.append(_n)
        raise RuntimeError("Z.1 loader reached: " + _n)
    setattr(mod, name, trap)
# positive control: the hook sees a read under the data directory (the file need not exist)
try:
    open(RAW / "z1" / "control-probe.csv")
except OSError:
    pass
assert opened, "audit hook did not see the control open"
opened.clear()
arrays, meta = abm_bank.build_bank(abm_bank.QUICK["n_rows"], workers=1, quick=True)
abm_bank.write_bank(tempfile.mkdtemp(), arrays, meta)
assert meta["status"] == "ok", meta["status"]
print("OPENED", opened)
print("CALLED", called)
"""


def test_no_z1_loader_or_data_path_is_reached_by_a_bank_build():
    """A full --quick build in a fresh interpreter (workers 1, so every run is in-process), with
    every Z.1 / FRED loader replaced by a trap and an audit hook on every file open under the
    data directory. Fails if any loader is called or any file under data/ is opened, whether the
    import is at module level or deferred; the hook is checked on a control open first."""
    root = pathlib.Path(ab.__file__).resolve().parents[3]
    out = subprocess.run([sys.executable, "-c", NO_Z1_SCRIPT], cwd=root, capture_output=True,
                         text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    lines = dict(line.split(" ", 1) for line in out.stdout.strip().splitlines())
    assert lines["OPENED"] == "[]" and lines["CALLED"] == "[]"


# --- the firm-cash booking, node by node ---------------------------------------------------------

class _BookedEconomy(Economy):
    """Records, per node and month, every money movement between firm cash and the treasury
    (none of which is in the MonthRecord flow formula), at the head's node."""

    def step_month(self):
        self.booked = np.zeros(self.graph.n_nodes, dtype=np.int64)
        return super().step_month()

    def _state_wages_rule(self, a):
        before = self._bailouts
        super()._state_wages_rule(a)
        self.booked[self.home[a]] += self._bailouts - before        # bailout: treasury -> firm

    def _state_month_end(self):
        from econostockes.system import STATE
        cash = self.firm_cash.copy()
        heads = np.flatnonzero(self.firm_type == STATE)
        super()._state_month_end()
        for c in heads:                                              # payout: firm -> treasury
            self.booked[self.home[c]] -= int(cash[c] - self.firm_cash[c])

    def _end_firm(self, head, cause="last_worker"):
        before = self.treasury
        super()._end_firm(head, cause)
        self.booked[self.home[head]] -= self.treasury - before      # ended firm's cash

    def _book_revenue(self, owner, firm_type, coins, node):
        from econostockes.system import COOPERATIVE, STATE
        if firm_type in (COOPERATIVE, STATE) and self.firm_type[owner] != firm_type:
            self.booked[node] -= coins                               # asset lock: to treasury
        super()._book_revenue(owner, firm_type, coins, node)


def _booked_run(params, months: int):
    economy_cfg, policy, system = ab.configs(params, 0, 300)
    keys = ab.row_keys(ab.STREAM_BANK, 9)
    graph = build_graph(ab.N_NODES, ab.GRAPH_KIND, np.random.default_rng(keys[0]),
                        density=ab.GRAPH_DENSITY)
    e = _BookedEconomy(economy_cfg, graph, np.random.default_rng(keys[1]), policy, system=system)
    H = ab.node_holdings(np.bincount(e.home, weights=e.money, minlength=8).astype(np.int64),
                         e.firm_cash, e.home)
    T = e.treasury
    for _ in range(months):
        r = e.step_month()
        H2 = ab.node_holdings(r.node_money, r.firm_cash, r.agent_home)
        yield r, H2 - H - ab.flow_inflows(r), e.booked.copy(), r.treasury - T
        H, T = H2, r.treasury


def test_firm_cash_booking_node_by_node_is_the_firm_treasury_movements_at_the_head():
    """Without migration (mobility 0) the booking ΔH_k - flow formula_k is, node by node and
    month by month, exactly the bailouts received minus the payouts, ended firms' cash and
    asset-locked revenue sent to the treasury by the firms whose head lives at k."""
    params = dials(coop_share=0.5, state_share=0.2, bailout_prob=1.0, mobility=0.0)
    seen = np.zeros(8, dtype=np.int64)
    for r, gap, booked, dT in _booked_run(params, 60):
        np.testing.assert_array_equal(gap, booked)
        seen += np.abs(booked)
    assert (seen > 0).sum() >= 2  # the booking is exercised at several nodes


def test_firm_cash_booking_sums_to_the_treasurys_non_tax_non_welfare_movements():
    """With migration, node by node may differ (a head's move takes the firm's cash), but the
    sum over nodes is exactly -(treasury change - taxes + welfare) every month."""
    params = dials(coop_share=0.5, state_share=0.2, bailout_prob=1.0, mobility=0.5)
    for r, gap, booked, dT in _booked_run(params, 60):
        assert int(gap.sum()) == -(int(dT) - int(r.taxes.sum()) + int(r.welfare.sum()))
        assert int(gap.sum()) == int(booked.sum())


# --- writing the bank -----------------------------------------------------------------------------

def _tiny_bank(status):
    return {"J": np.zeros((1, 3, 8)), "keys": np.zeros((1, 2, 4), dtype=np.int64)}, \
        {"status": status, "x": 1.0}


def test_a_stopped_bank_never_replaces_the_good_one(tmp_path):
    arrays, meta = _tiny_bank("ok")
    ab.write_bank(tmp_path, arrays, meta)
    good = (tmp_path / "abm_bank.npz").read_bytes(), (tmp_path / "abm_bank_meta.json").read_text()
    arrays, meta = _tiny_bank("stopped: failure share 0.2 > 0.1")
    arrays["J"] = np.ones((1, 3, 8))
    written = ab.write_bank(tmp_path, arrays, meta)
    assert [p.name for p in written] == list(ab.STOPPED_FILES)
    assert (tmp_path / "abm_bank.npz").read_bytes() == good[0]
    assert (tmp_path / "abm_bank_meta.json").read_text() == good[1]
    assert not list(tmp_path.glob(".*.tmp"))
    assert json.loads((tmp_path / "abm_bank_stopped_meta.json").read_text())["status"] != "ok"


def test_a_failed_write_leaves_the_good_bank(tmp_path, monkeypatch):
    arrays, meta = _tiny_bank("ok")
    ab.write_bank(tmp_path, arrays, meta)
    good = (tmp_path / "abm_bank.npz").read_bytes()

    def boom(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(np, "savez_compressed", boom)
    with pytest.raises(OSError):
        ab.write_bank(tmp_path, {"J": np.ones((1, 3, 8))}, meta)
    assert (tmp_path / "abm_bank.npz").read_bytes() == good


# --- drift inside the kept window (review M-3) ---------------------------------------------------

def test_drift_statistics_find_a_planted_trend_and_ignore_flat_rows():
    rng = np.random.default_rng(3)
    n_q, money = ab.N_QUARTERS, 200_000
    base = 0.3 * 12 * money
    Y = base * (1 + 0.01 * rng.standard_normal((6, n_q)))
    Y[2] *= np.linspace(1.0, 0.8, n_q)                       # a 20% fall over the window
    J = rng.standard_normal((6, n_q, 8))
    J[4, n_q // 2:] *= 2.0                                    # variance doubles in the 2nd half
    params = ab.bank_params(6)
    out = ab.drift_statistics(J, Y, params, total_money=money, row_index=np.arange(10, 16))
    assert out["n_years"] == 61
    assert out["rows_above_threshold"] == [12] and out["worst_row"]["row"] == 12
    assert out["worst_row"]["trend_sd"] < -1.5
    assert -0.22 < out["worst_row"]["relative_change"] < -0.15
    assert out["white_noise_null_quantiles"]["99"] < ab.DRIFT_THRESHOLD_SD
    assert out["j_sd_ratio_quantiles"]["95"] > 1.5 and 0.9 < out["j_sd_ratio_quantiles"]["50"] < 1.1


BANK = pathlib.Path(ab.__file__).resolve().parents[3] / "results" / "discovery" / "abm_bank.npz"


@pytest.mark.skipif(not BANK.exists(), reason="committed bank not present")
def test_drift_statistics_of_the_committed_bank():
    """The numbers the report and Task 9 cite (fix round 1, M-3)."""
    d = np.load(BANK)
    out = ab.drift_statistics(d["J"], d["Y"], d["params"], quarters=d["quarters"],
                              row_index=d["row_index"])
    assert out["n_years"] == 61 and out["n_above_threshold"] == 9
    assert out["worst_row"]["row"] == 119 and round(out["worst_row"]["relative_change"], 2) == -0.21
    assert abs(out["corr_with_dials"]["coop_share"]) < 0.05
    q = out["j_sd_ratio_quantiles"]
    assert 0.9 < q["5"] < 1.0 < q["50"] < q["95"] < 1.1


# --- --quick end to end ---------------------------------------------------------------------------

def test_quick_end_to_end_writes_a_valid_npz_and_meta(tmp_path):
    root = pathlib.Path(ab.__file__).resolve().parents[3]
    subprocess.run([sys.executable, "-m", "experiments.discovery.build_abm_bank", "--quick",
                    "--out", str(tmp_path)], cwd=root, check=True, capture_output=True)
    data = np.load(tmp_path / "abm_bank.npz")
    meta = json.loads((tmp_path / "abm_bank_meta.json").read_text())
    nq = ab.QUICK["n_quarters"]
    for key in ("J", "J_heldout", "params", "keys", "summaries", "J_slack", "summaries_heldout",
                "keys_heldout", "params_heldout", "row_index"):
        assert key in data.files
    assert data["J"].shape == (ab.QUICK["n_rows"], nq, 8)
    assert data["J_heldout"].shape == (ab.QUICK["n_heldout"], nq, 8)
    assert data["summaries"].shape[0] == ab.QUICK["n_rows"]
    for key in data.files:
        if data[key].dtype.kind == "f":
            assert np.isfinite(data[key]).all(), key
    assert meta["status"] == "ok" and meta["last_quarter"] == "2014Q4"
    assert meta["mode"] == "quick" and meta["n_failed"] == 0
    for key in ("git_sha", "git_dirty", "burn_in_months", "declarations", "failures",
                "runtime_seconds"):
        assert key in meta
    assert set(meta["declarations"]["dials"]) == set(ab.DIAL_NAMES)
    held = {tuple(map(tuple, k)) for k in data["keys_heldout"]}
    assert not held & {tuple(map(tuple, k)) for k in data["keys"]}


def test_burn_in_is_the_r45_declaration_and_the_change_is_disclosed():
    assert ab.BURN_IN_MONTHS == 360 and ab.BURN_IN_MONTHS_V1 == 120
    assert any("R45" in c and "120 -> 360" in c for c in ab.POST_HOC_CHANGES)
    assert ab.declarations()["post_hoc_changes"] == list(ab.POST_HOC_CHANGES)
    assert ab.SETTLE_SDS == 3.0 and ab.SETTLE_LAST_YEARS == 2
