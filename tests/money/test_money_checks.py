"""The code checks of spec section 5: identity, bit-identity, and the inflation checks."""

import hashlib

import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.inflation import annual_growth, inflation_series, real_value_loss
from econostockes.money import MoneyConfig
from econostockes.policy import PolicyConfig
from econostockes.system import SystemConfig
from test_snapshots import FINGERPRINT_POLICY_SEED7, FINGERPRINT_SEED7

OFF_BUT_SET = MoneyConfig(firm_credit_cap=4.0, issuance_target="treasury",
                          policy_rate_rule="fixed", wage_reset_months=3)


@pytest.mark.parametrize("money", [MoneyConfig(), OFF_BUT_SET], ids=["default", "inert-fields"])
def test_everything_off_is_bit_identical(money):
    rng = np.random.default_rng(7)
    graph = build_graph(6, "random", rng)
    e = Economy(EconomyConfig(n_agents=600), graph, rng, money_config=money)
    h = hashlib.sha256()
    for rec in run(e, 36):
        for a in (rec.class_counts, rec.flows, rec.node_money):
            h.update(np.ascontiguousarray(a).tobytes())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    assert h.hexdigest() == FINGERPRINT_SEED7

    rng = np.random.default_rng(7)
    graph = build_graph(6, "random", rng)
    policy = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.4,
                          income_tax_threshold=80, wealth_tax_rate=0.02,
                          wealth_tax_exemption=100, welfare_target="unemployed",
                          death_rate=0.01, estate_tax_rate=0.3)
    e = Economy(EconomyConfig(n_agents=600), graph, rng, policy, money_config=money)
    h = hashlib.sha256()
    for rec in run(e, 36):
        for a in (rec.class_counts, rec.flows, rec.node_money, rec.taxes, rec.welfare):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(str((rec.treasury, rec.deaths)).encode())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    assert h.hexdigest() == FINGERPRINT_POLICY_SEED7


@pytest.mark.slow
def test_identity_every_month_with_everything_on():
    rng = np.random.default_rng(3)
    graph = build_graph(6, "random", rng)
    policy = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.4,
                          income_tax_threshold=80, wealth_tax_rate=0.02,
                          wealth_tax_exemption=100, welfare_target="unemployed",
                          death_rate=0.01, estate_tax_rate=0.3)
    money = MoneyConfig(bank_enabled=True, price_response_enabled=True, bank_equity_init=0.02,
                        issuance_path=tuple([300, -300] * 30))
    e = Economy(EconomyConfig(n_agents=500), graph, rng, policy,
                SystemConfig(firm_type_weights=(0.8, 0.15, 0.05)), money_config=money)
    recs = run(e, 60)
    m_last = 500 * 100
    for r in recs:
        m = r.monetary
        assert m.identity_gap == 0
        assert m.money_change == m.money_stock - m_last
        m_last = m.money_stock
        parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax
                 + m.bank_payout + m.legal_costs - m.recap_from_treasury + m.issued
                 - m.withdrawn)
        assert m.money_change == parts
        assert r.agent_money.min() >= 0 and r.firm_cash.min() >= 0 and r.treasury >= 0
    assert sum(r.monetary.new_loans > 0 for r in recs) >= 1
    assert sum(r.monetary.agent_instalments.sum() > 0 for r in recs) >= 1
    assert sum(r.monetary.bank_payout > 0 for r in recs) >= 1


def _pair(seed):
    out = {}
    for name, rate in (("control", 0.0), ("treated", 1.05 ** (1 / 12) - 1)):
        rng = np.random.default_rng(seed)
        graph = build_graph(6, "random", rng)
        money = MoneyConfig(price_response_enabled=True, wage_indexation=1.0,
                            wage_catchup=0.0, wage_slack_beta=0.0, issuance_rate=rate)
        e = Economy(EconomyConfig(n_agents=500), graph, rng, money_config=money)
        out[name] = run(e, 132)
    return out


@pytest.fixture(scope="module")
def pair():
    return _pair(1)


@pytest.mark.slow
def test_issuance_price_growth_matches_money_growth(pair):
    # One seed's price ratio carries about +/-2 points of noise (the control's own index
    # wanders at constant money), so the 0.01 tolerance is applied to the mean gap over
    # seeds 1-5.
    gaps = []
    for seed in range(1, 6):
        p = pair if seed == 1 else _pair(seed)
        c = inflation_series(p["control"])
        t = inflation_series(p["treated"])
        sl = slice(24, 132)
        price = annual_growth(t["price_index"][sl] / c["price_index"][sl])
        gaps.append(price - annual_growth(t["money_stock"][sl]))
        out = {k: np.mean([r.goods_sold.sum() / 500 for r in p[k][sl]])
               for k in ("treated", "control")}
        assert 0.95 <= out["treated"] / out["control"] <= 1.05, (seed, out)
    assert abs(np.mean(gaps)) <= 0.01, (gaps, np.mean(gaps))


@pytest.mark.slow
def test_full_surprise_inflation_cuts_nominal_value_by_39_percent(pair):
    pc = inflation_series(pair["control"])["price_index"]
    pt = inflation_series(pair["treated"])["price_index"]

    def mean(p, lo, hi):  # trailing 12-month windows, months lo..hi (1-based)
        return p[lo - 1:hi].mean()

    loss = 1 - (mean(pc, 121, 132) / mean(pc, 1, 12)) / (mean(pt, 121, 132) / mean(pt, 1, 12))
    assert 0.34 <= loss <= 0.44, (loss, real_value_loss(0.05, 10))
