"""Dormancy and the net-worth exit rule (capital plan A, task 5; decision 1, spec 4b-c, e, f).

Under `exit_rule="net_worth"` a capitalist firm whose last worker goes stays dormant (type, birth
month, windows and debt kept). At step 10b, heads in index order, it closes for the first cause
that applies: a line default this month, net worth below the floor, a voluntary exit after
`exit_patience` loss months with a positive liquidation value, or more than `dormancy_max`
months dormant."""

import dataclasses

import numpy as np
import test_causal_checks as tcc
from econostockes.capital import EXIT_CAUSES, CapitalConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.record import UNEMPLOYED, WORKERS
from econostockes.system import CAPITALIST, NO_FIRM, STATE
from experiments.money.money_smoke import DENSITY
from experiments.money.several_banks import arm_config
from test_capital_helpers import BASE_ARM, base_economy

NET_WORTH = {"exit_rule": "net_worth"}


def _firm(e, head, staff, founded):
    e.firm_type[head] = CAPITALIST
    e._founded_month[head] = founded
    for w in staff:
        e._hire(head, w)


def _dormant(e, head=0, worker=1, founded=0):
    """A capitalist firm of `head` whose only worker goes: dormant."""
    _firm(e, head, [worker], founded)
    e._fire(head, worker)


def _month_end(e, wages=None):
    """Step 10b of a month with no sales (`wages` paid per head), then the counter moves on."""
    e._agent_revenue[:] = 0
    e._agent_wages_paid[:] = 0
    e._firm_interest_paid[:] = 0
    for head, w in (wages or {}).items():
        e._agent_wages_paid[head] = w
    e._firm_month_end()
    e.month += 1
    e._defaulted[:] = False


def _causes(e):
    return [(head, cause) for head, _, _, cause, _ in e._exits]


def _types_economy(seed=1):
    """The base with firm types (`tcc.FIRM_TYPES`) and `monthly_payroll` off (ruling S10)."""
    econ, money, banking = arm_config(BASE_ARM)
    econ = {**econ, "monthly_payroll": False}
    graph = build_graph(4, "random", np.random.default_rng([seed, 0]), density=DENSITY)
    return Economy(EconomyConfig(n_agents=300, **econ), graph, np.random.default_rng([seed, 1]),
                   MIXED_ECONOMY_POLICY, system=tcc.FIRM_TYPES, money_config=money,
                   banking=banking, capital=CapitalConfig(**NET_WORTH))


def test_last_worker_leaves_firm_dormant():
    e = base_economy(1, **NET_WORTH)
    _dormant(e, founded=0)
    assert e.firm_type[0] == CAPITALIST
    assert e._founded_month[0] == 0
    assert not e._firm_owner[0]
    assert e.class_of()[0] == UNEMPLOYED
    assert e.employer[1] == -1
    assert e._exits == []
    # Wright's rule ends it
    e = base_economy(1, record_firms=True)
    _dormant(e, founded=0)
    assert e.firm_type[0] == NO_FIRM
    assert _causes(e) == [(0, "last_worker")]


def test_dormant_firm_rehires_as_same_firm():
    e = _types_economy()
    head, a = 0, 4  # both at node 0
    assert e.home[head] == e.home[a]
    _dormant(e, head, 1, founded=0)
    e.month = 3
    e.money[:] = 0
    e.money[head] = 1000  # the only candidate with weight
    state = e.rng.bit_generator.state
    e._hiring_rule(a)
    assert e._staff[head] == [a] and e._firm_owner[head]
    assert e.firm_type[head] == CAPITALIST
    assert e._founded_month[head] == 0  # no `_firm_founded`
    assert e._exits == []
    ref = np.random.default_rng()
    ref.bit_generator.state = state
    ref.integers(1000 * e._reach_weights[1])  # H1's draw of c, and nothing else
    assert e.rng.bit_generator.state == ref.bit_generator.state


def test_dormancy_limit_closes():
    e = base_economy(1, dormancy_max=2, **NET_WORTH)
    _dormant(e, founded=0)
    for months in (1, 2):
        _month_end(e)
        assert e._dormant_months[0] == months
        assert e.firm_type[0] == CAPITALIST and e._exits == []
    _month_end(e)
    assert e.firm_type[0] == NO_FIRM
    assert e._exits == [(0, 0, 2, "dormant", CAPITALIST)]
    assert e._dormant_months[0] == 0


def test_line_default_closes_firm():
    e = base_economy(1, **NET_WORTH)
    _firm(e, 0, [1, 2], founded=0)
    e.money[0] = 1000
    e._lend_firm(0, 0, 50)
    e._firm_default(0, ban=True, b=0)
    _month_end(e)
    assert _causes(e) == [(0, "default")]
    assert e.firm_type[0] == NO_FIRM and not e._firm_owner[0]
    assert e.employer[1] == -1 and e.employer[2] == -1 and e._staff[0] == []
    # under monthly payroll the unpaid staff got their final pay (W1's draw, cash enough)
    assert e._agent_wage_income[1] >= 10 and e._agent_wage_income[2] >= 10


