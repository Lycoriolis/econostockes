"""Wage-directed search, reservation wages and founding (survival plan A, task 5; spec section
5, "Search" and "Founding under layers 1-4", 5b-c). Under `wage_search` an unemployed seeker
(no employer, no firm) and an employed worker of a capitalist firm that searches this month
(its month-start draw below phi, at its first activation, or in arrears) sample up to beta
live vacancies at their node and its neighbours (H1's node weights), and take the highest
posted wage: the unemployed at or above their reservation wage, the employed above their
posted wage (at or above it in arrears). An unemployed seeker with no acceptable offer falls
back to H1's draw, capitalist heads excluded, and a drawn agent with no firm founds at the
local mean posted wage."""

import math

import numpy as np
import pytest
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM
from test_survival_helpers import set_node_price, survival_economy


def _economy(**kw):
    return survival_economy(3, posted_wage=True, wage_search=True, **kw)


def _at(e, node, skip=()):
    """The unemployed agents with no firm living at `node`, `skip` left out."""
    free = (e.home == node) & (e.employer < 0) & (e.firm_type == NO_FIRM) & ~e._firm_owner
    return [int(i) for i in np.flatnonzero(free) if int(i) not in skip]


def _firm(e, head, staff, wage, vacancies=0):
    """`head`'s capitalist firm posting `wage`, with `staff` and `vacancies` live vacancies,
    founded three months ago, with money for any final pay."""
    e.firm_type[head] = CAPITALIST
    e.wage_index[head] = wage / e.config.average_wage
    for w in staff:
        e._hire(head, w)
    if not staff:
        e._firm_owner[head] = False  # dormant (the capital arm's exit rule keeps it)
    e._founded_month[head] = e.month - 3
    e._vacancy_target[head] = len(staff) + vacancies
    e.money[head] = 1000
    assert e._posted(head) == wage and e._vacancies(head) == vacancies


def _neighbour(e, node=0):
    return int(e.graph.neighbors[node][0])


def _states(e):
    return e.rng.bit_generator.state, e._survival_rng.bit_generator.state


def test_takes_best_wage_above_reservation():
    nb = _neighbour(_economy())
    for r, best in ((58, "B"), (61, None)):
        e = _economy()
        ha, wa, a, *_ = _at(e, 0)
        hb, wb = _at(e, nb)[:2]
        _firm(e, ha, [wa], 55, vacancies=1)
        _firm(e, hb, [wb], 60, vacancies=1)
        e._reservation[a] = r
        rng_state = e._survival_rng.bit_generator.state
        e._search_rule(a)
        # two tickets <= beta 5, wages differ: no survival draw
        assert e._survival_rng.bit_generator.state == rng_state
        if best == "B":
            assert e.employer[a] == hb and e._hires[hb] == 1
        else:  # no vacancy pays 61; the local mean (57.5) is below 61, so no founding either
            assert e.employer[a] < 0 and e._hires[ha] == e._hires[hb] == 0
            assert e.firm_type[a] == NO_FIRM
    e = _economy()
    ha, wa, a, *_ = _at(e, 0)
    _firm(e, ha, [wa], 55, vacancies=1)
    e._reservation[a] = 55
    states = _states(e)
    e._search_rule(a)
    assert e.employer[a] == ha and e._hires[ha] == 1
    assert _states(e) == states


def test_reservation_decays():
    e = _economy()
    a = _at(e, 0)[0]
    e._reservation[a] = 50
    e._survival_month_start()
    assert e._reservation[a] == pytest.approx(45.0)
    e._survival_month_start()
    assert e._reservation[a] == pytest.approx(40.5)


def test_reservation_set_at_separation():
    e = _economy()
    h, w = _at(e, 0)[:2]
    _firm(e, h, [w], 57)
    e._final_pay(h, w)
    e._fire(h, w)
    assert e._reservation[w] == 57.0


def test_never_employed_reservation_falls_back():
    # Review Focus 4: the local mean posted wage, else the economy's, else <w>; never NaN
    e = _economy()
    nb = _neighbour(e)
    a = _at(e, 0)[0]
    assert math.isnan(e._reservation[a])
    h, w = _at(e, nb)[:2]
    _firm(e, h, [w], 60)  # no firm at node 0, no vacancy anywhere
    e._search_rule(a)
    assert e._reservation[a] == e._mean_posted() == 60.0
    e = _economy()
    a = _at(e, 0)[0]
    e._search_rule(a)  # no firm anywhere: <w>
    assert e._reservation[a] == e._two_avg_wage / 2 == 50.0
    e = _economy()
    a, h0, w0 = _at(e, 0)[:3]
    h1, w1 = _at(e, _neighbour(e))[:2]
    _firm(e, h0, [w0], 55)
    _firm(e, h1, [w1], 65)
    e._search_rule(a)  # a firm at its own node: the local mean
    assert e._reservation[a] == 55.0


