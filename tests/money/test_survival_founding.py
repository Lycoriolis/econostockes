"""Founding as occupational choice (survival plan B, task 6; spec layer 5, Amendment 2,
preflight S10, S11, N3-N5, N9, N17, N18).

Under `occupational_founding` every agent has an h_i (lognormal, median `outside_h`, log sd
`h_dispersion`), drawn at init and again for an heir. At its first activation of the month an
agent heading no firm founds a solo capitalist firm when the prior expected profit of one
producer (prior mean x P) + h_i x the mean posted wage at its node beats its outside income and
its net money beats one month's payroll at the founder's posted wage (S10: the lower median of
the seekers' reservation wages nearby, rounded up, at most the local mean). H1's founding draw
is retired. The learning exit uses the owner's own h_i."""

import copy
import math
import time

import numpy as np
import pytest
from econostockes.economy import run
from econostockes.system import CAPITALIST, NO_FIRM
from fingerprint_util import BOOKS_ARM, books_fingerprints
from test_survival_b_pins import FOUNDING_FINGERPRINT
from test_survival_customers import CUSTOMERS
from test_survival_helpers import survival_economy
from test_survival_learning import _belief
from test_survival_owner import _firm

FOUNDING = {**CUSTOMERS, "occupational_founding": True}
FOUNDING_SWITCHES = dict(working_owner=True, firm_types=True, learning_exit=True,
                         customer_capital=True, occupational_founding=True)


def _economy(seed=3, **kw):
    """The `founding` arm: the `customers` switches with `occupational_founding`."""
    return survival_economy(seed, capital=BOOKS_ARM, **{**FOUNDING, **kw})


def _at(e, node, k):
    """k agents living at `node`."""
    return [int(a) for a in np.flatnonzero(e.home == node)[:k]]


def _stats(e, node, profit, wage, u, b=0):
    """The month's published statistics at `node` (step 6c), set by hand: the prior profit of
    one producer, the mean posted wage, searching u and last month's welfare per recipient;
    deposit rates 0 (no return on the stake)."""
    for bank in e.banks:
        bank.deposit_rate = 0.0
    e._found_profit[node] = profit
    e._pub_wage[node] = wage
    e._pub_u = u
    e._pub_b = b


def test_h_lognormal():
    e = _economy(0, n_agents=10_000)
    h = e._owner_h
    assert h.shape == (10_000,) and (h > 0).all()
    assert np.median(h) == pytest.approx(0.35, abs=0.01)
    assert np.log(h).std() == pytest.approx(0.5, abs=0.01)
    # N9: the N draws come first on `_firm_rng`, spawned after every other generator
    off = survival_economy(0, n_agents=10_000, capital=BOOKS_ARM, **CUSTOMERS)
    assert np.isnan(off._owner_h).all()
    assert off._survival_rng.bit_generator.state == e._survival_rng.bit_generator.state
    first = off._firm_rng.standard_normal(10_000)
    assert np.allclose(np.log(h), math.log(0.35) + 0.5 * first)


def test_unemployed_founds_when_owning_beats_not_owning():
    """Amendment 3: owning = prior profit + h x net w (1 - u); not owning = net w (1 - u) +
    u x b; found when owning > not owning + r x stake. Net w: 50 less the 30% wage tax = 35."""
    e = _economy()
    a = _at(e, 0, 1)[0]
    e.money[a] = 1_000
    e._owner_h[a] = 0.3
    # not owning 35 x 0.9 = 31.5; owning profit + 0.3 x 31.5 = profit + 9.45
    _stats(e, 0, 22.0, 50.0, 0.1)
    assert e._outside_income(a) == pytest.approx(31.5)
    assert not e._considers_founding(a)
    e._found_profit[0] = 22.1
    assert e._considers_founding(a)
    # welfare: + u x b = 0.1 x 42
    e._pub_b = 42
    assert e._outside_income(a) == pytest.approx(35.7)
    assert not e._considers_founding(a)
    e._found_profit[0] = 26.3
    assert e._considers_founding(a)
    # the return on the stake: 1% a month on min(1000, 6 x 50) = 3 coins
    e._pub_b = 0
    for bank in e.banks:
        bank.deposit_rate = 0.12
    e._found_profit[0] = 25.0
    assert not e._considers_founding(a)
    e._found_profit[0] = 25.1
    assert e._considers_founding(a)
    before = int(e.money[a])
    index, wage = e._solo_founder_wage(a)
    draws = e._firm_rng.bit_generator.state
    e._occupational_found(a)
    assert e.firm_type[a] == CAPITALIST and e._solo(a) and not e._staff[a]
    assert e._founded_month[a] == e.month
    assert e._posted(a) == wage and e.wage_index[a] == index
    assert e._equity[a] == min(before, e.survival.equity_months * wage)
    assert e.money[a] == before - e._equity[a]
    assert e.firm_cash[a] == e._equity[a]
    assert np.isfinite(e._log_theta[a]) and np.isfinite(e._belief_mean[a])
    assert e._firm_rng.bit_generator.state != draws  # theta drawn
    assert e._customer_stock[a] == 0.0
    assert e._payroll_slot[a] == -1  # no payroll slot, no hire
    assert e._occupational_month == 1
    # a head founds nothing more
    assert not e._considers_founding(a)