def test_negative_net_worth_closes_firm():
    for founded in (0, 2):  # an older firm, and one founded this month
        e = base_economy(1, **NET_WORTH)
        e.month = 2
        _firm(e, 0, [1], founded=founded)
        e.banks[e.deposit_bank[0]].lend_household(0, 40, 0, 12)
        e.money[0] = 10
        assert e._net_worth(0) == -30
        _month_end(e)
        assert _causes(e) == [(0, "bankrupt")]
        assert e.firm_type[0] == NO_FIRM
    # at the floor it carries on
    e = base_economy(1, **NET_WORTH)
    _firm(e, 0, [1], founded=0)
    e.money[0] = 0
    _month_end(e)
    assert e._exits == [] and e._firm_owner[0]


def test_voluntary_exit_needs_patience_and_positive_liquidation():
    def losing(months, money):
        e = base_economy(1, **NET_WORTH)
        _firm(e, 0, [1], founded=0)
        e.money[0] = money
        for _ in range(months):
            _month_end(e, wages={0: 10})  # profit -10 a month
        return e

    e = losing(6, 100)
    assert e._loss_months[0] == 0  # reset at the closure
    assert _causes(e) == [(0, "voluntary")]
    assert e._exits[0][2] == 5  # the sixth month end
    e = losing(5, 100)
    assert e._loss_months[0] == 5 and e._exits == [] and e._firm_owner[0]
    e = losing(8, 0)  # liquidation value 0: it keeps going
    assert e._loss_months[0] == 8 and e._exits == [] and e._firm_owner[0]
    # a profitable month resets the count
    e = losing(5, 100)
    e._agent_revenue[:] = 0
    e._agent_revenue[0] = 100
    e._firm_month_end()
    assert e._loss_months[0] == 0


def test_heir_keeps_dormant_firm():
    e = base_economy(1, **NET_WORTH)
    _dormant(e, founded=0)
    _month_end(e)
    assert e._dormant_months[0] == 1
    e._die(0)
    assert e.firm_type[0] == CAPITALIST and e._founded_month[0] == 0
    assert e._dormant_months[0] == 1
    assert e._exits == []
    _month_end(e)
    assert e._dormant_months[0] == 2 and e._exits == []


def test_dormant_owner_employed_elsewhere():
    e = base_economy(1, dormancy_max=1, **NET_WORTH)
    _dormant(e, founded=0)
    e.money[0] = 1000
    _firm(e, 5, [0], founded=0)  # the dormant owner takes a job at firm 5
    assert e.class_of()[0] == WORKERS
    # never drawn as hirer while employed: it is the only agent with money
    e.money[:] = 0
    e.money[0] = 1000
    e._hiring_rule(4)
    assert e._staff[0] == [] and e.employer[4] == -1
    _month_end(e)
    assert e._exits == []
    _month_end(e)
    assert _causes(e) == [(0, "dormant")]
    assert e.firm_type[0] == NO_FIRM and e.employer[0] == 5
    assert e.class_of()[0] == WORKERS


def test_dormant_owner_does_not_migrate():
    e = base_economy(1, **NET_WORTH)
    e.config = dataclasses.replace(e.config, mobility=1.0)
    _dormant(e, founded=0)
    assert len(e.graph.neighbors[e.home[0]])
    state = e.rng.bit_generator.state
    e._migration_rule(0)
    assert e.rng.bit_generator.state == state and e.home[0] == 0
    e._migration_rule(4)  # an unemployed agent at the same node does draw
    assert e.rng.bit_generator.state != state


def test_state_firm_never_takes_a_dormant_head():
    # ruling S11: a state firm's manager is not drawn from heads of a (dormant) firm
    e = _types_economy()
    assert e.system.firm_type_weights[STATE] > 0
    _dormant(e, 0, 1, founded=0)
    a, free = 4, 9
    e.employer[:] = free
    e.employer[[0, a, free]] = -1
    for _ in range(20):
        e._found_state_firm(a)
        assert e.firm_type[0] == CAPITALIST and e.firm_type[free] == STATE
        e._fire(free, a)
        e.employer[a] = -1


def test_exit_rule_month_keeps_identities():
    e = base_economy(2, **NET_WORTH)
    causes = set()
    for _ in range(6):
        r = e.step_month()
        assert e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        causes |= {x[3] for x in r.capital.exits}
        dormant = (e.firm_type == CAPITALIST) & ~e._firm_owner
        assert r.capital.dormant == int(dormant.sum())
    assert causes <= set(EXIT_CAUSES) - {"last_worker", "dissolved"}
