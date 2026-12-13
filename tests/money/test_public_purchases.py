"""Public finance, task 4: government purchases, set aside at step 16 from the budget left after
the entitlements and the public payroll, re-capped and spent at step 9 (preflight B3, B4, S6,
S7; Review Focus 2)."""

from dataclasses import replace

import numpy as np
import pytest
from econostockes.economy import Economy
from econostockes.policy import MIXED_ECONOMY_POLICY, WAGE_TAX
from econostockes.public_finance import annual_budget, budget_release
from econostockes.system import CAPITALIST, PUBLIC
from experiments.money.survival_a import _pool_gap
from test_public_employer import others
from test_public_finance_benefits import PF_POLICY, isolate, make_firm, no_public, pf_economy
from test_survival_checks import PLAN_B_ON, _check_pool


def spend(e: Economy, b: int, node: int, m: int) -> None:
    """Household b spends m coins at `node`'s market, as E1 does (coins wait at the CB)."""
    e.money[b] -= m
    e._post(e.deposit_bank[b], e._cb_bank, m)
    e._spent[node] += m
    e._spent_from[int(e.home[b]), node] += m
    e._spenders[node][b] = e._spenders[node].get(b, 0) + m
    if e.firm_type[b] == CAPITALIST:
        e._owner_spent[node] += m
    else:
        e._other_spent[node] += m


def _uneven(e: Economy) -> None:
    """Homes 60 / 40 / 20 over three nodes (120 agents), the public managers kept where they
    are (each node keeps its own)."""
    managers = {int(h): int(e.home[h]) for h in e._public_head if h >= 0}
    free = [i for i in range(e.config.n_agents) if i not in managers]
    want = {0: 60, 1: 40, 2: 20}
    for node in managers.values():
        want[node] -= 1
    order = [n for n in (0, 1, 2) for _ in range(want[n])]
    e.home[free] = order
    assert np.bincount(e.home, minlength=3).tolist() == [60, 40, 20]


def test_purchases_split_by_population():
    e = pf_economy(n_nodes=3)
    _uneven(e)
    e.treasury = 10**6
    e._purchases_next = 1000
    total = e.total_money()
    gaps = e.bank_identity_gaps()
    e._public_purchases()
    # floors only (preflight S6): 500, 333, 166; the leftover coin stays in the treasury
    assert e._gov_spent.tolist() == [500, 333, 166]
    assert e._spent.tolist() == [500, 333, 166]
    assert e.treasury == 10**6 - 999
    assert e._purchases_month["paid"] == 999
    assert e.total_money() == total  # the coins wait at the CB, as household spending does
    assert e.bank_identity_gaps().tolist() == gaps.tolist()  # posted treasury bank -> CB
    assert all(not s for s in e._spenders)  # not household spending
    assert not e._other_spent.any() and not e._owner_spent.any()


def test_purchases_recapped_at_step_9():
    # preflight B3: the treasury may have fallen since step 16; it never goes below the reserve
    e = pf_economy(n_nodes=3)
    _uneven(e)
    e.treasury = 120
    e._purchases_next = 1000
    e._public_purchases()
    assert e._gov_spent.tolist() == [60, 40, 20]
    assert e.treasury == 0
    e.treasury = 0
    e._purchases_next = 1000
    e._public_purchases()
    assert not e._gov_spent.any() and e.treasury == 0


def test_purchases_set_aside_at_step_16():
    e = pf_economy()
    isolate(e)
    e.treasury = 10**6
    e._intake_window.extend([900] * 12)  # mean intake 900
    e._public_finance_step()
    m = e._public_month
    # spec Amendment 1: B = the mean intake + the release of the treasury left after the dues
    budget = annual_budget(e._intake_window) + budget_release(int(e.treasury), 1 / 36)
    assert e._budget() == budget and m["budget_release"] == int(e.treasury) // 36
    assert e._public_record().budget_release_paid == m["budget_release"]
    expected = max(budget - e._entitlements_last - m["public_wages"], 0)
    assert e._purchases_next == expected > 0
    # capped at the treasury above the reserve (Task 4 minor: the bound pinned exactly): the
    # treasury covers this month's dues, but less than what the budget leaves for purchases
    e._intake_window.extend([10**7] * 12)  # B = 10**7
    e.treasury = 5000
    e._public_finance_step()
    left = int(e.treasury) - e._reserve_target()
    assert e._public_month["shortfall"] == 0 and 0 < left
    assert e._budget() - e._entitlements_last - e._public_month["public_wages"] > left
    assert e._purchases_next == left
    # with the treasury short the bound is 0
    e.treasury = 7
    e._public_finance_step()
    assert e._purchases_next == max(int(e.treasury) - e._reserve_target(), 0)
    assert e._public_record().purchases_set_aside == e._purchases_next


