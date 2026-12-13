"""Monthly payroll (causal-credit spec 4.1, switch `monthly_payroll`)."""

import numpy as np
import pytest

from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.record import SPENDING
from econostockes.system import CAPITALIST, COOPERATIVE, STATE, SystemConfig


def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money)


def firm(e, head, staff, firm_type=CAPITALIST):
    for w in staff:
        e._hire(head, w)
    e.firm_type[head] = firm_type  # `_hire` keeps the type set at founding


def log_payments(e):
    """Wrap `_pay_wage` so every payment is logged as (month, activation position, head,
    worker)."""
    log = []
    pay = e._pay_wage

    def logged(head, worker, w):
        log.append((e.month, e._activation_pos, head, worker))
        pay(head, worker, w)

    e._pay_wage = logged
    return log


@pytest.mark.parametrize("on", [True, False])
def test_never_activated_employer_still_pays_once(monkeypatch, on):
    e = economy(monthly_payroll=on)
    firm(e, 0, [1, 2])
    e.money[0] = 1_000
    monkeypatch.setattr(e, "_activate", lambda a: None)
    rec = e.step_month()
    paid = rec.agent_wage_income[[1, 2]]
    if on:
        assert ((paid >= 10) & (paid <= 90)).all()
        assert rec.agent_wages_paid[0] == paid.sum()
    else:
        assert (paid == 0).all() and rec.agent_wages_paid[0] == 0


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("weights", [(1.0, 0.0, 0.0), (0.8, 0.15, 0.05)])
def test_each_employee_paid_at_most_once_per_employer_a_month(seed, weights):
    # Paid once a month: run over several seeds and with state firms, so a re-founded firm or a rehired
    # worker within the month is met often.
    system = SystemConfig(firm_type_weights=weights)
    e = economy(n=200, k=4, seed=seed, system=system, monthly_payroll=True)
    log = log_payments(e)
    run(e, 12)
    keys = [(m, h, w) for m, _, h, w in log]
    assert len(keys) > 300  # not vacuous: hundreds of payments
    assert len(set(keys)) == len(keys)


def test_state_firm_paid_at_its_slot(monkeypatch):
    e = economy(system=SystemConfig(firm_type_weights=(0, 0, 1)), monthly_payroll=True)
    wage = e._state_wage
    firm(e, 0, [1, 2], STATE)
    e.firm_cash[0] = 3 * wage
    monkeypatch.setattr(e, "_activate", lambda a: None)
    log = log_payments(e)
    rec = e.step_month()
    assert sorted(w for _, _, _, w in log) == [0, 1, 2]
    assert (rec.agent_wage_income[[0, 1, 2]] == wage).all()
    assert rec.agent_wages_paid[0] == 3 * wage


def test_founding_slot_is_later_in_the_month():
    e = economy(monthly_payroll=True)
    n = e.config.n_agents
    for t in (0, 50, n - 2):
        e._activation_pos = t
        slots = []
        for _ in range(300):
            e._assign_founding_slot(7)
            slots.append(int(e._payroll_slot[7]))
        assert min(slots) >= t + 1 and max(slots) <= n - 1
    e._activation_pos = n - 1
    e._assign_founding_slot(7)
    assert e._payroll_slot[7] == n


def _found(e, head, workers):
    for w in workers:
        e._hire(head, w)
    e.firm_type[head] = CAPITALIST
    e._assign_founding_slot(head)
    return int(e._payroll_slot[head])


def test_refounded_firm_pays_new_staff_once(monkeypatch):
    # Review Focus 1 (paid once a month): founded and paid at its slot, the last worker fired, founded again
    # later with a new worker and the old worker rehired. The new worker is paid once, at the
    # new slot; the old worker is not paid again, and the old bucket entry pays nothing.
    e = economy(monthly_payroll=True)
    e.money[0] = 1_000
    state = {}

    def script(a):
        t = e._activation_pos
        if t == 0:
            state["s1"] = _found(e, 0, [1])
        elif "s2" not in state and t > state["s1"] and t < e.config.n_agents - 2:
            e._fire(0, 1)
            state["s2"] = _found(e, 0, [2, 1])
            state["t2"] = t

    monkeypatch.setattr(e, "_activate", script)
    log = log_payments(e)
    rec = e.step_month()
    assert "s2" in state, "the first slot fell too late in the month for this seed"
    assert [(p, w) for _, p, _, w in log] == [(state["s1"], 1), (state["s2"], 2)]
    assert state["s2"] > state["t2"]
    assert rec.agent_wages_paid[0] == rec.agent_wage_income[[1, 2]].sum()


def test_refounded_firm_in_the_same_bucket_pays_once(monkeypatch):
    # Paid once a month: a firm ended and founded again before its slot can draw the same slot, so the head
    # is in that bucket twice; its staff is still paid once.
    e = economy(monthly_payroll=True)
    e.money[0] = 1_000
    state = {}

    def script(a):
        if e._activation_pos != 0:
            return
        s = _found(e, 0, [1])
        e._fire(0, 1)
        e._hire(0, 2)
        e.firm_type[0] = CAPITALIST
        for _ in range(10_000):
            e._assign_founding_slot(0)
            if e._payroll_slot[0] == s:
                break
        assert e._payroll_slot[0] == s
        assert e._payroll_due[s].count(0) == 2
        state["s"] = s

    monkeypatch.setattr(e, "_activate", script)
    log = log_payments(e)
    e.step_month()
    assert [(p, w) for _, p, _, w in log] == [(state["s"], 2)]