def test_job_to_job_only_for_higher_wage():
    for offer, arrears, moves in ((50, False, False), (51, False, True), (50, True, True)):
        e = _economy(otj_search=1.0)
        h, w, f, x = _at(e, 0)[:4]
        _firm(e, h, [w], 50, vacancies=10)  # its own vacancies: never sampled
        _firm(e, f, [x], offer, vacancies=1)
        e._survival_month_start()  # phi 1: every agent searches at its first activation
        e._arrears[w] = arrears
        rng_state = e._survival_rng.bit_generator.state
        e._search_rule(w)
        # one ticket (own firm's ten excluded): no draw
        assert e._survival_rng.bit_generator.state == rng_state
        assert e.employer[w] == (f if moves else h)
        assert e._job_to_job == int(moves) and e._arrears_quits == int(moves and arrears)
        assert not e._arrears[w]  # cleared at the search
        if moves:
            assert e._payroll_paid[h] == {w}  # final pay before leaving
            assert e._hires[f] == 1 and not e._firm_owner[h]  # h dormant
            assert e._reservation[w] == 50.0


def test_arrears_never_samples_own_vacancy():
    e = _economy(otj_search=0.0)
    h, w = _at(e, 0)[:2]
    _firm(e, h, [w], 50, vacancies=3)
    e._survival_month_start()
    e._arrears[w] = True
    e._search_rule(w)
    assert e.employer[w] == h and not e._arrears[w] and e._arrears_quits == 0


def test_otj_search_only_at_first_activation_and_capitalist():
    e = _economy(otj_search=1.0)
    h, w, f, x = _at(e, 0)[:4]
    _firm(e, h, [w], 50)
    e._survival_month_start()
    e._search_rule(w)  # first activation: searched, nothing to take
    _firm(e, f, [x], 70, vacancies=1)
    e._search_rule(w)  # second activation, not in arrears: no search
    assert e.employer[w] == h


def test_tie_between_firms_drawn_from_survival_generator():
    e = _economy()
    ha, wa, hb, wb, a = _at(e, 0)[:5]
    _firm(e, ha, [wa], 55, vacancies=1)
    _firm(e, hb, [wb], 55, vacancies=1)
    e._reservation[a] = 50
    econ = e.rng.bit_generator.state
    surv = e._survival_rng.bit_generator.state
    e._search_rule(a)
    assert e.employer[a] in (ha, hb)
    assert e.rng.bit_generator.state == econ
    assert e._survival_rng.bit_generator.state != surv  # S11: one tie draw


def test_more_tickets_than_beta_are_sampled():
    e = _economy(search_sample=2)
    ha, wa, hb, wb, a = _at(e, 0)[:5]
    _firm(e, ha, [wa], 55, vacancies=2)
    _firm(e, hb, [wb], 56, vacancies=2)
    e._reservation[a] = 50
    econ = e.rng.bit_generator.state
    e._search_rule(a)
    assert e.employer[a] in (ha, hb)
    assert e.rng.bit_generator.state == econ


def test_hire_into_dormant_firm_slot_from_survival_generator():
    # S6: the payroll slot of a first hire into a dormant firm comes from the survival generator
    e = _economy()
    d, a = _at(e, 0)[:2]
    _firm(e, d, [], 55, vacancies=2)
    e._reservation[a] = 50
    econ = e.rng.bit_generator.state
    surv = e._survival_rng.bit_generator.state
    e._search_rule(a)
    assert e.employer[a] == d and e._firm_owner[d]
    assert e._payroll_slot[d] > e._activation_pos
    assert e.rng.bit_generator.state == econ
    assert e._survival_rng.bit_generator.state != surv


def _founding_case(price, reservation=40):
    e = _economy()
    nb = _neighbour(e)
    a, c, h1, w1 = _at(e, 0)[:4]
    h2, *staff = _at(e, nb)[:5]
    _firm(e, h1, [w1], 50)
    _firm(e, h2, staff, 60)  # local mean (50 + 4 x 60) / 5 = 58
    e.money[:] = 0
    e.money[c] = 200
    set_node_price(e, 0, (price,))
    e._reservation[a] = reservation
    e._search_rule(a)
    return e, a, c


