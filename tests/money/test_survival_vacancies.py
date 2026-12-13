"""Vacancies and firing from expected revenue (survival plan A, task 4; spec section 5,
"Vacancy" and "Firing", as amended by R1 and R2). Under `wage_search` each capitalist head
(staffed or dormant) fixes at step 6c n*_v = min(n_MR, the affordable staff) and posts
v = max(n*_v - n, 0); F1 fires at once down to the same n* and caps n*_v with it. n_MR counts
the m-th worker's exact revenue under the node's clearing rule at p_hat, the node's revenue per
unit over the last `firing_window` months (R1, R2). One affordability rule (controller ruling on the
task 4 review): the largest n with credit >= D(n) and credit - D(n) + R >= n w, D(n) =
w max(n - paid, 0) the wages still due this month, R(n) = p_hat x q(n) the revenue the n kept
will earn (amendment R4).

The brief's hand-checked cases had credit money 0. Under the ruling's rule a firm with no
credit money can keep no one (it cannot pay this month's wages before clearing), so those cases
give the firm credit money 150: 150 >= 3 x 50 and 150 - 150 + 3 x 75 >= 150 (p_hat 75), so the
affordable staff is again 3 and n*_v 3, v 2, 2 fired, v 3 dormant as the brief has them."""

import numpy as np
from econostockes.system import CAPITALIST
from test_survival_helpers import sell_at_node, set_node_price, survival_economy

HEAD = 0
STAFF = [1, 2, 3, 4, 5]


def _economy(**kw):
    return survival_economy(3, posted_wage=True, wage_search=True, **kw)


def _firm(e, staff, prices=(70, 80), units=0, own=0, months=3, money=150):
    """HEAD's capitalist firm, posted wage 50, with `staff`, founded `months` months ago: its
    node cleared at `prices` (p_hat their mean) and sold `units` last month, `own` of them
    HEAD's, and its credit money is `money` (no line)."""
    for w in (HEAD, *staff):
        if e.employer[w] >= 0:
            e._fire(int(e.employer[w]), w)
    e.firm_type[HEAD] = CAPITALIST
    e.wage_index[HEAD] = 1.0
    for w in staff:
        e._hire(HEAD, w)
    if not staff:
        e._firm_owner[HEAD] = False  # dormant (the capital arm's exit rule keeps it)
    e._founded_month[HEAD] = e.month - months
    e._firm_month_start()
    set_node_price(e, int(e.home[HEAD]), prices, units)
    e._sold_last[HEAD] = own
    e.money[HEAD] = money
    e.firm_line[HEAD] = 0
    e._payroll_paid.clear()
    assert e._posted(HEAD) == 50 and e._credit_money(HEAD) == money


def test_vacancies_from_expected_revenue():
    # p_hat 75 pays a wage of 50 (the node sold nothing last month: a unit earns the price);
    # credit 150: affordable 3 (D(3) = 150)
    e = _economy()
    _firm(e, STAFF[:1])
    assert e._price_estimate(HEAD) == 75.0
    states = e.rng.bit_generator.state, e._survival_rng.bit_generator.state
    e._vacancy_step()
    assert (e.rng.bit_generator.state, e._survival_rng.bit_generator.state) == states
    assert e._vacancy_target[HEAD] == 3
    assert e._vacancies_start[HEAD] == 2
    assert e._vacancies(HEAD) == 2
    e._hire(HEAD, STAFF[1])  # a live vacancy counts the current staff
    assert e._vacancies(HEAD) == 1


def test_no_vacancy_when_a_hire_does_not_pay():
    e = _economy()
    _firm(e, STAFF[:1], prices=(45, 50))  # p_hat 47.5 < 50
    e._vacancy_step()
    assert e._vacancy_target[HEAD] == 0
    assert e._vacancies_start[HEAD] == 0 and e._vacancies(HEAD) == 0


def test_vacancies_read_p_hat_alone():
    # R2: last month the node cleared at 40, which does not pay 50, but p_hat is
    # (80 + 90 + 40) / 3 = 70: the firm posts (no min with last month's price)
    e = _economy()
    _firm(e, STAFF[:1], prices=(80, 90, 40))
    e._revenue_last[HEAD] = 40
    e._vacancy_step()
    assert e._vacancy_target[HEAD] == 3 and e._vacancies(HEAD) == 2


def test_p_hat_is_the_node_mean_over_the_firing_window():
    e = _economy()
    node = int(e.home[HEAD])
    assert e._price_estimate(HEAD) is None  # the node has never cleared
    months = e.capital.firing_window
    set_node_price(e, node, [500] + [60] * (months - 1) + [72])
    assert e._price_estimate(HEAD) == (60 * (months - 1) + 72) / months
    other = next(h for h in range(e.config.n_agents) if e.home[h] == node and h != HEAD)
    assert e._price_estimate(other) == e._price_estimate(HEAD)  # every firm at the node


