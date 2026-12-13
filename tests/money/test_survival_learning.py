"""Owners learn their firm's type and exit on the outside option (survival plan B, task 4; spec
layer 3 "Belief" and "Exit", Amendment 2; preflight B2, B4, B5, S1-S5, N1, N2, N19).

Under `learning_exit` each capitalist owner runs a Kalman filter (local level) on its firm's real
value added per producer v = (revenue - wear - interest) / price index / producers (pre-tax,
Amendment 4), from a prior set at founding from young firms nearby. From the month after founding
it closes as "outside_option" when expected profit, v_hat x P x producers - posted wage x staff
less the profit tax on it when positive, is below
the outside option plus the monthly deposit return on the firm's net liquidation value; this
replaces plan A's trailing tests (solvent_loss, solvent_dormant), after the distress causes and
only while the assets cover the debt. The injection test is the same belief test."""

import math

import numpy as np
import pytest
from econostockes.capital import BOOK_EXIT_CAUSES, LEARNING_EXIT_CAUSES
from econostockes.firm_learning import drift_var, kalman_step, outside_option
from econostockes.system import CAPITALIST
from fingerprint_util import BOOKS_ARM
from test_survival_helpers import set_node_price, survival_economy
from test_survival_owner import _firm
from test_survival_types import TYPES

LEARNING = {**TYPES, "learning_exit": True}


def _economy(seed=3, **kw):
    """The `learning` arm: the `types` switches with `learning_exit`."""
    return survival_economy(seed, capital=BOOKS_ARM, **{**LEARNING, **kw})


def _at(e, node, k):
    """k agents living at `node`."""
    return [int(a) for a in np.flatnonzero(e.home == node)[:k]]


def _belief(e, head, mean, var=0.01, drift=0.0):
    e._belief_mean[head] = mean
    e._belief_var[head] = var
    e._drift_var[head] = drift
    e._prior_var[head] = var


def _exit_setup(mean, cash=0, rate=0.0):
    """A firm with one hire and the owner (producers 2), posted wage 50, the only staffed firm
    at its node (mean posted wage 50, 35 net of the 30% income tax), price index 1, labour-force
    u 0.1 (Amendment 4), no welfare last month, published at 6c (`_publish_stats`, Amendment 3),
    h 0.35 (outside threshold 0.65 x 35 x 0.9 = 20.475), deposit rate `rate`, no debt or capital
    (L = cash)."""
    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=cash, index=50 / e.config.average_wage)
    _belief(e, head, mean)
    e.price_index = 1.0
    e._labour_force_u = lambda: 0.1
    e._welfare_share = 0
    e._publish_stats()
    for bank in e.banks:
        bank.deposit_rate = rate
    return e, head


def test_learning_cause_kept_apart():
    # B2: the cause has its own tuple; plan A's book causes are unchanged
    assert LEARNING_EXIT_CAUSES == ("outside_option",)
    assert "outside_option" not in BOOK_EXIT_CAUSES


def test_observation_per_person():
    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    e.price_index = 2.0
    e._agent_revenue[head] = 300
    e._wear_month[head] = 10
    e._firm_interest_paid[head] = 10
    # (300 - 10 - 10) / 2 / 2 producers (the owner and one hire); wages are not deducted, nor
    # the profit tax (Amendment 4: pre-tax, so no wage tax shield)
    e._agent_wages_paid[head] = 50
    assert e._real_value_added(head) == pytest.approx(70.0)
    # without the working owner the producers are the staff: 280 / 2 / 1
    e._owner_on = False
    assert e._real_value_added(head) == pytest.approx(140.0)
    # ... and a firm with no staff gives no observation
    e._fire(head, worker)
    assert e._real_value_added(head) is None
    # no price level yet: no observation
    e._owner_on = True
    e.price_index = math.nan
    assert e._real_value_added(head) is None


