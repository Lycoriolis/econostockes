import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig
from econostockes.system import SystemConfig, SYSTEMS, STATE, NO_FIRM

STATE_SYS = SYSTEMS["state"]

def economy(system=STATE_SYS, k=4, n=400, seed=0, policy=None, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng,
                   policy, system=system)

def test_money_is_conserved_and_never_negative():
    e = economy(mobility=0.3)
    for rec in run(e, 36):
        assert rec.total_money == 40_000
    assert (e.money >= 0).all() and (e.firm_cash >= 0).all() and e.treasury >= 0

@pytest.mark.slow
def test_state_firms_form_and_pay_a_fixed_wage():
    # The brief checked the last month's wage income: `(paid <= wage).all()` and
    # `np.median(paid) % wage == 0`. Wage income sums all payments of the month, and a state
    # firm's head is activated a Poisson number of times, so a worker paid twice has 110 > 55
    # and a short payment shifts the median; both fail with a correct implementation. This
    # checks every single payment instead: the state wage, or a short firm's last coins.
    e = economy(n=1000)
    wage = round(1.1 * 50)
    payments = []
    pay = e._pay_wage
    def spy(head, worker, w):
        pay(head, worker, w)
        payments.append((int(e.firm_type[head]), w, int(e.firm_cash[head])))
    e._pay_wage = spy
    run(e, 24)
    heads = [a for a in range(1000) if e.firm_type[a] == STATE]
    assert len(heads) > 5
    assert payments and all(t == STATE for t, _, _ in payments)
    assert all(w == wage or (0 <= w < wage and cash == 0) for _, w, cash in payments)
    assert sum(w == wage for _, w, _ in payments) > len(payments) / 4

@pytest.mark.slow
def test_managers_are_not_chosen_by_wealth():
    e = economy(n=1000, seed=5)
    run(e, 24)
    heads = [a for a in range(1000) if e.firm_type[a] == STATE]
    assert np.mean(e.money[heads]) < 3 * np.mean(e.money)

# ----- hand-built state firms -------------------------------------------------------------

def small_state(system=STATE_SYS, policy=None, staff=(1, 2)):
    """A state firm headed by 0 with the given staff, 10 agents of 100 coins, one market."""
    e = economy(system, k=1, n=10, policy=policy)
    e.firm_type[0] = STATE
    for w in staff:
        e._hire(0, w)
    return e

class _FixedRng:
    """Stands in for the generator: `random()` returns `value` and counts the calls."""

    def __init__(self, value):
        self.value, self.calls = value, 0

    def random(self):
        self.calls += 1
        return self.value

def test_state_wage_is_paid_from_firm_cash_without_a_draw():
    e = small_state()
    e.firm_cash[0] = 200
    e.rng = None                   # any random draw would fail
    e._wage_payment_rule(0)
    # the manager (0) is paid the state wage too, first, then the staff
    assert e.money[[0, 1, 2]].tolist() == [155, 155, 155]
    assert e.firm_cash[0] == 35 and e.total_money() == 1200
    assert e._agent_wages_paid[0] == 165 and e._wage_bill == 165
    assert e._agent_wage_income[[0, 1, 2]].tolist() == [55, 55, 55]

def test_a_short_firm_is_bailed_out_once_a_month_up_to_the_treasury():
    e = small_state(staff=(1, 2, 3))
    e.firm_cash[0] = 60            # pays the manager's 55, then is short by 50
    e.treasury = 70
    e.rng = _FixedRng(0.5)         # below bailout_prob 0.95: bailed out
    e._wage_payment_rule(0)
    # second wage: 50 from the treasury; third: the treasury's last 20; fourth: nothing left
    assert e.rng.calls == 1
    assert e.money[[0, 1, 2, 3]].tolist() == [155, 155, 120, 100]
    assert e.treasury == 0 and e.firm_cash[0] == 0 and e._bailouts == 70
    assert e.total_money() == 1000 + 60 + 70
    assert e.employees_of(0) == [1, 2, 3]   # bailed out: no firing
    e.firm_cash[0] = 0
    e._wage_payment_rule(0)        # short again this month: no new draw
    assert e.rng.calls == 1