def test_publish_stats_match_prior():
    """The per-node prior profit (6c) is the prior mean a founder there gets x P, by the same
    helpers as `_set_prior` and the exit test; w, u and b are published with it."""
    e = _economy()
    run(e, 4)
    e._publish_stats()
    assert e._pub_u == pytest.approx(e._labour_force_u())
    assert e._pub_b == e._welfare_share
    for node in range(e.graph.n_nodes):
        a = int(np.flatnonzero(e.home == node)[0])  # any agent there: the prior is the node's
        e.firm_type[a] = CAPITALIST
        e._firm_founded(a)
        p = e._learning_deflator()
        # Amendment 4: the prior is pre-tax; the solo founder's profit is taxed
        assert e._found_profit[node] == pytest.approx(e._after_tax(e._belief_mean[a] * p))
        assert e._pub_wage[node] == pytest.approx(e._local_mean_wage([node]))


def test_publish_stats_cold_start():
    """N18: before any price, one real unit is worth the node's price, <w> / 2 before it
    clears (less the profit tax, Amendment 4); the mean posted wage is <w> / 2, labour-force
    u = 1, no welfare yet."""
    e = _economy()
    e._publish_stats()
    assert np.allclose(e._found_profit, e._after_tax(e._two_avg_wage / 2))
    assert e._after_tax(e._two_avg_wage / 2) < e._two_avg_wage / 2
    assert np.allclose(e._pub_wage, e._two_avg_wage / 2)
    assert e._pub_u == 1.0 and e._pub_b == 0


def test_welfare_per_recipient_published():
    """b is last month's welfare per recipient (`_pay_welfare`), published at 6c; with welfare
    paid to everyone a founder gives nothing up, so b = 0."""
    e = _economy()
    eligible = np.zeros(e.config.n_agents, dtype=bool)
    eligible[:10] = True
    e.treasury = 1_000 + e._reserve_target()
    e._pay_welfare(eligible)
    assert e._welfare_share == 100
    e._publish_stats()
    assert e._pub_b == 100
    e._welfare_share = 0
    e._pay_welfare(np.zeros(e.config.n_agents, dtype=bool))  # nobody eligible: none paid
    assert e._welfare_share == 0
    from dataclasses import replace
    e.policy = replace(e.policy, welfare_target="all")
    e._welfare_share = 100
    e._publish_stats()
    assert e._pub_b == 0


def test_both_tests_read_the_published_u():
    """The exit test and the founding test read 6c's published u, not the live share."""
    e, head = _exit_setup(35.0, 0.35)
    assert e._learning_exit(head)  # 14 + 0.35 x 31.5 = 25.03 < 31.5
    e._labour_force_u = lambda: 0.9  # live u moves after 6c: the tests do not see it
    assert e._learning_exit(head)
    a = _at(e, 1, 1)[0]
    e.money[a] = 1_000
    e._owner_h[a] = 0.35
    _stats(e, 1, 20.0, 50.0, 0.1)
    assert not e._considers_founding(a)  # 31.03 < 31.5 at the published u
    e._publish_stats()  # a new 6c publishes u 0.9: both tests now read it
    e._found_profit[1] = 20.0
    e._pub_wage[1] = 50.0
    assert e._pub_u == 0.9
    assert not e._learning_exit(head)  # 14 + 0.35 x 3.5 > 3.5
    assert e._considers_founding(a)