def test_value_added_is_pre_tax():
    # Amendment 4: the profit tax `_book_revenue` takes (which deducts wages) leaves v as it is
    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    e.price_index = 1.0
    e._agent_wages_paid[head] = 400
    before = int(e.firm_cash[head])
    e._book_revenue(head, CAPITALIST, 1000, 0)
    assert int(e.firm_cash[head]) - before < 1000  # a profit tax was taken
    assert e._real_value_added(head) == pytest.approx(1000 / 2)


def test_no_observation_in_founding_month():
    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    e._founded_month[head] = e.month
    e.price_index = 1.0
    e._agent_revenue[head] = 300
    _belief(e, head, 0.0)
    assert e._real_value_added(head) is None
    e._update_beliefs()
    assert e._belief_mean[head] == 0.0 and e._belief_var[head] == 0.01
    assert math.isnan(e._obs_month[head]) and e._resid_n[head] == 0
    # nor is the firm tested: belief 0 would close it
    e._labour_force_u = lambda: 0.1
    assert not e._learning_exit(head)
    assert e._exit_cause(head) is None


def test_belief_updates_on_observation():
    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    e.price_index = 1.0
    e._agent_revenue[head] = 120  # v = 60 a producer
    _belief(e, head, 50.0, var=4.0, drift=1.0)
    e._r0 = 30.0
    e._update_beliefs()
    mean, var = kalman_step(50.0, 4.0, 60.0, 30.0 / 2, 1.0)
    assert e._belief_mean[head] == pytest.approx(mean)
    assert e._belief_var[head] == pytest.approx(var)
    assert e._obs_month[head] == pytest.approx(60.0)
    rec = e._survival_record()
    assert rec.observation[head] == pytest.approx(60.0)
    assert rec.belief_mean[head] == pytest.approx(mean)
    assert rec.belief_var[head] == pytest.approx(var)
    assert math.isnan(rec.observation[worker]) and math.isnan(rec.belief_mean[worker])


def test_month_without_observation_predicts_only():
    # learning_no_owner: a firm with no staff observes nothing; its variance still drifts
    e = _economy(working_owner=False)
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    e._fire(head, worker)
    e.price_index = 1.0
    _belief(e, head, 50.0, var=4.0, drift=1.0)
    e._update_beliefs()
    assert e._belief_mean[head] == 50.0 and e._belief_var[head] == pytest.approx(5.0)
    assert math.isnan(e._obs_month[head])


def test_prior_from_young_firms_nearby():
    # graph of seed 3: node 0 - {1, 2}, node 1 - {0, 3}; node 2's neighbourhood is {2, 0},
    # node 3's {3, 1}
    e = _economy()
    e.month = 20
    e.price_index = 2.0
    young0, old0, young1, founder2, founder3 = (
        _at(e, 0, 2)[0], _at(e, 0, 2)[1], _at(e, 1, 1)[0], _at(e, 2, 1)[0], _at(e, 3, 1)[0])
    for h in (young0, old0, young1):
        _firm(e, h, [], cash=100)
    e._founded_month[young0] = 15  # aged 5
    e._founded_month[old0] = 2  # aged 18
    e._founded_month[young1] = 10  # aged 10
    e._obs_month[:] = np.nan
    e._obs_month[young0] = 1.2
    e._obs_month[old0] = 0.6
    e._obs_month[young1] = 0.9
    e._learning_stats()
    # node 2 sees node 0's young firm only
    e.firm_type[founder2] = CAPITALIST
    e._firm_founded(founder2)
    assert e._belief_mean[founder2] == pytest.approx(1.2)
    # node 3 sees node 1's young firm
    e.firm_type[founder3] = CAPITALIST
    e._firm_founded(founder3)
    assert e._belief_mean[founder3] == pytest.approx(0.9)
    # no young firm near node 3: young firms economy-wide
    e._obs_month[young1] = np.nan
    e._learning_stats()
    e._firm_founded(founder3)
    assert e._belief_mean[founder3] == pytest.approx(1.2)
    # no young firm anywhere: every firm that observed
    e._obs_month[young0] = np.nan
    e._learning_stats()
    e._firm_founded(founder3)
    assert e._belief_mean[founder3] == pytest.approx(0.6)
    # no observation at all: the price scale, <w> / 2 / P before any node clears ...
    e._obs_month[:] = np.nan
    e._learning_stats()
    e._firm_founded(founder3)
    assert e._belief_mean[founder3] == pytest.approx(50 / 2.0)
    # ... and p_hat / P once the node has cleared
    set_node_price(e, 3, [60.0] * len(e._node_prices))
    e._firm_founded(founder3)
    assert e._belief_mean[founder3] == pytest.approx(60 / 2.0)


