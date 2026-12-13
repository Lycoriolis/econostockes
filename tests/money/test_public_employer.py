"""Public finance, task 3: one public employer per node, hiring through the job search and paid
from the treasury at step 16 (preflight B1, B2/B3, S1, S5, S10, N7, N13, N14)."""

from dataclasses import replace

import numpy as np
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.capital import CapitalConfig
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY, WAGE_TAX, income_tax
from econostockes.public_finance import annual_budget, budget_release, public_headcount
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.survival import SurvivalConfig, posted_wage
from econostockes.system import CAPITALIST, NO_FIRM, PUBLIC, STATE, SystemConfig
from experiments.money.capital_a import arm_config
from experiments.money.money_smoke import DENSITY
from fingerprint_util import BOOKS_ARM, BOOKS_SWITCHES
from test_public_finance_benefits import PF_POLICY, isolate, make_firm, pf_economy
from test_survival_checks import PLAN_B_ON


def heads(e: Economy) -> list[int]:
    return [int(h) for h in e._public_head]


def others(e: Economy, k: int, node: int | None = None, skip=()) -> list[int]:
    """`k` agents that head no public employer (at `node` when given), none of `skip`."""
    out = []
    for i in range(e.config.n_agents):
        if e.firm_type[i] == PUBLIC or i in skip:
            continue
        if node is not None and e.home[i] != node:
            continue
        out.append(i)
        if len(out) == k:
            return out
    raise AssertionError("not enough agents")


def rest(e: Economy, skip) -> list[int]:
    """Every agent heading no public employer, none of `skip`."""
    return [i for i in range(e.config.n_agents) if e.firm_type[i] != PUBLIC and i not in skip]


def staff_public(e: Economy, node: int, n: int) -> list[int]:
    """Hire `n` agents of `node` into its public employer; returns them."""
    head = int(e._public_head[node])
    ws = others(e, n, node)
    for w in ws:
        e._hire(head, w)
    return ws


# ----- init ---------------------------------------------------------------------------------


def test_one_public_employer_per_node():
    e = pf_economy(n_nodes=3)
    assert e._public_rng is not None
    assert len(e._public_head) == e.graph.n_nodes
    assert np.count_nonzero(e.firm_type == PUBLIC) == e.graph.n_nodes
    for node, h in enumerate(heads(e)):
        assert e.firm_type[h] == PUBLIC and e.home[h] == node
        assert e.firm_cash[h] == 0 and h not in e.goods
        assert e.employer[h] == -1 and not e._firm_owner[h]
    # managers are drawn from the residents by `_public_rng`: a different seed, other heads
    assert any(heads(pf_economy(seed, n_nodes=3)) != heads(e) for seed in (1, 2))
    assert e._public_wage == posted_wage(1.0, e.config.average_wage) == 50


def test_public_off_unchanged():
    e = pf_economy(policy=MIXED_ECONOMY_POLICY)
    assert e._public_rng is None
    run(e, 3)
    assert not (e.firm_type == PUBLIC).any()


# ----- hiring through the search ------------------------------------------------------------


def _seeker(e: Economy, node: int, reservation: float) -> int:
    a = others(e, 1, node)[0]
    e._vacancy_target[:] = 0  # no private vacancy
    e._reservation[a] = reservation
    e._otj_pending[a] = False
    return a


def test_public_vacancies_in_search():
    e = pf_economy()
    isolate(e)
    head = int(e._public_head[0])
    e._vacancy_target[:] = 0
    e._vacancy_target[head] = 3  # the head and two vacancies
    assert e._vacancies(head) == 2
    a = _seeker(e, 0, 50.0)  # reservation == the public wage: accepted (N7, `>=`)
    e._vacancy_target[head] = 3
    e._search_rule(a)
    assert e.employer[a] == head and e._firm_owner[head]
    assert e._payroll_slot[head] == -1  # no payroll slot (B1)
    assert e._vacancies(head) == 1
    # a reservation above the public wage: not hired by the public employer
    b = others(e, 1, 0, skip=(a,))[0]
    e._reservation[b] = 51.0
    e._otj_pending[b] = False
    e._search_rule(b)
    assert e.employer[b] != head


