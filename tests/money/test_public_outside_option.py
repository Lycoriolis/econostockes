"""Public finance, task 5: the outside option reads each agent's own entitlement (spec "The
outside option", preflight S5, N2, N10, N11, B1). w-bar per node counts the public employees at
the public wage; an owner deciding to close counts assistance by the asset test on its money
after closing and never UI; a jobless agent deciding to found counts its own UI, else the
assistance it passes the test for; an employee, public ones included, its own net wage. Off,
nothing changes."""

import numpy as np
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import CAPITALIST, NO_FIRM, PUBLIC
from test_public_employer import others, staff_public
from test_public_finance_benefits import make_firm, pf_economy
from test_survival_learning import _belief
from test_survival_owner import _firm

FOUNDING_SWITCHES = dict(working_owner=True, firm_types=True, learning_exit=True,
                         customer_capital=True, occupational_founding=True)


def _economy(policy=None, **kw):
    """The books arm with the plan B switches on, under public finance unless `policy`."""
    extra = {**FOUNDING_SWITCHES, **kw}
    return pf_economy(**extra) if policy is None else pf_economy(policy=policy, **extra)


def _owner(e, cash=0, money=0):
    """A capitalist owner at node 0 with one hire (founded three months ago), belief 35,
    price index 1, labour-force u 0.1, deposit rates 0, the 6c statistics published and an
    assistance level of 10 (asset test: money < 30)."""
    head, worker = others(e, 2, node=0)
    _firm(e, head, [worker], cash=cash, money=money, index=1.0)
    _belief(e, head, 35.0)
    e.price_index = 1.0
    e._labour_force_u = lambda: 0.1
    e._welfare_share = 0
    e._publish_stats()
    e._pub_assist = 10
    for bank in e.banks:
        bank.deposit_rate = 0.0
    return head


def _between(e, head, low, high):
    """Set the owner's h_i so that owning lies halfway between `low` and `high`."""
    node = int(e.home[head])
    w = e._after_tax(float(e._pub_wage[node])) * (1 - e._pub_u)
    profit = e._expected_profit(head)
    e._owner_h[head] = ((low + high) / 2 - profit) / w
    own = e._owning_value(profit, float(e._owner_h[head]), node)
    assert low < own < high


# ----- w-bar ---------------------------------------------------------------------------------


def test_wbar_includes_public():
    e = _economy()
    e._public_wage = 40
    a, b, c = others(e, 3, node=0)
    make_firm(e, a, [b, c])  # posts 50, two staff
    staff_public(e, 0, 1)  # the manager and one employee at 40
    e._publish_stats()
    assert e._pub_wage[0] == (2 * 50 + 2 * 40) / 4 == e._local_mean_wage_all([0])
    assert e._local_mean_wage([0]) == 50  # the private mean is unchanged
    # a node with public staff only: the public wage
    assert e._pub_wage[1] == 40
    # a node with neither: the fallback of `_local_mean_wage` (the economy's private mean)
    head = int(e._public_head[1])
    e.firm_type[head] = NO_FIRM
    e._public_head[1] = -1
    e._publish_stats()
    assert e._pub_wage[1] == e._local_mean_wage([1]) == 50


def test_outside_u_counts_public():
    e = _economy()
    e._publish_stats()
    seekers = int(np.count_nonzero((e.employer < 0) & (e.firm_type == NO_FIRM)))
    employees = int(np.count_nonzero((e.employer >= 0) & (e.firm_type == NO_FIRM)))
    managers = int(np.count_nonzero(e.firm_type == PUBLIC))
    assert managers == e.graph.n_nodes
    assert e._pub_u == seekers / (seekers + employees + managers)
    before = e._pub_u
    staff_public(e, 0, 3)  # three seekers become public employees
    e._publish_stats()
    assert e._pub_u == (seekers - 3) / (seekers + employees + managers) < before


# ----- employees -----------------------------------------------------------------------------


def test_public_employee_outside_income():
    e = _economy()
    e._public_wage = 40
    (w,) = staff_public(e, 0, 1)
    assert e._outside_income(w) == e._after_tax(40.0) > 0
    # with a positive outside income a public employee does not found on a thin prospect
    e.money[w] = 10**6
    e._found_profit[:] = 0.0
    e._owner_h[w] = 0.5
    assert not e._considers_founding(w)