def test_prior_sd_from_node_price():
    e = _economy()
    e.price_index = 2.0
    founder = _at(e, 2, 1)[0]
    e.firm_type[founder] = CAPITALIST
    # before any node clears: <w> / 2 = 50 over the index
    e._firm_founded(founder)
    sd = 0.25 * 50 / 2.0
    assert e._belief_var[founder] == pytest.approx(sd * sd)
    assert e._prior_var[founder] == pytest.approx(sd * sd)
    assert e._drift_var[founder] == pytest.approx(drift_var(sd, 0.995))
    assert e._resid_n[founder] == 0 and e._resid_sq_sum[founder] == 0.0
    # with the node's trailing price p_hat 60: 0.25 x 60 / 2
    set_node_price(e, 2, [60.0] * len(e._node_prices))
    e._firm_founded(founder)
    sd = 0.25 * 60 / 2.0
    assert e._belief_var[founder] == pytest.approx(sd * sd)
    # no price index yet: one real unit (a coin price is never deflated by a missing index)
    e.price_index = math.nan
    e._firm_founded(founder)
    assert e._belief_var[founder] == pytest.approx(0.25 ** 2)
    # off: no belief
    off = _economy(learning_exit=False)
    off.firm_type[founder] = CAPITALIST
    off._firm_founded(founder)
    assert math.isnan(off._belief_mean[founder])


def test_month0_prior_scale():
    # amended ruling T4: before the first price index (a level in coins) the prior's scale is
    # one real unit: mean 1, sd type_sd, never a coin amount
    e = _economy()
    assert e.month == 0 and math.isnan(e.price_index)
    founder = _at(e, 2, 1)[0]
    e.firm_type[founder] = CAPITALIST
    e._firm_founded(founder)
    assert e._belief_mean[founder] == pytest.approx(1.0)
    assert e._belief_var[founder] == pytest.approx(0.25 ** 2)
    assert e._drift_var[founder] == pytest.approx(drift_var(0.25, 0.995))
    # even where a node has a trailing price
    set_node_price(e, 2, [60.0] * len(e._node_prices))
    e._firm_founded(founder)
    assert e._belief_mean[founder] == pytest.approx(1.0)
    assert e._belief_var[founder] == pytest.approx(0.25 ** 2)


def test_obs_var_starts_cross_firm():
    # Review Focus 3. R0 = mean over last month's observers of producers x (v - mean v)^2
    e = _economy()
    a, b, c = _at(e, 0, 3)
    for h in (a, b, c):
        _firm(e, h, [], cash=100)
    e._obs_month[:] = np.nan
    e._obs_month[a], e._obs_month[b], e._obs_month[c] = 1.0, 2.0, 3.0
    e._staff[b] = [_at(e, 1, 1)[0]]  # b has two producers
    e._learning_stats()
    assert e._r0 == pytest.approx((1 * 1.0 + 2 * 0.0 + 1 * 1.0) / 3)
    # with fewer than two observers: NaN, each firm uses its own prior variance
    e._obs_month[b] = e._obs_month[c] = np.nan
    e._learning_stats()
    assert math.isnan(e._r0)
    # observations 1 and 2 use R0, observation 3 the mean of the two earlier own terms
    f = _economy()
    head, worker = _at(f, 0, 2)
    _firm(f, head, [worker], cash=500)
    _belief(f, head, 10.0, var=4.0, drift=0.5)
    m, v = 10.0, 4.0
    terms = []
    for k, (obs, r0) in enumerate([(14.0, 6.0), (8.0, 9.0), (12.0, 100.0), (11.0, 100.0)]):
        f._r0 = r0
        f._learn(head, obs, 2)
        sigma2 = r0 if k < 2 else sum(terms) / len(terms)
        terms.append(2 * (obs - m) ** 2)
        m, v = kalman_step(m, v, obs, sigma2 / 2, 0.5)
        assert f._belief_mean[head] == pytest.approx(m)
        assert f._belief_var[head] == pytest.approx(v)
        assert f._resid_n[head] == k + 1
        assert f._resid_sq_sum[head] == pytest.approx(sum(terms))