def test_public_targets_from_budget_at_6c():
    e = pf_economy(n_nodes=2)
    e._intake_window.extend([1000, 1400])  # mean intake 1200
    e.treasury = 7200  # spec Amendment 1: B = 1200 + 7200 / 36 = 1400
    e._entitlements_last = 400
    assert e._budget() == 1400
    budget = (PF_POLICY.public_wage_share * 1000)  # 500 by population share
    residents = np.bincount(e.home, minlength=2)
    for node in range(2):
        want = public_headcount(int(budget) * int(residents[node]) // e.config.n_agents, 50)
        assert e._public_target(node) == want
    # B = 0 (month 0): no target, no vacancy
    e2 = pf_economy()
    assert [e2._public_target(k) for k in range(2)] == [0, 0]
    e2.step_month()
    assert all(not e2._staff[h] for h in heads(e2))


def test_public_vacancies_not_in_private_records():
    e = pf_economy()
    e._intake_window.extend([10**5])
    r = e.step_month()
    hs = heads(e)
    assert all(r.survival.vacancies[h] == 0 for h in hs)
    assert r.public.public_vacancies == int(r.public.public_vacancies_by_node.sum()) > 0
    assert r.public.public_employees == sum(len(e._staff[h]) + 1 for h in hs)
    assert r.public.public_staff_by_node.tolist() == [len(e._staff[h]) + 1 for h in hs]


# ----- the public wage ----------------------------------------------------------------------


def test_public_wage_first_year():
    e = pf_economy()
    for _ in range(12):
        assert e._public_wage == 50  # <w> rounded as a posted wage until the first January
        e.step_month()
    assert e._public_wage == 50
    assert 0 < len(e._public_wage_window) <= 12  # months with no staffed firm are skipped
    # an empty window at a January keeps the wage (no division by zero)
    e2 = pf_economy()
    e2.month = 12
    e2._public_wage_window.clear()
    e2._public_january()
    assert e2._public_wage == 50


def test_public_wage_resets_in_january():
    e = pf_economy()
    for _ in range(12):
        e.step_month()
    window = list(e._public_wage_window)
    want = posted_wage(sum(window) / len(window) / 50, 50)
    e.step_month()  # month 12: January
    assert e._public_wage == want
    w13 = e._public_wage
    for _ in range(11):
        e.step_month()
        assert e._public_wage == w13  # fixed for the year
    window = list(e._public_wage_window)
    e.step_month()  # month 24
    assert e._public_wage == posted_wage(sum(window) / len(window) / 50, 50)


def test_wbar_all_includes_public_staff():
    e = pf_economy()
    assert not (e.firm_type == CAPITALIST).any()
    cap_head, w1, w2 = others(e, 3, 1)
    make_firm(e, cap_head, [w1, w2], index=0.8)  # 2 staff at 40
    staff_public(e, 0, 1)  # node 0's public employer: head + 1 at 50
    # (2 x 40 + 2 x 50 + 1 x 50 (node 1's head)) / 5
    assert e._wbar_all() == (2 * 40 + 3 * 50) / 5
    assert e._mean_posted() == 40  # the private mean is unchanged (S5)


# ----- payroll at step 16 -------------------------------------------------------------------


def test_payroll_paid_from_treasury():
    e = pf_economy()
    isolate(e)
    ws = staff_public(e, 0, 2)
    e.treasury = 10**6
    total = e.total_money()
    before = e.money.copy()
    e._public_finance_step()
    net = 50 - income_tax(50, PF_POLICY)
    for a in [*heads(e), *ws]:
        assert int(e.money[a] - before[a]) == net
        assert e._agent_wage_income[a] == 50
    assert e._agent_wages_paid[heads(e)].sum() == 0  # not the manager's wages
    assert e._wage_bill == 0
    r = e._public_record()
    assert r.public_wages == 4 * 50 and r.shortfall == 0
    assert e.treasury == 10**6 - 4 * net
    assert e.total_money() == total
    assert int(e._taxes.sum()) == 4 * income_tax(50, PF_POLICY)
    # fix round 1: gross wages and their tax at the employees' own nodes
    paid_at = np.bincount(e.home[[*heads(e), *ws]], minlength=2) * 50
    assert r.public_wages_by_node.tolist() == paid_at.tolist()
    assert e._taxes[WAGE_TAX].tolist() == (paid_at // 50 * income_tax(50, PF_POLICY)).tolist()
    assert int(e._welfare.sum()) == 0  # wages, not welfare


def test_hiring_freeze_above_target():
    e = pf_economy()
    isolate(e)
    ws = staff_public(e, 0, 4)
    head = int(e._public_head[0])
    e._intake_window.extend([0])  # B = 0: target 0, far below 5
    e._vacancy_step()
    assert e._public_target(0) == 0 and e._vacancies(head) == 0
    e.treasury = 10**6  # the treasury pays: no layoff
    e._public_finance_step()
    assert sorted(e._staff[head]) == sorted(ws)
    assert not e._ui_left[ws].any()


def test_unpayable_payroll_lays_off():
    e = pf_economy()
    isolate(e)
    ws = staff_public(e, 0, 4)  # node 0: 5 positions; node 1: the head alone
    h0, h1 = heads(e)
    boss, x = others(e, 2, 1)
    make_firm(e, boss, [x])
    e._fire(boss, x, "layoff")  # UI of 25 due
    e.treasury = 130  # dues 25 + 6 x 50 = 325, one joint split: 10 and 20 each
    total = e.total_money()
    e._public_finance_step()
    r = e._public_record()
    assert r.ui_paid == 10 and e._agent_welfare[x] == 10
    assert r.public_wages == 120 and r.shortfall == 325 - 130
    assert e._agent_wage_income[[h0, h1, *ws]].tolist() == [20] * 6
    # node 0 paid 100: floor(100 / 50) = 2 positions, the head and one staff member
    assert len(e._staff[h0]) == 1 and e.firm_type[h0] == PUBLIC
    gone = [w for w in ws if e.employer[w] < 0]
    assert len(gone) == 3
    assert e._ui_left[gone].tolist() == [6, 6, 6] and e._ui_amount[gone].tolist() == [25] * 3
    assert not e._arrears[[h0, *ws]].any()  # a short public wage sets no arrears
    # node 1 paid 20: no position payable, the head kept
    assert e.firm_type[h1] == PUBLIC and e._public_head[1] == h1
    assert e.treasury == income_tax(10, PF_POLICY) + 6 * income_tax(20, PF_POLICY) >= 0
    assert e.total_money() == total
    # the laid-off draw UI at the next step 16
    e.treasury = 10**6
    e._agent_welfare[:] = 0
    e._public_finance_step()
    assert e._agent_welfare[gone].tolist() == [25] * 3


def test_unpayable_layoffs_count_all_staff():
    """Fix round 1 ruling: every staff member counts against the payable positions, also one
    not due this month (hired after another employer paid it); final-review Minor 1: that one
    costs nothing this month, so it adds a payable position."""
    e = pf_economy()
    isolate(e)
    ws = staff_public(e, 0, 3)
    h0 = int(e._public_head[0])
    late = others(e, 1, 0, skip=ws)[0]
    e._paid_month[late] = True
    e._hire(h0, late)  # paid elsewhere this month: not due here
    e.treasury = 100  # dues: 4 at node 0 + node 1's head = 250; each paid 20
    e._public_finance_step()
    assert e._agent_wage_income[late] == 0
    # node 0 paid 80: floor(80 / 50) = 1 position + `late` not due = 2, the manager and one
    # staff member drawn from all 4 (`late` included); 3 go
    assert len(e._staff[h0]) == 1
    assert sum(int(e.employer[w] == -1) for w in [*ws, late]) == 3
    assert e.firm_type[h0] == PUBLIC


def test_one_coin_shortfall_lays_off_at_most_one_per_node():
    """Final-review Minor 1: a joint shortfall of one coin (each due floored down by a coin)
    lays off at most one person per node, also where staff are not due this month."""
    e = pf_economy()
    isolate(e)
    ws0 = staff_public(e, 0, 3)
    staff_public(e, 1, 2)
    h0, h1 = heads(e)
    late = others(e, 1, 0, skip=ws0)[0]
    e._paid_month[late] = True
    e._hire(h0, late)  # paid elsewhere this month: not due here
    e.treasury = 7 * 50 - 1  # dues: 4 at node 0 and 3 at node 1, one coin short
    e._public_finance_step()
    assert e._public_month["shortfall"] > 0
    assert len(e._staff[h0]) == 4 - 1 and len(e._staff[h1]) == 2 - 1
    assert e.firm_type[h0] == PUBLIC and e.firm_type[h1] == PUBLIC


def test_no_layoff_when_paid_in_full_with_staff_not_due():
    e = pf_economy()
    isolate(e)
    ws = staff_public(e, 0, 2)
    h0 = int(e._public_head[0])
    late = others(e, 1, 0, skip=ws)[0]
    e._paid_month[late] = True
    e._hire(h0, late)
    e.treasury = 4 * 50  # exactly the dues (3 at node 0, 1 at node 1)
    e._public_finance_step()
    assert sorted(e._staff[h0]) == sorted([*ws, late])


def test_unpayable_layoffs_drawn_by_public_rng():
    chosen = []
    for seed in range(4):
        e = pf_economy(seed)
        isolate(e)
        ws = staff_public(e, 0, 4)
        e.treasury = 120
        e._public_finance_step()
        chosen.append(tuple(sorted(ws.index(w) for w in ws if e.employer[w] < 0)))
    assert len(set(chosen)) > 1  # not by index order


# ----- the manager (S1) ---------------------------------------------------------------------


def test_public_manager_death_heir_keeps_employer():
    e = pf_economy()
    ws = staff_public(e, 0, 2)
    head = int(e._public_head[0])
    e._die(head)
    assert e.firm_type[head] == PUBLIC and e._public_head[0] == head
    assert sorted(e._staff[head]) == sorted(ws) and (e.employer[ws] == head).all()
    e._die(ws[0])  # a staff member's death: the employer stays
    e._die(ws[1])
    assert e.firm_type[head] == PUBLIC and not e._firm_owner[head]
    # with deaths every month
    e = pf_economy(policy=replace(PF_POLICY, death_rate=0.05), n_agents=200)
    deaths = 0
    for _ in range(24):
        r = e.step_month()
        deaths += r.deaths
        assert np.count_nonzero(e.firm_type == PUBLIC) == e.graph.n_nodes
        for node, h in enumerate(heads(e)):
            assert e.firm_type[h] == PUBLIC and e.home[h] == node and e.employer[h] == -1
            assert all(e.employer[w] == h for w in e._staff[h])
    assert deaths > 0


def test_public_manager_never_searches_or_founds():
    e = pf_economy(**PLAN_B_ON)
    head = int(e._public_head[0])
    e.money[head] = 10**6
    e._otj_pending[head] = True
    assert not e._considers_founding(head)
    e._vacancy_target[:] = 5
    for _ in range(50):
        e._first_activation[head] = True
        e._activate(head)
        e._migration_rule(head)
    assert e.firm_type[head] == PUBLIC and e.employer[head] == -1 and e.home[head] == 0


# ----- B1: never sells, fires or closes -----------------------------------------------------


def test_public_never_sells_or_closes():
    e = pf_economy()
    isolate(e)
    ws = staff_public(e, 0, 3)
    head = int(e._public_head[0])
    # no output, no selling
    for w in [head, *ws]:
        e._production_rule(w)
    assert head not in e.goods and e._producers(head) == 0
    e._monthly_production()
    assert head not in e.goods
    # no F1, even with no money
    e.money[head] = 0
    e._firing_rule(head)
    assert sorted(e._staff[head]) == sorted(ws)
    # no wage from the manager's money, no payroll slot
    before = e.money.copy()
    e._wage_payment_rule(head)
    e._draw_payroll_slots()
    assert (e.money == before).all() and e._payroll_slot[head] == -1
    # the posted and the last wage are the public wage
    e._public_wage = 61
    assert e._posted(head) == 61 and e._last_wage(head) == 61.0
    assert e._outside_income(ws[0]) == e._after_tax(61)
    # the last staff member leaving ends nothing
    e._exits = []
    for w in ws:
        e._fire(head, w, "move")
    assert e.firm_type[head] == PUBLIC and not e._firm_owner[head] and not e._exits
    # the manager never migrates
    for _ in range(200):
        e._migration_rule(head)
    assert e.home[head] == 0
    # a run: public heads never hold goods, never end
    e = pf_economy()
    e._intake_window.extend([10**5])
    for _ in range(6):
        r = e.step_month()
        hs = heads(e)
        assert (r.firm_type[hs] == PUBLIC).all() and int(r.firm_sold[hs].sum()) == 0
        assert all(h not in {x[0] for x in r.capital.exits} for h in hs)


def test_public_hires_recorded_apart():
    """Fix round 1 ruling: public hires are in `PublicRecord.public_hires`, not `_hires`."""
    e = pf_economy()
    head = int(e._public_head[0])
    e._vacancy_target[head] = 5
    a, b = others(e, 2, 0)
    e._vacancy_hire(head, a)
    e._vacancy_hire(head, b)
    assert e._hires[head] == 0 and e._public_hires == 2
    assert e._public_record().public_hires == 2
    e._intake_window.extend([10**5])
    r = e.step_month()
    assert r.public.public_hires > 0
    assert all(r.survival.hires[h] == 0 for h in heads(e))


def test_per_node_identity_with_public_finance():
    """Fix round 1: with the switch on and no firm cash (no firm books, no capital, no credit),
    per node inflow - outflow - taxes + welfare + public wages + government purchases (task 4)
    = the change in node money, exactly, every month. The treasury banks at bank 0 here (not
    the CB), so its postings for the purchases are checked by the bank books too."""
    money = MoneyConfig(bank_enabled=True, price_response_enabled=True,
                        firm_credit_enabled=False, hh_credit_enabled=False, bank_payout=0.0)
    graph = build_graph(3, "random", np.random.default_rng([0, 0]), density=DENSITY)
    e = Economy(EconomyConfig(n_agents=200, monthly_payroll=True, revenue_rule="output"), graph,
                np.random.default_rng([0, 1]), PF_POLICY, money_config=money,
                capital=CapitalConfig(smooth_firing=True),
                survival=SurvivalConfig(posted_wage=True, wage_search=True))
    before = np.bincount(e.home, weights=e.money, minlength=3).astype(np.int64)
    assert e._treasury_bank != e._cb_bank
    wages = bought = 0
    for _ in range(24):
        r = e.step_month()
        assert not r.firm_cash.any()
        total = r.flows.sum(axis=0)
        change = (total.sum(axis=0) - total.sum(axis=1) - r.taxes.sum(axis=0) + r.welfare
                  + r.public.public_wages_by_node + r.public.purchases_by_node)
        assert change.tolist() == (r.node_money - before).tolist()
        assert int(r.public.public_wages_by_node.sum()) == r.public.public_wages
        # final-review Minor 3: UI and assistance by node sum to the node's welfare
        assert (r.public.ui_by_node + r.public.assistance_by_node).tolist() == r.welfare.tolist()
        assert int(r.public.ui_by_node.sum()) == r.public.ui_paid
        assert int(r.public.assistance_by_node.sum()) == r.public.assistance_paid
        assert not e.bank_identity_gaps().any()
        before = r.node_money
        wages += r.public.public_wages
        bought += int(r.public.purchases_by_node.sum())
    assert wages > 0 and r.public.public_employees > e.graph.n_nodes
    assert bought > 0  # purchases occur (task 4)


def test_hire_marks_paid_at_public_employer():
    e = pf_economy()
    head = int(e._public_head[0])
    a = others(e, 1, 0)[0]
    e._paid_month[a] = True
    e._hire(head, a)
    assert a in e._payroll_paid[head]


def test_public_employee_moves_without_final_pay():
    e = pf_economy()
    isolate(e)
    (w,) = staff_public(e, 0, 1)
    head = int(e._public_head[0])
    c, c2 = others(e, 2, 0, skip=(w,))
    make_firm(e, c, [c2], index=1.2)  # posts 60 > 50
    e._vacancy_target[:] = 0
    e._vacancy_target[c] = 3
    e._founded_month[c] = -5
    e._otj_pending[w] = True
    before = int(e.money[head])
    e._search_rule(w)
    assert e.employer[w] == c and e.money[head] == before
    assert e._ui_left[w] == 0  # a move: no UI
    # and a capitalist employee moves to a public employer paying more
    e._public_wage = 70
    e._vacancy_target[head] = 3
    e._otj_pending[c2] = True
    e._search_rule(c2)
    assert e.employer[c2] == head


def test_public_employee_class_and_u():
    e = pf_economy()
    hs = heads(e)
    cls = e.class_of()
    assert (cls[hs] == WORKERS).all()  # unstaffed heads are workers too
    ws = staff_public(e, 0, 2)
    cls = e.class_of()
    assert (cls[hs] == WORKERS).all() and (cls[ws] == WORKERS).all()
    assert not (cls[hs] == CAPITALISTS).any() and not (cls[hs] == UNEMPLOYED).any()
    seekers = int(np.count_nonzero((e.employer < 0) & (e.firm_type == NO_FIRM)))
    assert e._seekers() == seekers
    employees = int(np.count_nonzero(e.employer >= 0)) + len(hs)
    assert e._labour_force_u() == seekers / (seekers + employees)
    assert e._unemployed_share() == seekers / e.config.n_agents
    # attractiveness counts the public employees as employed
    att = e.attractiveness()
    residents = np.bincount(e.home, minlength=2)
    employed0 = 1 + len(ws)
    assert att[0] == employed0 / residents[0] / e.last_price[0]
    # the record: a manager is its own firm, its staff map to it
    r = e.step_month()
    assert r.agent_firm[hs].tolist() == hs
    assert all((r.agent_firm[e._staff[h]] == h).all() for h in hs)
    assert (r.agent_class[hs] == WORKERS).all()


def test_fallback_never_draws_public_head():
    e = pf_economy()
    isolate(e)
    hs = heads(e)
    a = others(e, 1, 0)[0]
    boss = others(e, 1, 1, skip=(a,))[0]
    make_firm(e, boss, rest(e, (a, boss)))
    e.money[a] = 0
    # the only free agents are a (no money) and the public heads (rich)
    for _ in range(20):
        e._search_fallback(a, 1.0)
        e._hiring_rule(a)
        e._found_state_firm(a)
    assert e.employer[a] == -1
    assert all(e.firm_type[h] == PUBLIC and not e._staff[h] for h in hs)


# ----- S3: every founding ends UI (task 2 minors) -------------------------------------------


def _one_free_founder(e: Economy):
    """a (a seeker, no money) and c (rich, laid off with UI) the only free non-public agents."""
    isolate(e)
    a, c, boss, w = others(e, 4, 0)
    make_firm(e, boss, [w, c])
    e._fire(boss, c, "layoff")
    assert e._ui_left[c] == 6
    make_firm(e, boss, rest(e, (a, c, boss, w)))
    e.money[a] = 0
    e.money[boss] = 0
    for x in e._staff[boss]:
        e.money[x] = 0
    return a, c


def test_h1_founder_ends_ui():
    e = pf_economy()
    a, c = _one_free_founder(e)
    e._hiring_rule(a)
    assert e.employer[a] == c and e.firm_type[c] == CAPITALIST and e._ui_left[c] == 0


def test_fallback_founder_ends_ui():
    e = pf_economy()
    a, c = _one_free_founder(e)
    e._search_fallback(a, 1.0)
    assert e.employer[a] == c and e.firm_type[c] == CAPITALIST and e._ui_left[c] == 0


def test_state_manager_ends_ui():
    econ, money, banking, _ = arm_config("capital")
    graph = build_graph(2, "random", np.random.default_rng([0, 0]), density=DENSITY)
    e = Economy(EconomyConfig(n_agents=120, **econ), graph, np.random.default_rng([0, 1]),
                PF_POLICY, system=SystemConfig(firm_type_weights=(0.5, 0.0, 0.5)),
                money_config=money, banking=banking, capital=BOOKS_ARM,
                survival=SurvivalConfig(**BOOKS_SWITCHES))
    a, c = _one_free_founder(e)
    e._found_state_firm(a)
    assert e.firm_type[c] == STATE and e.employer[a] == c and e._ui_left[c] == 0


# ----- identities with a public employer ----------------------------------------------------


def test_budget_calls_annual_budget():
    e = pf_economy()
    e._intake_window.extend([5, 6, 8])
    assert e._budget() == annual_budget([5, 6, 8]) == 6  # an empty treasury releases nothing
    e.treasury = 3600  # spec Amendment 1: plus the release of the balance
    assert e._budget() == 6 + budget_release(3600, PF_POLICY.budget_release) == 6 + 100