def test_founder_posts_what_its_first_hire_asks():
    # R3: the seeker's reservation wage 40 is below the local mean 58: the founder offers 40
    e, a, c = _founding_case(60)  # 60 x 1 unit >= 40, 200 > 40, 40 >= 40
    assert e.firm_type[c] == CAPITALIST and e._founded_month[c] == e.month
    assert e._posted(c) == 40 and e.employer[a] == c
    assert e.wage_index[c] == pytest.approx(40 / 50)
    assert e._foundings == 1
    e, a, c = _founding_case(39)  # 39 < 40: a hire does not pay
    assert e.firm_type[c] == NO_FIRM and e.employer[a] < 0


def test_founding_wage_rounds_the_ask_up():
    e, a, c = _founding_case(60, reservation=45.2)
    assert e.employer[a] == c and e._posted(c) == 46


def test_founding_wage_at_most_the_local_mean():
    # an ask of 57.4 rounds up to 58, the local mean; an ask of 58.3 is above what a founder
    # offers (the local mean 58), so it does not found
    e, a, c = _founding_case(60, reservation=57.4)
    assert e.employer[a] == c and e._posted(c) == 58
    e, a, c = _founding_case(60, reservation=58.3)
    assert e.firm_type[c] == NO_FIRM and e.employer[a] < 0


def _may_found_at(prices, units):
    e = _economy()
    c = _at(e, 0)[1]
    e.money[c] = 200
    set_node_price(e, 0, prices, units)
    return e._may_found(c, 58, 40)


def test_founding_reads_p_hat_and_the_share_of_one_worker():
    # R2: last month's price 100 is a peak; p_hat (10 + 100) / 2 = 55 does not pay 58
    assert not _may_found_at((10, 100), 0)
    assert _may_found_at((100, 20), 0)  # p_hat 60 >= 58 (last month 20)
    # R1 at m = 1: S = 60 x 10, the new firm's one unit earns 600 / 11 = 54.5 < 58; at a node
    # of 100 units 6000 / 101 = 59.4 >= 58
    assert not _may_found_at((60,), 10)
    assert _may_found_at((60,), 100)


def test_fallback_needs_founders_wage_in_own_money():
    # ruling S7: own money net of household debt above w_f (the local mean 58, which the
    # seeker's ask 58 equals)
    e = _economy()
    nb = _neighbour(e)
    a, c, h1, w1 = _at(e, 0)[:4]
    h2, *staff = _at(e, nb)[:5]
    _firm(e, h1, [w1], 50)
    _firm(e, h2, staff, 60)
    e.money[:] = 0
    e.money[c] = 58
    set_node_price(e, 0, (60,))
    e._reservation[a] = 58
    e._search_rule(a)
    assert e.firm_type[c] == NO_FIRM and e.employer[a] < 0


def test_fallback_excludes_capitalist_heads():
    e = _economy()
    a, d = _at(e, 0)[:2]
    _firm(e, d, [], 55)  # dormant, no vacancy
    e.money[:] = 0
    e.money[d] = 10_000  # would be drawn by H1 today
    e._reservation[a] = 40
    e._search_rule(a)
    assert e.employer[a] < 0 and not e._firm_owner[d]


def test_first_months_found_without_price():
    # Review Focus 1: no node has cleared, so the n_MR test is skipped and firms are founded
    e = _economy()
    assert not e._price_known.any()
    r = e.step_month()
    assert (e.firm_type == CAPITALIST).any() and r.survival.foundings > 0


def test_unemployed_dormant_head_does_not_search():
    e = _economy()
    d, h, w = _at(e, 0)[:3]
    _firm(e, d, [], 55)
    _firm(e, h, [w], 70, vacancies=2)
    e._reservation[d] = 40
    states = _states(e)
    e._search_rule(d)
    assert e.employer[d] < 0 and _states(e) == states


def test_identities_and_moves_under_search():
    e = _economy(record_survival=True, otj_search=0.3)
    hires = moves = 0
    for _ in range(12):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert (e.money >= 0).all()
        assert e.capital_identity_gap() == 0
        assert (e.firm_cash >= 0).all()
        hires += int(r.survival.hires.sum())
        moves += r.survival.job_to_job
        s = r.survival
        seekers = (e.employer < 0) & (e.firm_type == NO_FIRM)
        assert s.searching_unemployed == int(seekers.sum())
    assert hires > 0 and moves > 0