def test_a_failed_bailout_pays_what_is_left_and_fires_down_to_the_cash():
    e = small_state(SystemConfig(firm_type_weights=(0, 0, 1), excess_employment=0.0),
                    staff=(1, 2, 3))
    e.firm_cash[0] = 120
    e.treasury = 1000
    total = e.total_money()
    calls = []
    class Rng:
        def random(self):
            calls.append("random")
            return 0.99            # above 0.95: no bailout
        def choice(self, n, size, replace):
            calls.append(("choice", n, size))
            return np.arange(size)
    e.rng = Rng()
    e._wage_payment_rule(0)
    # manager 55, then 55, 10 and 0; cash 0 afterwards, so no staff remain
    assert e.money[[0, 1, 2, 3]].tolist() == [155, 155, 110, 100]
    assert e._bailouts == 0 and e.treasury == 1000
    assert calls == ["random", ("choice", 3, 3)]
    assert e.employees_of(0) == [] and e.firm_type[0] == NO_FIRM
    assert e.total_money() == total

def test_firing_keeps_the_overstaffed_number():
    e = small_state(staff=(1, 2, 3, 4, 5, 6, 7))   # 8 paid with the manager; excess 0.2
    e.firm_cash[0] = 8 * 55 + 4 * 55 - 1           # after wages: 219, floor(219/55) = 3
    e.rng = _FixedRng(0.99)        # no bailout ...
    e._wage_payment_rule(0)
    assert e.firm_cash[0] == 219 and e.rng.calls == 0   # ... and never short, so no draw
    assert len(e.employees_of(0)) == 7                  # no failed draw: no firing
    e.firm_cash[0] = 8 * 55 + 5 * 55   # never short; after wages floor(275 / 55) = 5
    e.rng = np.random.default_rng(0)
    e._bailout[0] = -1             # the month's draw already failed (earlier activation)
    e._wage_payment_rule(0)
    # floor(1.2 * 5) = 6 people, the manager one of them: 5 staff, one more than the cash pays
    assert len(e.employees_of(0)) == 5
    assert e.firm_cash[0] == 275

def test_state_hiring_rule_allows_excess_employment():
    e = small_state(staff=(1, 2, 3, 4, 5))   # 6 paid with the manager
    e.state_revenue_last[0] = 6 * 55         # last month's revenue: cap floor(1.2 * 6) = 7 people
    assert e._state_may_hire(0)              # 5 staff + 1 + manager = 7
    e._hire(0, 6)
    assert not e._state_may_hire(0)
    lean = small_state(SystemConfig(firm_type_weights=(0, 0, 1), excess_employment=0.0),
                       staff=(1, 2, 3, 4, 5))
    lean.state_revenue_last[0] = 6 * 55
    assert not lean._state_may_hire(0)
    rich = small_state(staff=(1, 2, 3, 4, 5))
    rich.firm_cash[0] = 100 * 55             # cash alone no longer lets a firm hire
    assert not rich._state_may_hire(0)

def test_joining_a_state_firm_needs_last_months_revenue_not_head_money():
    e = small_state(staff=(1,))
    e.money[0] = 0
    e.firm_cash[0] = 3 * 55        # head weight 0 + 165 (it is drawn by its cash) ...
    e.state_revenue_last[0] = 3 * 55   # ... cap floor(1.2 * 3) = 3 people >= 3
    class Rng:
        def integers(self, total):
            return 0               # the first coin: the state head, agent 0
    e.rng = Rng()
    e._hiring_rule(3)
    assert e.employer[3] == 0

def test_founding_draws_a_uniform_manager_with_no_cash_condition():
    e = economy(k=1, n=10)
    e.money[:] = 0
    e.money[5] = 1000              # the wealth-weighted draw picks 5, who passes the cash test
    calls = []
    class Rng:
        def integers(self, total):
            calls.append(("integers", int(total)))
            return 999 if len(calls) == 1 else 2   # 3rd candidate of [0, 1, 2, 4, ...]
        def random(self):
            calls.append("random")
            return 0.5             # type STATE
    e.rng = Rng()
    e._hiring_rule(3)
    # candidates for manager: no employer and no staff, a (3) excluded: [0,1,2,4,5,...,9]
    assert calls == [("integers", 1000), "random", ("integers", 9)]
    assert e.employer[3] == 2 and e.firm_type[2] == STATE and e.firm_type[5] == NO_FIRM
    assert e.money[2] == 0         # the manager had no money at all

