import hashlib

import numpy as np
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig
from econostockes.record import CAPITALISTS, WORKERS, UNEMPLOYED

def economy(k=5, n=500, seed=0, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng)

def test_snapshots_match_the_record_totals():
    e = economy(mobility=0.3)
    for rec in run(e, 24):
        assert rec.agent_money.dtype == np.int64 and rec.agent_money.shape == (500,)
        assert rec.agent_money.sum() == rec.total_money
        assert np.bincount(rec.agent_home, weights=rec.agent_money, minlength=5).astype(int).tolist() \
            == rec.node_money.tolist()
        for cls in (CAPITALISTS, WORKERS, UNEMPLOYED):
            counts = np.bincount(rec.agent_home[rec.agent_class == cls], minlength=5)
            assert counts.tolist() == rec.class_counts[:, cls].tolist()

def test_snapshots_are_copies():
    e = economy()
    first = e.step_month()
    kept = first.agent_money.copy()
    run(e, 6)
    assert np.array_equal(first.agent_money, kept)

def test_wright_mode_has_snapshots_too():
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=100, revenue_rule="wright"), build_graph(1, "empty", rng), rng)
    rec = e.step_month()
    # in Wright mode the coins in the market value pool V are not agents' money
    assert rec.agent_money.sum() + e.pool == 10_000 == rec.total_money
    assert (rec.agent_home == 0).all()

def test_inflow_minus_outflow_is_the_change_in_node_money():
    e = economy(k=6, n=600, mobility=0.3)
    before = np.bincount(e.home, weights=e.money, minlength=6).astype(np.int64)
    for rec in run(e, 36):
        total = rec.flows.sum(axis=0)
        assert (total.sum(axis=0) - total.sum(axis=1)).tolist() == (rec.node_money - before).tolist()
        before = rec.node_money


# Seeded regression: this test exists to catch any unintended change to the economy's
# behaviour (class histories, flows, node money, final money, homes, employers). The constant
# must only be updated together with a deliberate, documented model change.
FINGERPRINT_SEED7 = "651008b827a3c5718130e8db4a3a63503d46c56eb67ff22d950d3875f8bf9f07"


def test_seeded_run_matches_the_recorded_fingerprint():
    rng = np.random.default_rng(7)
    graph = build_graph(6, "random", rng)
    e = Economy(EconomyConfig(n_agents=600), graph, rng)
    h = hashlib.sha256()
    for rec in run(e, 36):
        for a in (rec.class_counts, rec.flows, rec.node_money):
            h.update(np.ascontiguousarray(a).tobytes())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    assert h.hexdigest() == FINGERPRINT_SEED7


# Seeded regression for a policy run, all stage 2b levers on (two-band income tax, wealth tax
# with exemption, deaths, estate tax, welfare to the unemployed), default system. The constant
# must only be updated together with a deliberate, documented model change.
FINGERPRINT_POLICY_SEED7 = "9bdaa39acd26c0996319b3e0b102746ff67c8d3987f6433a0310ffcd00d01b05"


def test_seeded_policy_run_matches_the_recorded_fingerprint():
    rng = np.random.default_rng(7)
    graph = build_graph(6, "random", rng)
    policy = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.4,
                          income_tax_threshold=80, wealth_tax_rate=0.02,
                          wealth_tax_exemption=100, welfare_target="unemployed",
                          death_rate=0.01, estate_tax_rate=0.3)
    e = Economy(EconomyConfig(n_agents=600), graph, rng, policy)
    h = hashlib.sha256()
    for rec in run(e, 36):
        for a in (rec.class_counts, rec.flows, rec.node_money, rec.taxes, rec.welfare):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(str((rec.treasury, rec.deaths)).encode())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    assert h.hexdigest() == FINGERPRINT_POLICY_SEED7