def test_p_hat_is_the_revenue_per_unit_over_the_window():
    # ruling on the re-review's observation 1: p_hat is what a unit earned at the node over the
    # window, window spending / window units, not the mean of the monthly prices (a thin month's
    # price spike would count as much as a full month). 10 units for 500 then 1 unit for 200:
    # 700 / 11, not mean(50, 200) = 125
    e = _economy()
    node = int(e.home[HEAD])
    sell_at_node(e, node, 500, 10)
    sell_at_node(e, node, 200, 1)
    assert e.last_price[node] == 200.0
    assert e._price_estimate(HEAD) == 700 / 11
    # a month with nothing sold adds nothing; the price still read through the window
    e._month_spent[node] = 0
    e._month_goods_sold[node] = 0
    e._push_node_prices()
    assert e._price_estimate(HEAD) == 700 / 11


def test_p_hat_without_units_in_the_window_is_the_mean_price():
    # no unit sold at the node over the window: the mean of its known prices, as before
    e = _economy()
    node = int(e.home[HEAD])
    set_node_price(e, node, [60, 90])
    assert e._price_estimate(HEAD) == 75.0


def test_marginal_revenue_at_the_share_of_m_workers():
    # R1, the review's case at w 50: 14 staff selling 14 of the node's 34 units at p_hat 50.7.
    # The old rule held the share 0.41 for every m (50.7 x 0.59 = 29.9 < 50: fire all 14); at
    # the share m workers would have, MR(m) = 1723.8 x 20 / ((20 + m)(19 + m)) >= 50 to m 6
    e = _economy()
    staff = [h for h in range(1, 40) if h != HEAD][:14]
    _firm(e, staff, prices=(50.7,), units=34, own=14, money=100_000)
    e._vacancy_step()
    assert e._vacancy_target[HEAD] == 6
    e._firing_rule(HEAD)
    assert len(e._staff[HEAD]) == 6


def test_founding_month_scan_has_no_units_of_its_own():
    # m2: a head founding again reads none of its old firm's sales as its own. With its old
    # 30 of 34 units, Q_o would be 4 and MR(1) = 1723.8 x 4 / 5 = 1379; as a new firm Q_o is
    # 34 and MR(1) = 1723.8 / 35 = 49.3 < 50
    e = _economy()
    _firm(e, STAFF[:1], prices=(50.7,), units=34, own=30, money=10_000)
    assert e._staff_wanted_at(HEAD, 5) == 5
    e._founded_month[HEAD] = e.month
    assert e._staff_wanted_at(HEAD, 5) == 0


def test_fire_down_to_wanted_staff():
    e = _economy()
    _firm(e, STAFF)
    e._payroll_paid.clear()
    e._firing_rule(HEAD)
    assert len(e._staff[HEAD]) == 3
    assert sum(e.employer[w] == HEAD for w in STAFF) == 3
    e._vacancy_step()
    assert e._vacancies(HEAD) == 0


def test_dormant_firm_posts_vacancies():
    e = _economy()
    _firm(e, [])
    assert e.firm_type[HEAD] == CAPITALIST and not e._firm_owner[HEAD]
    e._vacancy_step()
    assert e._vacancies_start[HEAD] == 3 and e._vacancies(HEAD) == 3


def test_no_price_known_skips_the_test():
    e = _economy()
    _firm(e, STAFF[:1], prices=(), months=1, money=200)
    e._price_known[:] = False
    assert e._price_estimate(HEAD) is None
    e._vacancy_step()  # no revenue: 200 >= 2 x 50 and 200 - 100 >= 100, not 3
    assert e._vacancy_target[HEAD] == 2 and e._vacancies(HEAD) == 1


def test_affordable_staff_at_step_6c():
    # (a) credit 100, p_hat 40, w 50, no one paid: n 1 (100 >= 50, 100 - 50 + 40 >= 50); not 2
    # (100 >= 100 but 0 + 80 < 100); n_MR at p_hat 40 < 50 would be 0, so n_MR is skipped here
    e = _economy()
    _firm(e, STAFF[:1], prices=(40,), money=100)
    assert e._affordable_staff(HEAD, 100, 0) == 1


def test_affordability_counts_the_revenue_of_the_staff_kept():
    # R4: R(n) = p_hat x q(n), not the old staff's trailing revenue. A firm founded this month
    # (no revenue row) with credit 100 at p_hat 75 keeps 2: 100 - 100 + 150 >= 100 (the old
    # rule, R 0, kept 100 // (2 x 50) = 1, so a founder with one wage was emptied by F1)
    e = _economy()
    _firm(e, STAFF[:2], prices=(75,), months=0, money=100)
    assert e._founded_month[HEAD] == e.month
    assert e._affordable_staff(HEAD, 100, 0) == 2
    e._firing_rule(HEAD)
    assert len(e._staff[HEAD]) == 2