def test_revenue_goes_to_firm_cash_untaxed_or_to_the_treasury():
    e = small_state(policy=PolicyConfig(income_tax_rate=0.5))
    e._production_rule(1)          # 3 producers with the manager, 0.8 each: carry only
    e._production_rule(0)          # the manager produces
    e._production_rule(1)          # 2.4 units over three activations: 2 whole units
    assert e.goods == {0: 2}
    e._spent[0] = 30
    e._spenders[0] = {9: 30}
    e.money[9] -= 30
    e._clear_markets()
    assert e.firm_cash[0] == 30 and e.money[0] == 100 and e.treasury == 0
    assert e._state_revenue[0] == 30
    ended = small_state()
    ended._production_rule(1); ended._production_rule(1)
    ended._fire(0, 1); ended._fire(0, 2)
    ended._spent[0] = 40
    ended._spenders[0] = {9: 40}
    ended.money[9] -= 40
    ended._clear_markets()
    assert ended.treasury == 40 and ended.money[0] == 100 and ended.firm_cash.sum() == 0

def test_wage_tax_applies_to_state_wages():
    e = small_state(policy=PolicyConfig(income_tax_rate=0.2))
    e.firm_cash[0] = 165
    e._wage_payment_rule(0)
    assert e.money[[0, 1, 2]].tolist() == [144, 144, 144] and e.treasury == 33
    assert e._taxes[0, 0] == 33 and e.total_money() == 1165

def test_payout_sends_part_of_the_surplus_to_the_treasury():
    e = small_state()
    e.firm_cash[0] = 500
    e._state_revenue[0] = 300
    e._state_wages[0] = 100
    e._state_month_end()
    assert e.treasury == 160 and e.firm_cash[0] == 340   # floor(0.8 * 200)
    e._state_revenue[0] = 100
    e._state_wages[0] = 110
    e._state_month_end()            # deficit: nothing paid
    assert e.treasury == 160 and e.firm_cash[0] == 340

@pytest.mark.slow
def test_welfare_leaves_exactly_the_reserve_target():
    # Target: state_reserve_share (5%) of the money stock; welfare pays out only the excess,
    # in equal whole shares to all 1000, so at most 999 coins stay above it.
    e = economy(n=1000)
    seen = []
    step = e._welfare_step
    def spy():
        before, target = e.treasury, e._reserve_target()
        step()
        seen.append((before, target, e.treasury))
    e._welfare_step = spy
    recs = run(e, 24)
    assert all(r.total_money == 100_000 for r in recs)
    assert len(seen) == 24
    for before, target, after in seen:
        if before <= target:
            assert after == before
        else:
            assert target <= after < target + 1000
    assert any(before > target for before, target, _ in seen)    # some welfare is paid
    assert any(target > 0 for _, target, _ in seen)

def test_reserve_target_is_a_share_of_the_money_stock():
    e = small_state(SystemConfig(firm_type_weights=(0, 0, 1), state_reserve_share=0.25))
    e.treasury = 1005              # 1000 of agents' money + 1005 = 2005 coins in all
    assert e.total_money() == 2005 and e._reserve_target() == 501   # floor(0.25 * 2005)
    e._welfare_step()              # 504 over 10 agents: 50 each, 4 left over
    assert e._agent_welfare.tolist() == [50] * 10 and e.treasury == 505
    no_state = economy(SYSTEMS["cooperative"], k=1, n=10)
    assert no_state._reserve_target() == 0

def test_state_manager_produces_and_is_paid():
    e = economy(n=1000)
    run(e, 12)
    heads = np.flatnonzero(e.firm_type == STATE)
    rec = e.step_month()
    assert rec.agent_wage_income[heads].sum() > 0
    h = int(heads[0])
    made = lambda: e.goods.get(h, 0) + float(e.firm_carry[h])
    before = made()
    e._production_rule(h)
    n = len(e.employees_of(h)) + 1  # the manager is a producer
    assert made() - before == pytest.approx(0.8 * n / n)