def test_r0_fallback_is_real_unit_squared():
    # ruling T4 R0 fallback: with fewer than two observers last month, sigma^2 is one real
    # unit squared, (p_hat / P)^2 (the Poisson variance of a producer's real output), not the
    # prior variance
    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    _belief(e, head, 10.0, var=4.0, drift=0.5)
    e._prior_var[head] = 3.0
    e._r0 = math.nan
    e.price_index = 2.0
    set_node_price(e, int(e.home[head]), [60.0] * len(e._node_prices))
    assert e._price_scale(head) == pytest.approx(30.0)
    e._learn(head, 14.0, 2)
    mean, var = kalman_step(10.0, 4.0, 14.0, 30.0 ** 2 / 2, 0.5)
    assert e._belief_mean[head] == pytest.approx(mean)
    assert e._belief_var[head] == pytest.approx(var)
    # before any price level: 1
    f = _economy()
    _firm(f, head, [worker], cash=500)
    _belief(f, head, 10.0, var=4.0, drift=0.5)
    f._r0 = math.nan
    assert math.isnan(f.price_index) and f._price_scale(head) == 1.0
    f._learn(head, 14.0, 2)
    mean, _ = kalman_step(10.0, 4.0, 14.0, 1.0 / 2, 0.5)
    assert f._belief_mean[head] == pytest.approx(mean)


def test_deflated_by_this_months_level():
    # ruling T4 deflator: P is this month's price level (clearing precedes 10b), not the
    # trailing index left by last month's step 17; the same P in the exit test and the prior
    from econostockes.money import price_level

    e = _economy()
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=500)
    e.price_index = 30.0  # month 0's index, from one low level
    e._month_price[:] = np.nan
    e._month_goods_sold[:] = 0
    e._month_price[0], e._month_goods_sold[0] = 60.0, 10
    e._month_price[1], e._month_goods_sold[1] = 40.0, 10
    level = price_level(e._month_price, e._month_goods_sold)  # (3600 + 1600) x 10 / 1000
    assert level == pytest.approx(52.0)
    assert e._learning_deflator() == pytest.approx(52.0)
    e._agent_revenue[head] = 208
    assert e._real_value_added(head) == pytest.approx(208 / 52 / 2)
    _belief(e, head, 1.0)
    assert e._expected_profit(head) == pytest.approx(
        e._after_tax(1.0 * 52 * 2 - e._posted(head)))
    set_node_price(e, int(e.home[head]), [78.0] * len(e._node_prices))
    e._month_price[0], e._month_goods_sold[0] = 60.0, 10  # set_node_price reset them
    assert e._price_scale(head) == pytest.approx(78 / 52)
    # a month with no priced sale: the trailing index
    e._month_price[:] = np.nan
    assert e._learning_deflator() == 30.0
    assert e._real_value_added(head) == pytest.approx(208 / 30 / 2)


def test_exit_below_outside_option():
    e, head = _exit_setup(35.0)
    assert e._posted(head) == 50 and e._producers(head) == 2
    # 35 x 1 x 2 - 50 x 1 = 20 before the 30% profit tax (Amendment 4)
    assert e._expected_profit(head) == pytest.approx(14.0)
    assert outside_option(0.35, 50.0, 0.1) == pytest.approx(29.25)
    # Amendment 3: owning 14 + 0.35 x 35 x 0.9 < not owning 35 x 0.9 (+ 0.1 x b, b = 0)
    assert e._pub_u == 0.1 and e._pub_wage[0] == 50.0 and e._pub_b == 0
    assert e._learning_exit(head)
    assert e._exit_cause(head) == "outside_option"


