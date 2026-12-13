import hashlib

import numpy as np
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph


def economy(seed=0, k=4, n=300, **kw):
    rng = np.random.default_rng(seed)
    cfg = EconomyConfig(n_agents=n, **kw)
    return Economy(cfg, build_graph(k, "ring", rng), rng)


def fingerprints(months=12, **kw):
    h = hashlib.sha256()
    out = []
    for rec in run(economy(**kw), months):
        for a in (rec.agent_money, rec.agent_firm, rec.firm_type, rec.firm_cash,
                  rec.firm_sold, rec.flows, rec.class_counts, rec.price, rec.goods_sold):
            h.update(np.ascontiguousarray(a).tobytes())
        out.append(h.hexdigest())
    return out


def test_off_by_default_and_fields_none():
    assert EconomyConfig().record_spenders is False
    rec = run(economy(), 2)[-1]
    assert rec.spent is None and rec.spender_hhi is None


def test_flag_changes_nothing_else():
    assert fingerprints() == fingerprints(record_spenders=True)


def test_hhi_hand_case():
    e = economy(record_spenders=True)
    e.goods = {0: 5}
    node = int(e.home[0])
    e._spent[node] = 40
    e._spenders[node] = {1: 30, 2: 10}
    e._clear_markets()
    assert e._month_spender_hhi[node] == 0.625
    assert e._month_spent[node] == 40


def test_no_goods_node_is_nan_and_spent_zero():
    e = economy(record_spenders=True)
    e.goods = {}
    e._spent[0] = 40
    e._spenders[0] = {1: 40}
    e._clear_markets()
    assert np.isnan(e._month_spender_hhi[0])
    assert e._month_spent[0] == 0
    rec = e._record()
    assert rec.spent[0] == 0 and np.isnan(rec.spender_hhi[0])


def test_spent_matches_price_times_goods():
    recs = run(economy(record_spenders=True), 12)
    seen = 0
    for rec in recs:
        cleared = rec.goods_sold > 0
        assert (rec.spent[~cleared] == 0).all()
        assert np.isnan(rec.spender_hhi[~cleared]).all()
        got = rec.spent[cleared]
        want = np.round(rec.price[cleared] * rec.goods_sold[cleared])
        np.testing.assert_array_equal(got, want.astype(np.int64))
        h = rec.spender_hhi[cleared]
        assert ((h > 0) & (h <= 1 + 1e-12)).all()
        seen += int(cleared.sum())
    assert seen > 0