def test_ending_a_state_firm_sends_its_cash_to_the_treasury():
    e = small_state(staff=(1,))
    e.firm_cash[0] = 30
    e.firm_carry[0] = 0.5
    e._fire(0, 1)
    assert e.firm_cash[0] == 0 and e.firm_carry[0] == 0 and e.treasury == 30
    assert e.firm_type[0] == NO_FIRM

def test_no_state_rule_draws_without_state_firms():
    # With co-ops only, the state steps never run: the co-op run must not touch the bailout
    # bookkeeping or the state month end.
    e = economy(SYSTEMS["cooperative"])
    called = []
    e._state_month_end = lambda: called.append(1)
    recs = run(e, 6)
    assert called == [] and all(r.bailouts == 0 for r in recs)

def test_a_state_wage_below_one_coin_is_rejected():
    with pytest.raises(ValueError, match="state_wage_premium"):
        economy(SystemConfig(firm_type_weights=(0, 0, 1), state_wage_premium=0.0),
                wage_min=0, wage_max=1)       # round(1.0 * 0.5) == 0
    economy(SystemConfig(state_wage_premium=0.0), wage_min=0, wage_max=1)   # no state firms

def test_a_bailout_that_pays_nothing_counts_as_refused():
    e = small_state(SystemConfig(firm_type_weights=(0, 0, 1), bailout_prob=1.0), staff=(1, 2, 3))
    e.firm_cash[0] = 60            # pays 55, then 5, then 0
    assert e.treasury == 0
    total = e.total_money()
    e.rng = np.random.default_rng(0)
    e._wage_payment_rule(0)
    assert e.money[[0, 1, 2, 3]].tolist() == [155, 105, 100, 100] and e._bailouts == 0
    # the draw succeeded but the treasury had nothing: refused, so it fires to its cash (0)
    assert e.employees_of(0) == [] and e.firm_type[0] == NO_FIRM
    assert e.total_money() == total

def test_a_partial_bailout_still_counts_as_a_bailout():
    e = small_state(SystemConfig(firm_type_weights=(0, 0, 1), bailout_prob=1.0), staff=(1, 2, 3))
    e.firm_cash[0] = 60
    e.treasury = 10                # tops up 10 of the 50 short at the second wage
    e.rng = np.random.default_rng(0)
    e._wage_payment_rule(0)
    assert e.money[[0, 1, 2, 3]].tolist() == [155, 115, 100, 100] and e._bailouts == 10
    assert e.employees_of(0) == [1, 2, 3]   # bailed out (partly): no firing

def test_state_surplus_reaches_the_treasury_and_welfare_pays_the_excess_over_the_reserve():
    e = small_state()
    e.firm_cash[0] = 400
    e._state_revenue[0] = 333
    e._state_wages[0] = 100
    e._state_month_end()
    payout = (4 * (333 - 100)) // 5           # floor(0.8 * 233) = 186
    assert payout == 186
    assert e.treasury == payout and e.firm_cash[0] == 400 - payout
    assert e.total_money() == 1000 + 400
    # reserve = floor(0.05 * 1400) = 70, so 186 - 70 = 116 goes out, 11 coins to each of 10 agents
    assert e._reserve_target() == 70
    e._welfare_step()
    assert e.treasury == 76
    assert e._agent_welfare.tolist() == [11] * 10 and int(e._welfare.sum()) == 110
    assert e.total_money() == 1000 + 400

def test_welfare_pays_nothing_while_the_treasury_is_within_the_reserve():
    e = small_state()
    e.treasury = 50                           # reserve floor(0.05 * 1050) = 52
    e._welfare_step()
    assert e.treasury == 50 and int(e._welfare.sum()) == 0

def test_a_firm_without_surplus_pays_nothing_to_the_treasury():
    e = small_state()
    e.firm_cash[0] = 400
    e._state_revenue[0] = 100
    e._state_wages[0] = 100
    e._state_month_end()
    assert e.treasury == 0 and e.firm_cash[0] == 400

def test_an_ended_state_firm_leaves_no_revenue_for_a_refounded_firm_of_the_same_head():
    e = small_state(staff=(1,))
    e._state_revenue[0] = 500                 # earned before the firm ended this month
    e._fire(0, 1)
    assert e.firm_type[0] == NO_FIRM and e._state_revenue[0] == 0
    e.firm_type[0] = STATE                    # the head re-founds a state firm in the same month
    e._hire(0, 2)
    e.firm_cash[0] = 400
    e._state_month_end()
    assert e.treasury == 0 and e.firm_cash[0] == 400


