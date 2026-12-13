import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import PolicyConfig
from econostockes.system import SystemConfig, SYSTEMS, COOPERATIVE, NO_FIRM

COOP = SYSTEMS["cooperative"]

def economy(system=COOP, k=4, n=400, seed=0, policy=None, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, "random", rng), rng,
                   policy, system=system)

def test_money_is_conserved_and_never_negative():
    e = economy(mobility=0.3)
    for rec in run(e, 36):
        assert rec.total_money == 40_000
    assert (e.money >= 0).all() and (e.firm_cash >= 0).all()

@pytest.mark.slow
def test_coops_form_and_members_are_paid_by_distribution():
    e = economy(n=1000, k=4)
    recs = run(e, 36)
    assert any(r.agent_member_income.sum() > 0 for r in recs)
    assert all(r.wage_bill == 0 for r in recs)
    heads = [a for a in range(1000) if e.firm_type[a] == COOPERATIVE]
    assert len(heads) > 5

def test_distribution_is_equal_within_a_coop():
    e = economy(n=1000, k=1)
    rec = run(e, 24)[-1]
    for h in np.flatnonzero(rec.firm_type == COOPERATIVE):
        members = np.flatnonzero(rec.agent_firm == h)
        shares = rec.agent_member_income[members]
        assert shares.max() - shares.min() == 0

def test_reserve_is_kept():
    e = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_retention_rate=0.5), n=1000, k=1)
    run(e, 24)
    assert e.firm_cash.sum() > 0

def test_coops_never_fire():
    # Members may quit (Task 4b); with quits off, nobody leaves a co-op.
    e = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_quit_rate=0.0), n=1000, k=1)
    run(e, 12)
    members = {a: int(e.employer[a]) for a in range(1000) if e.employer[a] >= 0}
    e.step_month()
    still = [a for a, h in members.items() if e.firm_type[h] == COOPERATIVE]
    assert all(e.employer[a] == members[a] for a in still)

def test_dissolution_returns_the_reserve_to_the_treasury():
    # Strengthened from the brief, whose `or` let it pass without any dissolution: here some
    # co-ops must dissolve, and each dissolved one must leave the state the rule describes.
    e = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_exit_patience=1,
                             coop_income_floor=1.0), n=300, k=1)
    run(e, 12)
    before = e.total_money()
    dissolved = 0
    for _ in range(12):
        coops = {int(h): e.employees_of(h) for h in np.flatnonzero(e.firm_type == COOPERATIVE)}
        rec = e.step_month()
        assert rec.total_money == before
        for h, staff in coops.items():
            if e.firm_type[h] == NO_FIRM:
                dissolved += 1
                assert e.employees_of(h) == [] and e.firm_cash[h] == 0 and e.firm_carry[h] == 0
                assert all(e.employer[m] == -1 for m in staff)
    assert dissolved > 0
    assert rec.treasury > 0

@pytest.mark.slow
def test_ward_admission_keeps_coops_smaller_than_open():
    open_ = economy(n=1000, k=1, seed=2)
    ward = economy(SystemConfig(firm_type_weights=(0, 1, 0), coop_admission="ward"),
                   n=1000, k=1, seed=2)
    run(open_, 36); run(ward, 36)
    size = lambda e: np.mean([len(e.employees_of(a)) + 1 for a in range(1000)
                              if e.firm_type[a] == COOPERATIVE] or [0])
    assert size(ward) < size(open_)

def test_distributions_are_taxed():
    from econostockes.policy import WAGE_TAX, PROFIT_TAX
    e = economy(policy=PolicyConfig(income_tax_rate=0.2), k=6, n=600, mobility=0.3)
    recs = run(e, 36)
    assert all(r.total_money == 60_000 for r in recs)
    assert sum(int(r.taxes[WAGE_TAX].sum()) for r in recs) > 0
    assert all(r.taxes[PROFIT_TAX].sum() == 0 for r in recs)    # co-op revenue is not profit-taxed


# ----- the rules on hand-built co-ops -------------------------------------------

def small_coop(system=COOP, policy=None):
    """A one-market economy of 10 agents where agent 0 heads a co-op with members 1 and 2."""
    e = economy(system, k=1, n=10, policy=policy)
    e.firm_type[0] = COOPERATIVE
    e._hire(0, 1)
    e._hire(0, 2)
    return e

def sell(e, buyer, coins):
    """Spend `coins` of `buyer`'s money at market 0 this month."""
    e.money[buyer] -= coins
    e._spent[0] += coins
    e._spent_from[0, 0] += coins
    e._spenders[0][buyer] = e._spenders[0].get(buyer, 0) + coins

def test_head_produces_and_revenue_goes_to_coop_cash():
    e = small_coop(policy=PolicyConfig(income_tax_rate=0.5))
    for member in (0, 1, 2):
        e._production_rule(member)
    assert e.goods[0] == 3
    sell(e, 5, 60)
    e._clear_markets()
    assert e.firm_cash[0] == 60 and e.money[0] == 100 and e.treasury == 0
    assert e.total_money() == 1000