def test_founding_index_reproduces_posted_wage():
    # M1: the stored index is w_f / average_wage with w_f the posted (integer) founding wage,
    # here the seeker's ask 56.2 rounded up (the local mean (50 + 2 x 60) / 3 = 56.67 rounds to
    # 57 too), not a whole coin
    e = _economy()
    nb = _neighbour(e)
    a, c, h1, w1 = _at(e, 0)[:4]
    h2, *staff = _at(e, nb)[:3]
    _firm(e, h1, [w1], 50)
    _firm(e, h2, staff, 60)
    e.money[:] = 0
    e.money[c] = 200
    set_node_price(e, 0, (70,))
    e._reservation[a] = 56.2
    e._search_rule(a)
    assert e.firm_type[c] == CAPITALIST and e.employer[a] == c
    w_f = e._posted(c)
    assert w_f == 57
    assert e.wage_index[c] == w_f / e.config.average_wage
    assert e._index_at_found[c] == w_f / e.config.average_wage


def test_short_final_pay_on_move_is_recorded_as_arrears():
    # M2: a mover paid short by the firm it leaves is counted in the month's record, though
    # its arrears flag clears at the move
    e = _economy(otj_search=1.0, record_survival=True)
    h, w, f, x = _at(e, 0)[:4]
    _firm(e, h, [w], 50)
    _firm(e, f, [x], 60, vacancies=1)
    e.money[h] = 20  # short of the final pay
    e.firm_line[h] = 0
    e._survival_month_start()
    e._search_rule(w)
    assert e.employer[w] == f and not e._arrears[w]
    assert e._survival_record().arrears[w]


def test_zero_last_wage_means_no_history():
    # M4: a new co-op's member leaves with last share 0: no wage history, so its reservation
    # wage is set at its first search by the fallback chain
    e = _economy()
    c, m1, m2, h, w = _at(e, 0)[:5]
    e.firm_type[c] = COOPERATIVE
    e._hire(c, m1)
    e._hire(c, m2)
    e._coop_last_share[c] = 0
    e._fire(c, m1)
    assert math.isnan(e._reservation[m1])
    _firm(e, h, [w], 55)
    e._search_rule(m1)
    assert e._reservation[m1] == 55.0


def _paid_counts(e):
    """Wrap `_pay_wage` to count the wage payments each worker gets."""
    counts = {}
    pay = e._pay_wage

    def counting(head, worker, w):
        counts[worker] = counts.get(worker, 0) + 1
        pay(head, worker, w)
    e._pay_wage = counting
    return counts


def test_fired_then_rehired_is_paid_once_a_month():
    # M5: final pay at a firing, then a vacancy hire by a firm whose payday comes later: one
    # month's wage, not two; the new firm owes it nothing this month
    e = _economy()
    h, w, f, x = _at(e, 0)[:4]
    _firm(e, h, [w], 50)
    _firm(e, f, [x], 60, vacancies=1)
    counts = _paid_counts(e)
    e._final_pay(h, w)
    e._fire(h, w)
    e._reservation[w] = 50
    e._search_rule(w)
    assert e.employer[w] == f
    assert w in e._payroll_paid[f]
    e.money[f] = 0
    e.firm_line[f] = 0
    e._pay_staff(f)  # f's payday, short: x in arrears, w not
    assert counts[w] == 1 and e._agent_wage_income[w] == 50
    assert e._arrears[x] and not e._arrears[w]
    # F1's D(n): w counts as paid
    assert e._affordable_staff(f, 0, 1) == e._affordable_staff(f, 0, sum(
        s in e._payroll_paid[f] for s in e._staff[f]))


def test_job_to_job_mover_is_paid_once_a_month():
    # M5: a move after the old payday (final pay skipped) and a move before it (final pay)
    # both give one wage this month
    for old_payday_first in (True, False):
        e = _economy(otj_search=1.0)
        h, w, f, x = _at(e, 0)[:4]
        _firm(e, h, [w], 50)
        _firm(e, f, [x], 60, vacancies=1)
        counts = _paid_counts(e)
        e._survival_month_start()
        if old_payday_first:
            e._pay_staff(h)
        e._search_rule(w)
        assert e.employer[w] == f
        e._pay_staff(f)
        assert counts[w] == 1 and e._agent_wage_income[w] == 50


def test_paid_mask_resets_each_month():
    e = _economy()
    h, w = _at(e, 0)[:2]
    _firm(e, h, [w], 50)
    e._pay_staff(h)
    assert e._paid_month[w]
    e._draw_payroll_slots()
    assert not e._paid_month.any()


def test_one_wage_per_worker_per_month_in_a_run():
    e = _economy(otj_search=0.3)
    for _ in range(6):
        counts = _paid_counts(e)
        e.step_month()
        assert max(counts.values()) == 1
        del e._pay_wage