def test_one_valuation_at_both_margins():
    """An owner whose expected profit and liquidation value equal a founder's prior profit
    and stake closes exactly when that founder would not found (strict either way)."""
    # owner: E 20 less the 30% profit tax = 14, L 300 at 1% a month; h 0.65:
    # 14 + 20.475 = 34.475 < 31.5 + 3
    e, head = _exit_setup(35.0, 0.65, cash=300, rate=0.12)
    assert e._book_liquidation(head) == 300
    assert e._learning_exit(head)
    a = _at(e, 1, 1)[0]
    e.money[a] = 300  # stake min(300, 6 x 50) = 300
    e._owner_h[a] = 0.65
    _stats(e, 1, 14.0, 50.0, 0.1)
    for bank in e.banks:
        bank.deposit_rate = 0.12
    assert e._solo_founder_wage(a)[1] == 50
    assert not e._considers_founding(a)
    e._owner_h[[head, a]] = 0.66  # 14 + 20.79 = 34.79 > 34.5
    assert not e._learning_exit(head) and e._considers_founding(a)


def test_jobless_searches_first_then_founds():
    """Amendment 3: a jobless agent searches at its first activation; with no acceptable
    offer it weighs founding."""
    e = _economy()
    a = _at(e, 0, 1)[0]
    e.money[a] = 1_000
    e._owner_h[a] = 0.35
    _stats(e, 0, 60.0, 50.0, 0.1)
    e._first_activation[:] = True
    e._activate(a)
    assert not math.isnan(e._reservation[a])  # it searched (its reservation was set)
    assert e.firm_type[a] == CAPITALIST and not e._first_activation[a]
    # only the first activation of the month considers founding
    b = _at(e, 0, 2)[1]
    e.money[b] = 1_000
    e._owner_h[b] = 0.35
    e._first_activation[b] = False
    e._activate(b)
    assert e.firm_type[b] == NO_FIRM
    # the flag is reset at step 1d
    e._survival_month_start()
    assert e._first_activation.all()


def test_jobless_hired_does_not_found():
    e = _economy()
    boss, worker, a = _at(e, 0, 3)
    _firm(e, boss, [worker], cash=10_000, index=1.0)
    e._vacancy_target[boss] = 3  # two live vacancies at 50
    e.money[a] = 1_000
    e._owner_h[a] = 0.35
    e._reservation[a] = 10.0
    _stats(e, 0, 60.0, 50.0, 0.1)
    assert e._considers_founding(a)  # it would found without the offer
    e._first_activation[:] = True
    e._activate(a)
    assert e.employer[a] == boss and e.firm_type[a] == NO_FIRM
    assert e._occupational_month == 0


def test_employed_founders_stake_counts_its_final_pay():
    """Final-review minor 6: an employee's stake in the founding test is the equity it would
    move, which `_occupational_found` computes after the final pay it is still owed this month
    (its posted wage net of the wage tax), not before."""
    from econostockes.survival import founding_equity

    e = _economy()
    boss, a = _at(e, 0, 2)
    _firm(e, boss, [a], cash=10_000, index=50 / e.config.average_wage)
    e.money[a] = 100
    e._owner_h[a] = 0.2
    _stats(e, 0, 0.0, 50.0, 0.1)
    for bank in e.banks:
        bank.deposit_rate = 0.12  # 1% a month
    wage = e._solo_founder_wage(a)[1]
    assert a not in e._payroll_paid.get(boss, set())
    stake = founding_equity(100 + 35, wage, e.survival.equity_months)
    assert stake > 100  # the final pay raises the stake
    # owning profit + 0.2 x 31.5 against its net wage 35 + 1% of the stake
    edge = 35 + 0.01 * stake - 6.3
    e._found_profit[0] = edge - 0.01
    assert not e._considers_founding(a)
    e._found_profit[0] = edge + 0.01
    assert e._considers_founding(a)
    e._occupational_found(a)
    assert e._equity[a] == stake
    # once paid this month, nothing more is owed: the stake is its money now
    f = _economy()
    boss, b = _at(f, 0, 2)
    _firm(f, boss, [b], cash=10_000, index=50 / f.config.average_wage)
    f.money[b] = 100
    f._payroll_paid.setdefault(boss, set()).add(b)
    assert f._final_pay_owed(b) == 0
    assert e._final_pay_owed(boss) == 0  # a head is owed no wage