# ----- an owner deciding to close ------------------------------------------------------------


def test_owner_exit_no_ui():
    e = _economy()
    head = _owner(e, money=10**6)
    e._ui_left[head] = 6  # never counted for an owner
    e._ui_amount[head] = 1_000
    node = int(e.home[head])
    no_job = e._after_tax(float(e._pub_wage[node])) * (1 - e._pub_u)
    assert e._closing_income(head) == no_job
    _between(e, head, no_job - 1.0, no_job)
    assert e._learning_exit(head)
    _between(e, head, no_job, no_job + 1.0)
    assert not e._learning_exit(head)  # UI would have made it close


def test_owner_exit_assistance_by_asset_test():
    e = _economy()
    head = _owner(e, money=29)  # 29 + L 0 < 3 x 10: passes
    node = int(e.home[head])
    no_job = e._after_tax(float(e._pub_wage[node])) * (1 - e._pub_u)
    with_assist = no_job + e._pub_u * 10
    assert e._book_liquidation(head) == 0
    assert e._closing_income(head) == with_assist
    _between(e, head, no_job, with_assist)
    assert e._learning_exit(head)
    e.money[head] = 30  # fails the test
    assert e._closing_income(head) == no_job
    assert not e._learning_exit(head)


def test_owner_exit_reads_money_after_liquidation():
    e = _economy()
    head = _owner(e, cash=1_000, money=0)  # little money, a large positive L
    node = int(e.home[head])
    no_job = e._after_tax(float(e._pub_wage[node])) * (1 - e._pub_u)
    liquidation = e._book_liquidation(head)
    assert liquidation >= 30
    assert e._closing_income(head) == no_job  # money after closing fails the test: A = 0
    # the same owner with nothing to liquidate passes it
    e.firm_cash[head] = 0
    assert e._book_liquidation(head) == 0
    assert e._closing_income(head) == no_job + e._pub_u * 10


# ----- a jobless agent deciding to found -----------------------------------------------------


def test_founder_gives_up_ui():
    e = _economy()
    e._publish_stats()
    for bank in e.banks:
        bank.deposit_rate = 0.0
    (a,) = [x for x in others(e, 40, node=0) if e.employer[x] < 0][:1]
    node = int(e.home[a])
    e._pub_u = 0.5
    e._pub_assist = 10
    no_job = e._after_tax(float(e._pub_wage[node])) * 0.5
    # its own UI, net of the tax it bears (N2)
    e.money[a] = 10**6
    e._ui_left[a], e._ui_amount[a] = 3, 25
    ui = e._after_tax(25.0)
    assert e._outside_income(a) == no_job + 0.5 * ui
    # founding when owning lies between not owning without and with UI
    e._owner_h[a] = 0.5
    e._found_profit[node] = no_job + 0.25 * ui - 0.5 * no_job
    assert not e._considers_founding(a)  # it gives up its UI: stays
    e._ui_left[a] = 0
    assert e._outside_income(a) == no_job  # rich: no assistance
    assert e._considers_founding(a)
    # no UI left, money under the asset test: the assistance level (untaxed)
    e.money[a] = 29
    assert e._outside_income(a) == no_job + 0.5 * 10
    # UI comes first even when the money would pass the test
    e._ui_left[a] = 1
    assert e._outside_income(a) == no_job + 0.5 * ui


# ----- pooled ------------------------------------------------------------------------------


def test_pooled_outside_unchanged():
    e = _economy(policy=MIXED_ECONOMY_POLICY)
    assert not e._pf_on and not (e.firm_type == PUBLIC).any()
    head = _owner(e, cash=1_000, money=0)
    e._pub_b = 7
    e._ui_left[head] = 6
    e._ui_amount[head] = 1_000
    node = int(e.home[head])
    assert e._closing_income(head) == e._jobless_income(node)
    for n in range(e.graph.n_nodes):
        assert e._pub_wage[n] == e._local_mean_wage([n])
    (a,) = [x for x in others(e, 40, node=0) if e.employer[x] < 0][:1]
    e._ui_left[a], e._ui_amount[a] = 3, 25
    assert e._outside_income(a) == e._jobless_income(node)
    assert e.firm_type[head] == CAPITALIST