def test_expected_profit_after_profit_tax():
    """Amendment 4: expected profit is the pre-tax figure less the profit tax on it when
    positive, by the economy's income tax bands (`income_tax`, as `_profit_tax`)."""
    from dataclasses import replace

    e, head = _exit_setup(30.0)
    assert e._expected_profit(head) == pytest.approx(10.0 - 3.0)  # 60 - 50, taxed at 30%
    _belief(e, head, 20.0)
    assert e._expected_profit(head) == pytest.approx(-10.0)  # a loss is not taxed
    _belief(e, head, 35.0)
    e.policy = replace(e.policy, income_tax_threshold=10, income_tax_high_rate=0.5)
    assert e._expected_profit(head) == pytest.approx(20.0 - (0.3 * 10 + 0.5 * 10))
    _belief(e, head, 35.25)  # 20.5 pre-tax: the bands without the floor
    assert e._expected_profit(head) == pytest.approx(20.5 - (0.3 * 10 + 0.5 * 10.5))
    e.policy = replace(e.policy, income_tax_rate=0.0, income_tax_threshold=None,
                       income_tax_high_rate=None)
    assert e._expected_profit(head) == pytest.approx(20.5)


def test_stays_above_outside_option():
    e, head = _exit_setup(40.0)
    assert e._expected_profit(head) == pytest.approx(21.0)  # 30 less the 30% profit tax
    assert not e._learning_exit(head)  # 21 + 11.025 > 31.5
    assert e._exit_cause(head) is None


def test_liquidation_return_flips_to_exit():
    # L 1200 at 12% a year: r x L = 12, so 21 < 20.475 + 12
    e, head = _exit_setup(40.0, cash=1200, rate=0.12)
    assert e._book_liquidation(head) == 1200
    assert e._learning_exit(head)
    assert e._exit_cause(head) == "outside_option"
    # L is cash + floor(haircut x book) - owed, at least 0
    e.banks[0].firm_debt[head] = 5000
    assert e._book_liquidation(head) == 0


def test_trailing_tests_replaced():
    e, head = _exit_setup(40.0)
    e._loss_months[head] = 6
    e._dormant_months[head] = 10
    assert e._exit_cause(head) is None
    # off: plan A's trailing test closes it
    e._learning_on = False
    assert e._exit_cause(head) == "solvent_loss"


def test_distress_still_first():
    e, head = _exit_setup(1.0)
    e._defaulted[head] = True
    assert e._exit_cause(head) == "distress_loan"
    e._defaulted[head] = False
    e._wage_unpaid[head] = True
    assert e._exit_cause(head) == "distress_wage"
    e._wage_unpaid[head] = False
    # an insolvent firm is not closed by its owner's belief (S3)
    e.banks[0].firm_debt[head] = 100
    assert not e._assets_cover(head)
    assert e._exit_cause(head) is None


def test_injection_uses_belief():
    e, head = _exit_setup(40.0)
    e.money[head] = 1000
    e._loss_months[head] = 6  # the trailing test would refuse
    assert e._owner_continues(head)
    assert e._inject(head, 100) == 100
    _belief(e, head, 35.0)
    e._loss_months[head] = 0
    assert not e._owner_continues(head)
    assert e._inject(head, 100) == 0


def test_no_owner_firm_without_staff_closes():
    # S4: learning_no_owner, producers 0: expected profit 0 < outside option
    e = _economy(working_owner=False)
    head, worker = _at(e, 0, 2)
    _firm(e, head, [worker], cash=0, index=50 / e.config.average_wage)
    e._fire(head, worker)
    _belief(e, head, 100.0)
    e.price_index = 1.0
    e._labour_force_u = lambda: 0.1
    e._publish_stats()
    assert e._producers(head) == 0 and e._expected_profit(head) == 0.0
    assert e._exit_cause(head) == "outside_option"