def test_employed_founds_and_quits():
    e = _economy()
    boss, a = _at(e, 0, 2)
    _firm(e, boss, [a], cash=10_000, index=50 / e.config.average_wage)
    e.money[a] = 1_000
    e._owner_h[a] = 0.2
    # outside income: its posted wage 50, net 35; owning profit + 0.2 x 31.5 = profit + 6.3
    _stats(e, 0, 28.8, 50.0, 0.1)
    assert e._outside_income(a) == 35
    assert e._considers_founding(a)
    e._found_profit[0] = 28.6
    assert not e._considers_founding(a)
    e._found_profit[0] = 28.8
    _, wage = e._solo_founder_wage(a)
    e._first_activation[a] = True
    e._activate(a)  # an employee weighs founding before its search
    assert e.employer[a] == -1 and a not in e._staff[boss]
    assert e._solo(boss)  # its employer may become solo
    assert e.firm_type[a] == CAPITALIST and e._solo(a)
    # final pay as a move: 50 coins from the firm (less the wage tax), then the equity
    assert e.firm_cash[boss] == 10_000 - 50 and e._agent_wage_income[a] == 50
    assert e._equity[a] == min(1_035, e.survival.equity_months * wage)


def test_no_founding_without_payroll_money():
    e = _economy()
    a = _at(e, 0, 1)[0]
    e._owner_h[a] = 0.35
    _stats(e, 0, 60.0, 50.0, 0.1)
    _, wage = e._solo_founder_wage(a)
    e.money[a] = wage
    assert not e._considers_founding(a)
    e.money[a] = wage + 1
    assert e._considers_founding(a)


def test_h1_founding_retired():
    """A seeker with no vacancy stays unemployed: the fallback draw never founds."""
    e = _economy()
    e.money[:] = 100_000
    a = _at(e, 0, 1)[0]
    e._reservation[a] = 10.0
    off = copy.deepcopy(e)
    off._occupational_on = False
    for _ in range(20):
        e._search_rule(a)
    assert (e.firm_type == NO_FIRM).all() and e.employer[a] == -1 and e._foundings == 0
    for _ in range(20):  # not vacuous: plan A's fallback founds here
        off._search_rule(a)
    assert off._foundings > 0


def test_solo_founder_wage_from_seekers():
    """Review Focus 5 (S10): the lower median of the seekers' reservation wages at the node
    and its neighbours, rounded up, at most the local mean (50); no seeker: the local mean."""
    e = _economy()
    boss, worker, founder, s1, s2, s3, s4 = _at(e, 0, 7)
    _firm(e, boss, [worker], cash=10_000, index=50 / e.config.average_wage)
    assert e._founding_wage(founder, math.nan)[1] == 50
    # nobody searching (NaN reservations are left out): the local mean
    assert e._solo_founder_wage(founder) == (1.0, 50)
    e._reservation[[s1, s2, s3]] = [44.0, 40.0, 42.0]
    e._reservation[founder] = 10.0  # the founder is not its own seeker
    assert e._solo_founder_wage(founder) == (42 / 50, 42)
    e._reservation[s4] = 46.0  # an even count: the lower middle
    assert e._solo_founder_wage(founder)[1] == 42
    e._reservation[[s1, s2, s3, s4]] = [41.2, 41.2, 70.0, 80.0]
    assert e._solo_founder_wage(founder)[1] == 42  # rounded up
    e._reservation[[s1, s2, s3, s4]] = [60.0, 70.0, 80.0, np.nan]
    assert e._solo_founder_wage(founder)[1] == 50  # at most the local mean
    # employed agents and heads are not seekers
    e._reservation[[s1, s2, s3, s4]] = np.nan
    e._reservation[worker] = 20.0
    assert e._solo_founder_wage(founder)[1] == 50