# ----- calibration: reserve as a share of money, hiring on last month's revenue -------------

def test_reserve_target_is_a_share_of_money():
    e = economy(SystemConfig(firm_type_weights=(0, 0, 1), state_reserve_share=0.05))
    assert e._reserve_target() == 2_000          # 5% of 40,000
    e2 = economy(SystemConfig(firm_type_weights=(0, 0, 1), state_reserve_share=0.0))
    assert e2._reserve_target() == 0

def test_welfare_is_paid_in_a_state_economy():
    e = economy(n=1000)
    recs = run(e, 48)[24:]
    assert sum(int(r.welfare.sum()) for r in recs) > 0
    assert all(r.treasury <= 0.05 * r.total_money + 1000 for r in recs)

def test_state_hiring_follows_last_months_revenue():
    e = economy(n=200, k=1)
    run(e, 3)
    head = next(a for a in range(200) if e.firm_type[a] == STATE and e.employees_of(a))
    e.state_revenue_last[head] = 0
    assert not e._state_may_hire(head)
    e.state_revenue_last[head] = 10 * round(1.1 * 50) * 100
    assert e._state_may_hire(head)

def test_last_months_revenue_is_kept_and_reset_when_the_firm_ends():
    e = small_state(staff=(1,))
    e._state_revenue[0] = 300
    e.state_revenue_last[0] = 300
    e._fire(0, 1)                               # last staff goes: the firm ends
    assert e.state_revenue_last[0] == 0 and e.firm_type[0] != STATE

def test_state_hiring_limit_at_the_boundary():
    # n people including the manager may add one iff n + 1 <= floor((1 + x) * revenue / wage).
    wage = 55
    for x, revenue_in_wages, allowed in ((0.0, 5, 5), (0.4, 5, 7), (0.4, 6, 8)):
        system = SystemConfig(firm_type_weights=(0, 0, 1), excess_employment=x)
        for n in range(1, 10):
            e = small_state(system, staff=tuple(range(1, n)))   # n people with the manager
            e.state_revenue_last[0] = revenue_in_wages * wage
            assert e._state_may_hire(0) == (n + 1 <= allowed), (x, revenue_in_wages, n)

def test_last_months_revenue_is_this_months_clearing_revenue():
    # state_revenue_last after a month must equal what each state firm received at that
    # month's clearing; the snapshot is taken right after clearing, before the month-end copy.
    e = economy(n=400)
    run(e, 6)
    seen = []
    clear = e._clear_markets
    def spy():
        clear()
        seen.append(e._state_revenue.copy())
    e._clear_markets = spy
    e.step_month()
    assert len(seen) == 1 and seen[0].sum() > 0
    assert e.state_revenue_last.tolist() == seen[0].tolist()


@pytest.mark.parametrize("draw, treasury", [(0.5, 70), (0.5, 0), (0.99, 70)])
def test_shortfall_is_bailout_coins_plus_unpaid_wage_coins(draw, treasury):
    # The experiment counts the state wage shortfall as bailout coins plus wage coins left
    # unpaid (state wage minus each payment). By hand, with cash 60 and four people paid 55:
    # cash before any bailout is 60, then 5, then 0, then 0, so the shortfall (wage minus cash
    # before the bailout, where cash is short) is 0 + 50 + 55 + 55 = 160 in every case.
    e = small_state(staff=(1, 2, 3))
    e.firm_cash[0] = 60
    e.treasury = treasury
    e.rng = _FixedRng(draw)
    wage = round(1.1 * 50)
    unpaid = [0]
    pay = e._pay_wage
    def counting(head, worker, w):
        unpaid[0] += wage - w
        pay(head, worker, w)
    e._pay_wage = counting
    # refused (draw above 0.95, or granted with an empty treasury): it fires to its cash, 0
    e.rng.choice = lambda n, size, replace: np.arange(size)
    e._wage_payment_rule(0)
    assert e._bailouts == (min(treasury, 160) if draw < 0.95 else 0)
    assert e._bailouts + unpaid[0] == 160
