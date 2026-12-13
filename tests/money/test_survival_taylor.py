"""Taylor rule on searching unemployment (survival plan A, task 7)."""

import dataclasses
import math
from collections import deque

import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import taylor_rate
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.survival import SurvivalConfig, taylor_unemployment
from econostockes.system import CAPITALIST, NO_FIRM, SYSTEMS
from experiments.money.capital_a import arm_config
from experiments.money.money_smoke import DENSITY
from test_survival_helpers import CAPITAL_ARM, survival_economy


def _rate_args(e):
    """The (last, inflation, unemployment) `_update_policy_rate` would hand `taylor_rate`."""
    cfg = e.money_config
    inflation = e._inflation_year
    if math.isnan(inflation):
        inflation = cfg.inflation_target
    return e.policy_rate, inflation


def test_searching_share():
    e = survival_economy(1, n_agents=10, n_nodes=2, posted_wage=True, wage_search=True,
                         u_star_rule="adaptive")
    for w in range(10):
        if e.employer[w] >= 0:
            e._fire(int(e.employer[w]), w)
        e.firm_type[w] = NO_FIRM
        e._firm_owner[w] = False
    e.firm_type[0] = CAPITALIST  # a firm: head 0 and workers 1-4 (5 people)
    e._firm_owner[0] = True
    for w in (1, 2, 3, 4):
        e._hire(0, w)
    e.firm_type[5] = CAPITALIST  # a dormant head: a firm without staff, not a seeker
    # 6, 7, 8 unemployed with no firm; 9 works for head 0 too
    e._hire(0, 9)
    assert e._searching_share() == pytest.approx(0.3)
    # Amendment 4: the outside option's u is over the labour force, seekers + employees; the
    # owners (head 0, the dormant head 5) are out of it: 3 / (3 + 5)
    assert e._labour_force_u() == pytest.approx(3 / 8)
    for w in (1, 2, 3, 4, 9):
        e._fire(0, w)
    for w in range(10):
        e.firm_type[w] = CAPITALIST
    assert e._labour_force_u() == 0.0  # no labour force: no one is without a job


def test_adaptive_gap_zero_in_first_month():
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="adaptive")
    last, inflation = _rate_args(e)
    e._update_policy_rate()
    assert e.policy_rate == taylor_rate(last, inflation, e.money_config.u_star, e.money_config)


def test_adaptive_uses_trailing_mean():
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="adaptive")
    e._u_hist.extend([0.1, 0.2])
    e._seekers = lambda: 90  # 90 of 300
    last, inflation = _rate_args(e)
    e._update_policy_rate()
    cfg = e.money_config
    assert e.policy_rate == pytest.approx(taylor_rate(last, inflation, cfg.u_star + 0.1, cfg))
    assert list(e._u_hist) == [0.1, 0.2, 0.3]


def test_fixed_rule_unchanged():
    e = survival_economy(2, posted_wage=True, wage_search=True)
    assert not hasattr(e, "_u_hist")
    last, inflation = _rate_args(e)
    e._update_policy_rate()
    assert e.policy_rate == taylor_rate(last, inflation, e._unemployed_share(), e.money_config)


def test_history_window_is_u_star_months():
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="adaptive",
                         u_star_months=3)
    assert isinstance(e._u_hist, deque) and e._u_hist.maxlen == 3


def test_vu_no_seeker_skips_both_appends():
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="vu")
    e._seekers = lambda: 0
    e._update_policy_rate()
    assert len(e._u_hist) == 0 and len(e._theta_hist) == 0


def test_vu_appends_both_and_records_theta():
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="vu")
    e._seekers = lambda: 30
    e._vacancy_total_live = lambda: 5
    e._update_policy_rate()
    assert len(e._u_hist) == len(e._theta_hist) == 1
    assert e._theta_hist[0] == 5 / 30  # theta from the whole number of seekers
    assert e._theta_hist[0] == pytest.approx(e._vu_now)


def test_vu_argument_matches_rule():
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="vu")
    e._u_hist.extend([0.1, 0.2])
    e._theta_hist.extend([1.0, 2.0])
    e._seekers = lambda: 90
    e._vacancy_total_live = lambda: 90  # theta = 90 / 90 = 1.0
    last, inflation = _rate_args(e)
    e._update_policy_rate()
    cfg = e.money_config
    arg = taylor_unemployment("vu", [0.1, 0.2, 0.3], [1.0, 2.0, 1.0], cfg.u_star)
    assert e.policy_rate == pytest.approx(taylor_rate(last, inflation, arg, cfg))


def test_taylor_unemployment_validates_rule_first():
    with pytest.raises(ValueError, match="u_star rule"):
        taylor_unemployment("bogus", [], [], 0.05)
    with pytest.raises(ValueError, match="u_star rule"):
        taylor_unemployment("fixed", [0.1], [], 0.05)


def test_adaptive_with_fixed_policy_rate_rejected():
    base_econ, base_money, banking, _ = arm_config("capital")
    money = dataclasses.replace(base_money, policy_rate_rule="fixed")
    graph = build_graph(2, "random", np.random.default_rng([0, 0]), density=DENSITY)
    with pytest.raises(ValueError, match="u_star_rule.*policy_rate_rule"):
        Economy(EconomyConfig(n_agents=40, **base_econ), graph, np.random.default_rng([0, 1]),
                MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                banking=banking, capital=CAPITAL_ARM,
                survival=SurvivalConfig(posted_wage=True, wage_search=True,
                                        u_star_rule="adaptive"))


def test_records_u_star_and_vu():
    e = survival_economy(3, n_agents=60, n_nodes=2, posted_wage=True, wage_search=True,
                         u_star_rule="vu", record_survival=True)
    recs = [e.step_month() for _ in range(4)]
    for r in recs:
        assert not math.isnan(r.survival.u_star)
    assert recs[-1].survival.u_star == pytest.approx(sum(e._u_hist) / len(e._u_hist))


def test_vu_now_is_nan_in_a_month_with_no_seeker():
    # task 7 review: theta is this month's, not a stale one
    e = survival_economy(2, posted_wage=True, wage_search=True, u_star_rule="vu")
    e._seekers = lambda: 30
    e._vacancy_total_live = lambda: 5
    e._update_policy_rate()
    assert e._vu_now == 5 / 30
    e._seekers = lambda: 0
    e._update_policy_rate()
    assert math.isnan(e._vu_now)


@pytest.mark.slow
def test_vu_histories_stay_the_same_length():
    # a multi-month V/U run: u and theta join their windows in the same months (ruling N11)
    e = survival_economy(3, posted_wage=True, wage_search=True, u_star_rule="vu",
                         record_survival=True, u_star_months=12)
    for _ in range(24):
        r = e.step_month()
        assert len(e._u_hist) == len(e._theta_hist)
        assert math.isnan(r.survival.vu) == (e._seekers() == 0)
    assert len(e._u_hist) == 12