def test_f1_keeps_what_step_6c_allowed():
    # (b) 2 staff, credit 100, p_hat 75: 6c allows 2 (D(3) = 150 > 100); after both are paid
    # credit is 0, D 0 and F1 keeps the 2 (0 + 150 >= 2 x 50), and no place reopens
    e = _economy()
    _firm(e, STAFF[:2], money=100)
    e._vacancy_step()
    assert e._vacancy_target[HEAD] == 2 and e._vacancies(HEAD) == 0
    e._pay_staff(HEAD)
    assert e._credit_money(HEAD) == 0 and len(e._payroll_paid[HEAD]) == 2
    e._firing_rule(HEAD)
    assert len(e._staff[HEAD]) == 2
    assert e._vacancy_target[HEAD] == 2 and e._vacancies(HEAD) == 0


def test_f1_lowers_the_vacancy_target():
    # (c) 6c posts 2 vacancies (target 3); the owner's money then falls to 50: F1 affords
    # 50 // 50 = 1 (50 - 50 + 75 >= 50), keeps its 1 worker and caps the target at 1
    e = _economy()
    _firm(e, STAFF[:1])
    e._vacancy_step()
    assert e._vacancies(HEAD) == 2
    e.money[HEAD] = 50
    e._firing_rule(HEAD)
    assert len(e._staff[HEAD]) == 1
    assert e._vacancy_target[HEAD] == 1 and e._vacancies(HEAD) == 0


def test_fired_places_are_not_reopened():
    # 5 staff, target 3 at 6c: F1 fires 2 and the target stays 3, so no vacancy reopens
    e = _economy()
    _firm(e, STAFF)
    e._vacancy_step()
    assert e._vacancy_target[HEAD] == 3
    e._firing_rule(HEAD)
    assert len(e._staff[HEAD]) == 3 and e._vacancies(HEAD) == 0


def test_f1_reuses_the_month_scan():
    # F1 does not rerun the n_MR scan when step 6c's covers the affordable staff
    e = _economy()
    _firm(e, STAFF)
    e._vacancy_step()
    calls = []
    scan = e._staff_wanted_at
    e._staff_wanted_at = lambda *args: calls.append(args) or scan(*args)
    e._firing_rule(HEAD)
    assert not calls and len(e._staff[HEAD]) == 3
    e._founded_month[HEAD] = e.month  # a firm founded this month scans afresh
    e._firing_rule(HEAD)
    assert calls


def test_firm_founded_this_month_has_no_vacancy():
    e = _economy()
    _firm(e, STAFF[:1])
    e._vacancy_step()
    e._founded_month[HEAD] = e.month
    assert e._vacancies(HEAD) == 0


def test_non_capitalist_heads_post_none():
    e = _economy()
    e._vacancy_step()
    other = e.firm_type != CAPITALIST
    assert not e._vacancy_target[other].any() and not e._vacancies_start[other].any()


def test_node_price_window_and_last_month_sold():
    # each month end pushes every node's `last_price` (NaN before it first cleared); step 1
    # keeps last month's units sold per head
    e = _economy(record_survival=True)
    for _ in range(3):
        r = e.step_month()
        newest = e._node_prices[(e._node_price_next - 1) % len(e._node_prices)]
        known = e._price_known
        assert (newest[known] == e.last_price[known]).all() and np.isnan(newest[~known]).all()
        assert r.survival.vacancies.tolist() == e._vacancies_start.tolist()
        assert r.survival.vacancies_total == int(e._vacancies_start.sum())
    last = e._firm_sold.copy()
    assert last.any()
    e._money_save_last_month()
    assert e._sold_last.tolist() == last.tolist()


def test_identities_under_wage_search():
    # every coin accounted for; and a firm that fires never has a vacancy right after (the
    # review's probe: places just fired were reopened)
    e = _economy(record_survival=True)
    fired = []
    layoff = e._fire_chosen

    def checked(a, staff, u):
        layoff(a, staff, u)
        fired.append(a)
        assert e._vacancies(a) == 0

    e._fire_chosen = checked
    posted = 0
    for _ in range(12):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert (e.money >= 0).all()
        posted += r.survival.vacancies_total
    assert posted > 0 and fired


def test_withdrawn_vacancy_is_not_unfilled():
    # task 6 m3: vacancies F1 withdrew the month they were posted do not count as unfilled
    for withdraw in (False, True):
        e = _economy(vacancy_wages=True)
        _firm(e, STAFF[:1])
        e._vacancy_step()
        assert e._vacancies(HEAD) == 2
        if withdraw:
            e.money[HEAD] = 50  # F1 now affords 1 and caps the target at it
            e._firing_rule(HEAD)
            assert e._vacancies(HEAD) == 0
        assert e._vacancy_withdrawn[HEAD] == withdraw
        e.month += 1
        e._survival_month_start()
        assert e._unfilled[HEAD] == (not withdraw)
