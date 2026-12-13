import hashlib

import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.system import SystemConfig
from econostockes.transport import cosine_pattern, pattern_size


def economy(dial=None, k=8, n=400, seed=0, kind="ring", **kw):
    rng = np.random.default_rng(seed)
    cfg = EconomyConfig(n_agents=n, market_productivity=dial, **kw)
    return Economy(cfg, build_graph(k, kind, rng), rng)


def fingerprints(dial, months=36, seed=0):
    e = economy(dial, seed=seed)
    h = hashlib.sha256()
    out = []
    for rec in run(e, months):
        for a in (rec.agent_money, rec.agent_firm, rec.firm_type, rec.firm_cash, rec.firm_sold,
                  rec.flows, rec.class_counts):
            h.update(np.ascontiguousarray(a).tobytes())
        out.append(h.hexdigest())
    return out


def carry_by_home(e):
    return np.bincount(e.home, weights=e.firm_carry, minlength=e.graph.n_nodes)


def test_unset_and_all_ones_are_bit_identical():
    assert fingerprints(None) == fingerprints((1.0,) * 8)


def test_accounts_are_zero_while_unset():
    e = economy()
    run(e, 3)
    assert all((v == 0).all() for v in e.dial_accounts().values())


def test_factor_scales_output_per_activation():
    e = economy(dial=(1.5, 1.0) + (1.0,) * 6, mobility=0.0)
    run(e, 1)
    acc = e.dial_accounts()
    assert acc["expected"][0] > 0
    assert acc["units"][0] > 0
    lhs = acc["units"] + carry_by_home(e) + acc["dropped"]
    np.testing.assert_allclose(lhs, acc["expected"], atol=1e-9)
    # node 1 has factor 1.0: integer path, no carry, expected == units
    assert carry_by_home(e)[1] == 0.0
    assert acc["expected"][1] == acc["units"][1]


def test_factor_changes_output():
    b = economy(dial=(1.5,) * 8, mobility=0.0)
    run(b, 1)
    assert b.dial_accounts()["units"][0] > 0
    assert carry_by_home(b).sum() > 0
    # dial-off: the integer path makes one unit per activation; at 1.5 node 0 makes more
    ones = economy(dial=(1.0,) * 8, mobility=0.0)
    run(ones, 1)
    assert b.dial_accounts()["expected"][0] > ones.dial_accounts()["expected"][0]


def test_dropped_carry_is_counted():
    e = economy(dial=(1.5,) * 8, mobility=0.0)
    run(e, 2)
    assert (e.firm_carry > 0).any()
    head = int(np.flatnonzero(e.firm_carry > 0)[0])
    node = int(e.home[head])
    carry = float(e.firm_carry[head])
    before = e.dial_accounts()["dropped"][node]
    e._end_firm(head, "dissolved")
    assert e.firm_carry[head] == 0.0
    assert e.dial_accounts()["dropped"][node] == pytest.approx(before + carry)


@pytest.mark.parametrize("system", [SystemConfig(scale_exponent=1.2),
                                    SystemConfig(scale_exponent=0.9)])
def test_identity_holds_when_set_mid_run_with_carry(system):
    rng = np.random.default_rng(2)
    e = Economy(EconomyConfig(n_agents=400, mobility=0.0), build_graph(8, "ring", rng), rng,
                system=system)
    run(e, 4)
    assert (e.firm_carry > 0).any()  # carry exists before the dial is set
    e.set_market_productivity((1.5,) + (0.8,) * 7)
    run(e, 3)
    acc = e.dial_accounts()
    np.testing.assert_allclose(acc["units"] + carry_by_home(e) + acc["dropped"], acc["expected"],
                               atol=1e-9)


def test_identity_holds_in_total_with_mobility():
    e = economy(dial=(1.5,) + (0.8,) * 7, mobility=0.3)
    run(e, 6)
    acc = e.dial_accounts()
    assert (acc["dropped"] + carry_by_home(e) + acc["units"]).sum() == pytest.approx(
        acc["expected"].sum(), abs=1e-9)


def test_set_mid_run_draws_nothing():
    e = economy(seed=3)
    run(e, 4)
    state = e.rng.bit_generator.state
    money = e.total_money()
    e.set_market_productivity([2.0] * 8)
    assert e.total_money() == money
    assert e.rng.bit_generator.state == state


@pytest.mark.parametrize("bad", [(1.0,) * 7, (0.0,) + (1.0,) * 7, (-1.0,) + (1.0,) * 7,
                                 (float("nan"),) + (1.0,) * 7, (float("inf"),) + (1.0,) * 7])
def test_rejects_bad_factors(bad):
    with pytest.raises(ValueError):
        economy().set_market_productivity(bad)
    with pytest.raises(ValueError):
        economy(dial=bad)


@pytest.mark.slow
def test_s0_mobility0_market_money_stats_unchanged():
    # Ring of 8, s 0, mobility 0, dial A_i = 1 + 0.2 cos(2 pi i / 8): mean |x| of the money
    # pattern along the same cosine, after a burn-in, against dial-off, within 3 se.
    pattern = cosine_pattern(np.arange(8), 8)
    dial = tuple(1.0 + 0.2 * pattern)

    def stat(d, seed):
        e = economy(d, seed=seed, mobility=0.0, price_sensitivity=0.0)
        recs = run(e, 36)[6:]
        return float(np.mean([abs(pattern_size(np.asarray(r.node_money, dtype=float), pattern))
                              for r in recs]))
    off = np.array([stat(None, s) for s in range(5)])
    on = np.array([stat(dial, s) for s in range(5)])
    se = np.sqrt(off.var(ddof=1) / 5 + on.var(ddof=1) / 5)
    assert abs(on.mean() - off.mean()) <= 3 * se, (off.mean(), on.mean(), se)