def test_solo_wage_recomputed_monthly():
    """Amendment 3: while solo, step 6c posts the going asking wage again every month."""
    e = _economy()
    boss, worker, founder, s1, s2, s3 = _at(e, 0, 6)
    _firm(e, boss, [worker], cash=10_000, index=50 / e.config.average_wage)
    e._reservation[[s1, s2, s3]] = [44.0, 40.0, 42.0]
    e.money[founder] = 1_000
    e._occupational_found(founder)
    assert e._posted(founder) == 42
    e.month += 1
    e._reservation[[s1, s2, s3]] = [30.0, 34.0, 32.0]
    e._vacancy_step()
    assert e._posted(founder) == 32
    e._reservation[[s1, s2, s3]] = np.nan
    e._vacancy_step()
    assert e._posted(founder) == e._founding_wage(founder, math.nan)[1]
    # its hire is paid the posted wage (no R3 below it)
    e._reservation[[s1, s2, s3]] = [30.0, 34.0, 32.0]
    e._vacancy_step()
    e._reservation[s1] = 20.0
    e._vacancy_hire(founder, s1)
    assert e._posted(founder) == 32
    # staffed: 6c leaves its wage alone
    e._reservation[s2] = 10.0
    e._vacancy_step()
    assert e._posted(founder) == 32


def _exit_setup(mean, h, cash=0, rate=0.0):
    """A firm with one hire and the owner (producers 2), posted wage 50, the only staffed firm
    at its node (mean posted wage 50, 35 net of tax), price level 1, labour-force u 0.1, no
    welfare, published at 6c; the owner's h_i `h`, L = `cash`, deposit rate `rate`."""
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
    e._owner_h[head] = h
    return e, head


def test_exit_uses_own_h():
    # expected profit 35 x 2 - 50 = 20, 14 after the profit tax; owning 14 + h x 31.5 against
    # not owning 31.5
    e, head = _exit_setup(35.0, 0.35)
    assert e._learning_exit(head)  # 25.03 < 31.5
    e._owner_h[head] = 0.7
    assert not e._learning_exit(head)  # 36.05 > 31.5
    assert e._exit_cause(head) is None
    e._owner_h[head] = 1.2  # N3: h > 1
    assert not e._learning_exit(head)


def test_heir_uses_own_h():
    """Review Focus 4: the heir draws its own h_i at the slot's reset and applies it."""
    e, head = _exit_setup(35.0, 0.7)
    assert not e._learning_exit(head)
    rng = copy.deepcopy(e._firm_rng)
    e.money[head] = 1_000
    e._die(head)
    h = math.exp(math.log(0.35) + 0.5 * rng.standard_normal())
    assert e._owner_h[head] == pytest.approx(h)
    assert e.firm_type[head] == CAPITALIST and e._belief_mean[head] == 35.0
    assert e._learning_exit(head) == (14.0 + h * 31.5 < 31.5)
    # off: the heir draws nothing
    off = survival_economy(3, capital=BOOKS_ARM, **CUSTOMERS)
    state = off._firm_rng.bit_generator.state
    off._die(0)
    assert off._firm_rng.bit_generator.state == state and math.isnan(off._owner_h[0])


def test_record_fields():
    e = _economy()
    r = e.step_month()
    assert np.allclose(r.survival.owner_h, e._owner_h)
    assert r.survival.occupational_foundings == e._occupational_month > 0
    assert r.survival.foundings == 0
    off = survival_economy(3, capital=BOOKS_ARM, **CUSTOMERS).step_month()
    assert np.isnan(off.survival.owner_h).all() and off.survival.occupational_foundings == 0


@pytest.mark.slow
def test_founding_identities():
    e = _economy(0)
    start = time.perf_counter()
    total = 0
    for _ in range(36):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        s = r.survival
        assert s.profit == (s.owner_spending + s.investment - s.nonowner_net_saving
                            - s.noncapitalist_revenue)
        assert s.foundings == 0  # H1's draw never founds
        assert np.isfinite(s.owner_h).all()
        assert (e.money >= 0).all() and (e.firm_cash >= 0).all()
        total += s.occupational_foundings
    assert total > 0
    assert time.perf_counter() - start < 30


@pytest.mark.slow
def test_founding_arm_fingerprint():
    assert books_fingerprints(**FOUNDING_SWITCHES)[-1] == FOUNDING_FINGERPRINT