def test_refund_carried_forward():
    """C1 (spec Amendment 1): purchases refunded at this month's clearing are added to the
    next set-aside, an unspent appropriation carried forward; the cap still applies."""
    e = pf_economy(policy=replace(PF_POLICY, budget_release=0.0))
    isolate(e)
    no_public(e)
    e.treasury = 10**6
    e._intake_window.extend([900] * 12)
    e._purchases_month = {"paid": 120, "refunded": 60}
    e._public_finance_step()
    assert e._purchases_next == annual_budget(e._intake_window) + 60
    assert e._public_record().purchases_set_aside == e._purchases_next
    e._purchases_month = {"paid": 120, "refunded": 60}
    e.treasury = 50  # the treasury above the reserve still caps it
    e._public_finance_step()
    assert e._purchases_next == 50


def _loop_month(e: Economy, intake: int, sellers: list[int]) -> tuple[int, int]:
    """One hand-driven month of the treasury: the sellers restocked, step 9's purchases and
    clearing, a flat tax `intake` collected, then step 16. No income tax, so the intake is
    exactly `intake`. Returns (purchases spent, refunded)."""
    for head in sellers:
        e.goods[head] = 10
    e._public_purchases()
    e._clear_markets()
    assert not e._taxes.any()
    e._taxes[WAGE_TAX, 0] = intake
    e.treasury += intake
    e._public_finance_step()
    e._taxes[:] = 0
    m = e._purchases_month
    return m["paid"] - m["refunded"], m["refunded"]


def test_refunds_do_not_pile_up_in_treasury():
    """C1: node 1 never has goods. Its share of each purchase is refunded, carried forward
    and spent again, so the purchases spent converge to the whole budget and the treasury
    does not grow from refunds alone (before the fix it kept node 1's share every month)."""
    e = pf_economy(n_nodes=2, policy=replace(PF_POLICY, income_tax_rate=0.0,
                                             budget_release=0.0))
    isolate(e)
    no_public(e)
    seller = _seller(e, 0, 10)
    e.treasury = 10**6
    e._intake_window.extend([900] * 12)
    treasury, spent, refunded = [], [], []
    for _ in range(48):
        s, r = _loop_month(e, 900, [seller])
        treasury.append(int(e.treasury))
        spent.append(s)
        refunded.append(r)
    assert min(refunded[1:]) > 0  # a node without goods every month
    assert min(spent[24:]) >= 900 - 2  # the whole budget, less floors (fewer than K coins)
    assert treasury[-1] - treasury[23] <= 2 * 24  # flat: only the floors' leftover coins


def test_release_spends_a_flat_intake_balance_down_geometrically():
    """Spec Amendment 1: with the intake flat and goods everywhere, a large balance falls by
    about `budget_release` (1/36) of itself a month."""
    e = pf_economy(n_nodes=2, policy=replace(PF_POLICY, income_tax_rate=0.0))
    isolate(e)
    no_public(e)
    sellers = [_seller(e, 0, 10)]
    sellers.append(_seller(e, 1, 10))
    e.treasury = 3_600_000
    e._intake_window.extend([900] * 12)
    _loop_month(e, 900, sellers)  # month 0: nothing set aside yet
    start = before = int(e.treasury)
    for _ in range(36):
        _loop_month(e, 900, sellers)
        assert int(e.treasury) / before == pytest.approx(35 / 36, abs=1e-5)
        before = int(e.treasury)
    assert before / start == pytest.approx((35 / 36) ** 36, rel=1e-3)


def test_large_balance_spent_down_in_economy():
    """Spec Amendment 1, the whole economy: half the households' money moved into the
    treasury is spent down over three years with the release, and is not without it; every
    identity stays exact."""
    ends = {}
    for rate in (1 / 36, 0.0):
        e = pf_economy(0, n_agents=300, n_nodes=4,
                       policy=replace(PF_POLICY, budget_release=rate), **PLAN_B_ON)
        moved = 0
        for a in range(e.config.n_agents):
            x = int(e.money[a]) // 2
            e.money[a] -= x
            e._post(e.deposit_bank[a], e._treasury_bank, x)
            moved += x
        e.treasury += moved
        e._settlement_step()
        start, released = int(e.treasury), 0
        for _ in range(36):
            r = e.step_month()
            assert r.monetary.identity_gap == 0 and not e.bank_identity_gaps().any()
            assert e.firm_cash_gap() == 0 and e.treasury >= 0
            _check_pool(e, r)
            released += r.public.budget_release_paid
        ends[rate] = int(e.treasury) / start
        assert (released > 0) == (rate > 0)
    assert ends[1 / 36] < 0.8 and ends[0.0] > 1.0


def _seller(e: Economy, node: int, units: int) -> int:
    head, worker = others(e, 2, node)
    make_firm(e, head, [worker])
    e.goods[head] = units
    return head


def test_purchases_raise_node_spending_and_price():
    e = pf_economy(n_nodes=2)
    e.treasury = 10**6
    _seller(e, 0, 10)
    buyer = others(e, 1, 0, skip=list(e.goods))[0]
    e.money[buyer] = 1000
    spend(e, buyer, 0, 100)
    e._purchases_next = 120  # 60 per node, equal populations
    total = e.total_money()
    e._public_purchases()
    assert e._gov_spent.tolist() == [60, 60]
    e._clear_markets()
    assert e._month_spent[0] == 160 and e._month_price[0] == 16.0  # 100 alone: 10.0
    assert e.last_price[0] == 16.0
    assert e._revenue == 160
    assert e._pool["final_spending"] == 160 and e._pool["government_spending"] == 60
    assert e._pool["other_spending"] == 100  # household spending unchanged
    assert e._gov_cleared.tolist() == [60, 0]
    assert e.total_money() == total
    assert not e._gov_spent.any()