def test_heir_keeps_belief():
    # Review Focus 4
    e, head = _exit_setup(40.0)
    _belief(e, head, 40.0, var=2.0, drift=0.3)
    e._resid_sq_sum[head] = 7.0
    e._resid_n[head] = 3
    e._die(head)
    assert e.firm_type[head] == CAPITALIST
    assert e._belief_mean[head] == 40.0 and e._belief_var[head] == 2.0
    assert e._drift_var[head] == 0.3
    assert e._resid_sq_sum[head] == 7.0 and e._resid_n[head] == 3
    # the heir continues the filter from there (observation 4: own residual mean 7 / 3)
    e._learn(head, 44.0, 2)
    mean, var = kalman_step(40.0, 2.0, 44.0, 7.0 / 3 / 2, 0.3)
    assert e._belief_mean[head] == pytest.approx(mean)
    assert e._belief_var[head] == pytest.approx(var)
    # closure clears it
    e._close_firm(head, "outside_option")
    assert math.isnan(e._belief_mean[head]) and math.isnan(e._belief_var[head])
    assert math.isnan(e._drift_var[head]) and e._resid_n[head] == 0
    assert e._resid_sq_sum[head] == 0.0


def test_learning_exits_counted():
    e, head = _exit_setup(35.0)
    e._learning_month = 0
    e._close_firm(head, "outside_option")
    assert e._survival_record().learning_exits == 1


@pytest.mark.slow
def test_learning_identities():
    """The `learning` arm for 36 months: every identity and the profit pool exact every
    month, beliefs on capitalist heads only, and some firms close on the outside option."""
    e = _economy(0)
    exits = beliefs = 0
    causes = []
    for _ in range(36):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        s = r.survival
        assert s.profit == (s.owner_spending + s.investment - s.nonowner_net_saving
                            - s.noncapitalist_revenue)
        exits += s.learning_exits
        causes += [x[3] for x in r.capital.exits]
        cap = e.firm_type == CAPITALIST
        beliefs += int(np.isfinite(s.belief_mean[cap]).sum())
        assert np.isnan(s.belief_mean[~cap]).all()
        # an observation is a capitalist firm's, or one that closed at this 10b
        closed = np.zeros_like(cap)
        closed[[x[0] for x in r.capital.exits]] = True
        assert np.isnan(s.observation[~cap & ~closed]).all()
    assert exits > 0 and causes.count("outside_option") == exits
    assert "solvent_loss" not in causes and "solvent_dormant" not in causes
    assert beliefs > 0


@pytest.mark.slow
def test_prior_scale_guard():
    """Review M5: the priors are on the observations' scale (real units). In the `learning`
    arm, seed 0, at month 12: the median own per-producer variance (mean producers x
    residual^2) of firms with three or more observations is within 10x of R0 (a prior on a coin
    scale makes the first residual dominate it, ~600x); the median predicted variance of the
    belief (belief var + drift var) is below R0 (the uncertainty about the mean is below one
    month's per-producer noise); and month-0 founders' drift variances are of the same order
    as later founders' (no month-1 founder exists in this run)."""
    e = _economy(0)
    for _ in range(13):
        e.step_month()
    assert math.isfinite(e._r0) and e._r0 > 0
    cap = e.firm_type == CAPITALIST
    seasoned = cap & (e._resid_n >= 3)
    own = float(np.median(e._resid_sq_sum[seasoned] / e._resid_n[seasoned]))
    assert e._r0 / 10 <= own <= e._r0 * 10
    live = cap & np.isfinite(e._belief_var)
    assert float(np.median(e._belief_var[live] + e._drift_var[live])) < e._r0
    first = float(np.median(e._drift_var[live & (e._founded_month == 0)]))
    later = float(np.median(e._drift_var[live & (e._founded_month >= 1)]))
    assert max(first, later) / min(first, later) < 10