def test_goods_of_an_ended_coop_pay_the_treasury():
    e = small_coop()
    e._production_rule(1)
    e._fire(0, 1)
    e._fire(0, 2)          # the last member goes mid-month: the co-op ends, its goods stay on sale
    assert e.firm_type[0] == NO_FIRM and e.goods[0] == 1
    sell(e, 5, 40)
    e._clear_markets()
    assert e.treasury == 40 and e.money[0] == 100 and e.firm_cash.sum() == 0
    assert e.total_money() == 1000

def test_distribution_retains_splits_and_tops_up_to_the_floor():
    # Retention 0.2, floor 0.5 * 50 = 25 coins a member, 3 members.
    e = small_coop(policy=PolicyConfig(income_tax_rate=0.2))
    e.firm_cash[0] = 100
    e._coop_revenue[0] = 100       # this month's revenue, already in firm_cash
    e._coop_month_end()
    # retain 20, distribute 80: 26 each, 2 left over
    assert e._agent_member_income[[0, 1, 2]].tolist() == [26, 26, 26]
    assert e.firm_cash[0] == 22
    assert e.money[[0, 1, 2]].tolist() == [100 + 21] * 3     # 26 minus the tax of 5
    assert e.treasury == 15 and e._taxes[0, 0] == 15
    e._agent_member_income[:] = 0
    e.firm_cash[0] += 30
    e._coop_revenue[0] = 30
    e._coop_month_end()
    # retain 6, distribute 24 (8 each, below 25): the floor needs 51 more, but the cash beyond
    # the 24 is only 52 - 24 = 28, so all 52 go out: 17 each, 1 left over
    assert e._agent_member_income[[0, 1, 2]].tolist() == [17, 17, 17]
    assert e.firm_cash[0] == 1
    assert e.total_money() == 1000 + 130

def test_reserve_tops_up_exactly_to_the_floor():
    e = small_coop()
    e.firm_cash[0] = 130
    e._coop_revenue[0] = 30
    e._coop_month_end()
    # retain 6, distribute 24, draw 51 to reach 3 * 25 = 75
    assert e._agent_member_income[[0, 1, 2]].tolist() == [25, 25, 25]
    assert e.firm_cash[0] == 55 and e.firm_type[0] == COOPERATIVE

def test_dissolution_after_patience_bad_months():
    e = small_coop(SystemConfig(firm_type_weights=(0, 1, 0), coop_exit_patience=2))
    e.firm_carry[0] = 0.5
    e.firm_cash[0] = 2
    e._coop_month_end()            # 2 coins for 3 members: 0 each, below the floor
    assert e.firm_type[0] == COOPERATIVE and e.firm_cash[0] == 2
    e._coop_month_end()            # second bad month: dissolve, the 2 coins go to the treasury
    assert e.firm_type[0] == NO_FIRM and e.employees_of(0) == []
    assert e.employer[[1, 2]].tolist() == [-1, -1] and e.firm_carry[0] == 0
    assert e.firm_cash[0] == 0 and e.treasury == 2 and e.total_money() == 1002

def test_a_good_month_resets_the_count():
    e = small_coop(SystemConfig(firm_type_weights=(0, 1, 0), coop_exit_patience=2))
    e._coop_month_end()            # bad
    e.firm_cash[0] = 100
    e._coop_revenue[0] = 100
    e._coop_month_end()            # good
    e._coop_revenue[0] = 0
    e.firm_cash[0] = 0
    e._coop_month_end()            # bad again, but only one in a row
    assert e.firm_type[0] == COOPERATIVE

def test_ending_a_coop_sends_its_cash_to_the_treasury():
    e = small_coop()
    e.firm_cash[0] = 30
    e._fire(0, 1)
    e._fire(0, 2)
    assert e.firm_cash[0] == 0 and e.treasury == 30 and e.total_money() == 1030

def test_ward_admission_compares_marginal_revenue_with_member_income():
    ward = SystemConfig(firm_type_weights=(0, 1, 0), coop_admission="ward")
    e = small_coop(ward)
    e.last_price[0] = 30.0
    e.firm_share_last[0] = 0.5     # one more member adds 1 unit worth 30 * 0.5 = 15
    e._coop_last_share[0] = 15
    assert not e._coop_admits(0)
    e._coop_last_share[0] = 14
    assert e._coop_admits(0)
    assert small_coop()._coop_admits(0)    # open admission: always

def test_coop_members_are_not_welfare_eligible():
    e = small_coop(policy=PolicyConfig(welfare_target="unemployed", income_tax_rate=0.1))
    e.treasury = 70
    e.money[:] -= 7                # keep the total at 1000
    e._welfare_step()
    assert e._agent_welfare[[0, 1, 2]].tolist() == [0, 0, 0]
    assert e._agent_welfare[3:].tolist() == [10] * 7