def test_no_goods_refund_to_treasury():
    # Review Focus 2: node 1 has no goods; its purchase returns to the treasury, not an agent
    e = pf_economy(n_nodes=2)
    e.treasury = 10**6
    _seller(e, 0, 10)
    buyer = others(e, 1, 1)[0]
    e.money[buyer] = 1000
    spend(e, buyer, 1, 40)  # spent at the node without goods: refunded to the household
    e._purchases_next = 120
    money = e.money.copy()
    total = e.total_money()
    e._public_purchases()
    assert e.treasury == 10**6 - 120
    e._clear_markets()
    # node 1's 60 came back (node 0's seller pays its profit tax on top)
    assert e.treasury == 10**6 - 60 + int(e._taxes.sum())
    assert e.money[buyer] == money[buyer] + 40  # the household's own coins only
    assert e._purchases_month == {"paid": 120, "refunded": 60}
    assert e._gov_cleared.tolist() == [60, 0]
    assert e._pool["government_spending"] == 60  # the refund is not demand
    assert e._pool["final_spending"] == 60
    assert e.total_money() == total
    r = e._public_record()
    assert (r.purchases_paid, r.purchases_refunded) == (120, 60)
    assert r.purchases_by_node.tolist() == [60, 0]


def test_no_goods_anywhere_refunds_all():
    e = pf_economy(n_nodes=2)
    e.treasury = 500
    e._purchases_next = 120
    total = e.total_money()
    gaps = e.bank_identity_gaps()
    e._public_purchases()
    e._clear_markets()
    assert e.treasury == 500 and e.total_money() == total
    assert e.bank_identity_gaps().tolist() == gaps.tolist()  # posted CB -> treasury bank
    assert e._purchases_month == {"paid": 120, "refunded": 120}
    assert e._pool["government_spending"] == 0 and e._pool["final_spending"] == 0


def _narrative(e: Economy, r) -> None:
    """Preflight S7: the spec's narrative form of the pool, exact. S_n = non-owners' saving out
    of their whole income = W_c + PW + T - X - H, and profit = O + I + G + (PW + T - X) - S_n
    - noncap. Each of PW, T and X is checked against an independent record total, and S_n
    (built from the record's `nonowner_net_saving`) against its own sum with W_c the wages paid
    by every head (`agent_wages_paid`; capitalism, no state firm) and H the non-owners' E1
    spending at markets with goods (task 6, Task 4 minor). Only the W_c side is independent:
    H is the pool's `other_spending`, the same term `nonowner_net_saving` is built from."""
    s, p = r.survival, r.public
    pw, t, x = p.public_wages, p.transfers, p.nonowner_taxes
    assert t == p.ui_paid + p.assistance_paid == int(r.welfare.sum())
    # capitalism: every wage tax is on a capitalist wage, a public wage or UI
    assert x == int(r.taxes[WAGE_TAX].sum())
    s_n = s.nonowner_net_saving + pw + t - x
    assert s_n == (int(r.agent_wages_paid.sum()) + pw + t - x
                   - int(e._pool["other_spending"]))
    assert s.profit == (s.owner_spending + s.investment + s.government_spending
                        + (pw + t - x) - s_n - s.noncapitalist_revenue)


def test_pool_exact_with_government():
    e = pf_economy(0, n_agents=300, n_nodes=4, **PLAN_B_ON)
    gov = refunded = paid = 0
    for _ in range(36):
        r = e.step_month()
        _check_pool(e, r)
        assert _pool_gap(e, r) == 0
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0 and e.firm_cash_gap() == 0
        assert e.treasury >= 0
        p, s = r.public, r.survival
        assert s.government_spending == int(p.purchases_by_node.sum())
        assert s.government_spending == p.purchases_paid - p.purchases_refunded
        assert e._pool["government_spending"] == s.government_spending
        assert p.purchases_set_aside == e._purchases_next
        _narrative(e, r)
        gov += s.government_spending
        refunded += p.purchases_refunded
        paid += p.purchases_paid
    assert gov > 0
    assert gov + refunded == paid  # every coin paid at step 9 is spent or refunded


def test_purchases_off_unchanged():
    e = pf_economy(0, n_agents=300, n_nodes=4, policy=MIXED_ECONOMY_POLICY, **PLAN_B_ON)
    for _ in range(12):
        r = e.step_month()
        assert r.public is None
        assert r.survival.government_spending == 0
        assert e._pool["government_spending"] == 0
        _check_pool(e, r)
    assert e._purchases_next == 0 and not e._gov_spent.any()
    assert np.count_nonzero(r.firm_type == PUBLIC) == 0