def test_wright_mode_payroll_conserves_money():
    e = economy(revenue_rule="wright", monthly_payroll=True)
    for rec in run(e, 6):
        assert rec.total_money == 200 * 100
        assert e.total_money() == 200 * 100
    assert (e.money >= 0).all()


def test_worker_fired_before_payday_gets_final_pay_once(monkeypatch):
    # Final pay: worker 1 is fired by F1 before the firm's slot; it is paid at the
    # firing, and at the slot only worker 2 is paid.
    e = economy(monthly_payroll=True)
    firm(e, 0, [1, 2])
    e.money[0] = 1_000
    state = {}

    def script(a):
        t = e._activation_pos
        if t == 0:
            state["slot"] = int(e._payroll_slot[0])
            assert state["slot"] > 0, "slot 0 leaves no activation before payday for this seed"
            e.money[0] = 50  # floor(2 * 50 / 100) = 1 affordable: F1 fires one of two
            e._firing_rule(0)
            state["fired"] = 1 if e.employer[1] < 0 else 2
            state["kept"] = 3 - state["fired"]
            e.money[0] = 1_000

    monkeypatch.setattr(e, "_activate", script)
    log = log_payments(e)
    rec = e.step_month()
    assert [(p, w) for _, p, _, w in log] == [(0, state["fired"]), (state["slot"], state["kept"])]
    assert 0 <= rec.agent_wage_income[state["fired"]] <= 50
    assert 10 <= rec.agent_wage_income[state["kept"]] <= 90


def test_worker_fired_after_payday_gets_no_final_pay(monkeypatch):
    # Already paid at the slot: a later firing pays nothing more.
    e = economy(monthly_payroll=True)
    firm(e, 0, [1, 2])
    e.money[0] = 1_000
    state = {}

    def script(a):
        if e._activation_pos == e.config.n_agents - 1:
            e.money[0] = 50
            e._firing_rule(0)
            state["done"] = True

    monkeypatch.setattr(e, "_activate", script)
    log = log_payments(e)
    e.step_month()
    assert state.get("done")
    assert sorted(w for _, _, _, w in log) == [1, 2]
    # the slot was before the last activation unless it drew N - 1; then both were paid there
    assert all(p <= e.config.n_agents - 1 for _, p, _, _ in log)


def test_final_pay_needs_the_switch():
    e = economy(monthly_payroll=False)
    firm(e, 0, [1, 2])
    e.money[0] = 50
    log = log_payments(e)
    e._firing_rule(0)
    assert log == [] and len(e._staff[0]) == 1


def test_worker_hired_after_payday_then_fired_gets_final_pay(monkeypatch):
    # Worker 2 is hired after the firm's payday and fired in the
    # same month; it is paid at the firing. Worker 1, paid at the slot, is not paid again.
    e = economy(monthly_payroll=True)
    firm(e, 0, [1])
    e.money[0] = 1_000
    state = {}

    def script(a):
        t = e._activation_pos
        if t == 0:
            state["slot"] = int(e._payroll_slot[0])
        elif "fired_at" not in state and t > state["slot"]:
            e._hire(0, 2)
            e.money[0] = 40  # floor(2 * 40 / 100) = 0 affordable: F1 fires both
            e._firing_rule(0)
            assert not e._staff[0]
            state["fired_at"] = t

    monkeypatch.setattr(e, "_activate", script)
    log = log_payments(e)
    rec = e.step_month()
    assert "fired_at" in state, "the slot fell at the month end for this seed"
    assert [(p, w) for _, p, _, w in log] == [(state["slot"], 1), (state["fired_at"], 2)]
    assert 0 <= rec.agent_wage_income[2] <= 40


# ----- owner_keeps_payroll (spec 4.2) -------------------------------------------------------


def test_owner_keeps_payroll_caps_spending():
    e = economy(owner_keeps_payroll=True)  # <w> = 50, so _two_avg_wage = 100
    firm(e, 0, [1, 2])
    e.money[0] = 120
    assert e._spend_cap(0) == 20
    e.money[0] = 80
    assert e._spend_cap(0) == 0
    e.money[1] = 77
    assert e._spend_cap(1) == 77  # a worker
    firm(e, 5, [6, 7], COOPERATIVE)
    e.money[5] = 120
    assert e._spend_cap(5) == 120
    firm(e, 10, [11, 12], STATE)
    e.money[10] = 120
    assert e._spend_cap(10) == 120
    off = economy()
    firm(off, 0, [1, 2])
    off.money[0] = 120
    assert off._spend_cap(0) == 120


def test_cap_follows_the_mean_wage_index():
    e = economy(owner_keeps_payroll=True)
    firm(e, 0, [1, 2])
    e._two_avg_wage = 120
    e.money[0] = 200
    assert e._spend_cap(0) == 80


def test_e1_uses_the_cap(monkeypatch):
    # Clearing resets `_spent`, so the month is observed through revenue and SPENDING flows.
    e = economy()
    monkeypatch.setattr(e, "_spend_cap", lambda b: 0)
    rec = e.step_month()
    assert rec.revenue == 0
    assert rec.flows[SPENDING].sum() == 0