def test_revenue_is_split_by_the_type_goods_were_made_under():
    from econostockes.system import CAPITALIST
    e = economy(SystemConfig(firm_type_weights=(0.5, 0.5, 0)), k=1, n=10)
    e.firm_type[0] = CAPITALIST
    e._hire(0, 1)
    e._production_rule(1)          # 1 unit made by a capitalist firm
    e._fire(0, 1)
    e.firm_type[0] = COOPERATIVE   # the same head founds a co-op in the same month
    e._hire(0, 2)
    e._production_rule(2)
    e._production_rule(0)          # 2 units made by the co-op
    sell(e, 5, 31)
    e._clear_markets()
    # 31 coins over 3 units: the owner gets floor(31 / 3) = 10, the co-op floor(62 / 3) = 20
    # plus the leftover coin
    assert e.money[0] == 110 and e.firm_cash[0] == 21 and e._coop_revenue[0] == 21
    assert e.total_money() == 1000

class _RecordingRng:
    """Stands in for the generator in one hiring draw: records the total, returns `value`."""

    def __init__(self, value):
        self.value, self.totals = value, []

    def integers(self, total):
        self.totals.append(int(total))
        return self.value

def test_hiring_draw_weights_a_coop_by_its_money_plus_firm_cash():
    e = small_coop()
    e.money[0] = 1
    e.firm_cash[0] = 999           # the co-op's capital: weight 1 + 999 = 1000
    # unemployed agents 3..9 hold 100 each (700); members 1 and 2 cannot be drawn
    e.rng = _RecordingRng(999)     # the last coin of the co-op's weight
    e._hiring_rule(4)
    assert e.rng.totals == [1700]
    assert e.employer[4] == 0 and 4 in e.employees_of(0)


# ----- Task 4b: members quit, reserves are taxable ------------------------------

def test_members_quit_at_about_the_rate():
    # A co-op of 1 head and 999 others, flush with cash so it never dissolves; quitters are
    # re-admitted after each month end. 5 x 999 member-months at 0.04: 199.8 expected (sd 13.9).
    e = economy(k=1, n=1000)
    e.firm_type[0] = COOPERATIVE
    for a in range(1, 1000):
        e._hire(0, a)
    e.money[:] = 0
    e.firm_cash[0] = 100_000
    quits = 0
    for _ in range(5):
        e._coop_revenue[0] = 0
        e._coop_month_end()
        gone = [a for a in range(1, 1000) if e.employer[a] == -1]
        quits += len(gone)
        assert e.firm_type[0] == COOPERATIVE
        for a in gone:
            e._hire(0, a)
    assert 150 <= quits <= 250
    assert e.total_money() == 100_000

def test_quitters_are_unemployed_and_a_lone_head_carries_on():
    e = small_coop(SystemConfig(firm_type_weights=(0, 1, 0), coop_quit_rate=1.0))
    e.firm_cash[0] = 300
    e._coop_revenue[0] = 300
    e._coop_month_end()
    assert e._agent_member_income[[0, 1, 2]].tolist() == [80, 80, 80]   # paid, then quit
    assert e.employer[[1, 2]].tolist() == [-1, -1] and e.employees_of(0) == []
    assert e.firm_type[0] == COOPERATIVE and e.class_of()[0] == 0       # still a head
    e._production_rule(0)          # the one-person co-op still produces
    assert e.goods == {0: 1}
    e._hiring_rule(0)              # a head is never hired
    assert e.employer[0] == -1
    assert e.total_money() == 1300

def test_no_quit_draws_at_rate_zero_and_none_without_coops():
    e = small_coop(SystemConfig(firm_type_weights=(0, 1, 0), coop_quit_rate=0.0))
    e.firm_cash[0] = 300
    e._coop_revenue[0] = 300
    e.rng = None                   # any draw would fail
    e._coop_month_end()
    assert e.employees_of(0) == [1, 2]

def test_coop_reserve_pays_wealth_tax_at_its_market():
    from econostockes.policy import WEALTH_TAX
    from econostockes.system import STATE
    rng = np.random.default_rng(0)
    e = Economy(EconomyConfig(n_agents=10), build_graph(2, "complete", rng), rng,
                PolicyConfig(wealth_tax_rate=0.1, wealth_tax_exemption=50),
                system=SystemConfig(firm_type_weights=(0, 0.5, 0.5)))
    e.firm_type[1] = COOPERATIVE   # agent 1 lives at node 1
    e._hire(1, 2)
    e.firm_cash[1] = 250
    e.firm_type[3] = STATE         # state cash is public: untaxed
    e._hire(3, 4)
    e.firm_cash[3] = 250
    e.money[:] = 0
    e._wealth_tax_step()
    assert e.firm_cash[1] == 230 and e.firm_cash[3] == 250    # 10% of 250 - 50
    assert e.treasury == 20 and e._taxes[WEALTH_TAX].tolist() == [0, 20]
