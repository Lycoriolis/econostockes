"""Public finance, task 2: separations, unemployment insurance, assistance and the annual
budget (`PolicyConfig.public_finance`)."""

import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY, income_tax
from econostockes.public_finance import annual_budget, budget_release
from econostockes.record import PublicRecord, SurvivalRecord
from econostockes.survival import SurvivalConfig
from econostockes.system import CAPITALIST, NO_FIRM, PUBLIC, SYSTEMS
from experiments.money.capital_a import arm_config
from experiments.money.money_smoke import DENSITY
from fingerprint_util import BOOKS_ARM, BOOKS_SWITCHES, PLAN_A_FIELDS
from test_survival_checks import PLAN_B_ON, _check_pool

PF_POLICY = replace(MIXED_ECONOMY_POLICY, public_finance=True)


def pf_economy(seed: int = 0, n_agents: int = 120, n_nodes: int = 2, policy=PF_POLICY,
               **extra) -> Economy:
    """The books arm (`fingerprint_util.BOOKS_SWITCHES` on `BOOKS_ARM`) under `policy`."""
    econ, money, banking, _ = arm_config("capital")
    graph = build_graph(n_nodes, "random", np.random.default_rng([seed, 0]), density=DENSITY)
    return Economy(EconomyConfig(n_agents=n_agents, **econ), graph,
                   np.random.default_rng([seed, 1]), policy,
                   system=SYSTEMS["capitalism"], money_config=money, banking=banking,
                   capital=BOOKS_ARM, survival=SurvivalConfig(**{**BOOKS_SWITCHES, **extra}))


def make_firm(e: Economy, head: int, workers, index: float = 1.0) -> None:
    """`head` runs a capitalist firm posting round(index x 50) and employing `workers`."""
    e.firm_type[head] = CAPITALIST
    e.wage_index[head] = index
    for w in workers:
        e._hire(head, w)


def isolate(e: Economy, money: int = 10**6) -> None:
    """Every agent rich (no one passes the asset test) and no assistance level yet."""
    e.money[:] = money
    e._pub_assist = 0


def no_public(e: Economy) -> None:
    """Remove the public employers (task 3), so that only UI and assistance are due."""
    for h in e._public_head.tolist():
        if h >= 0:
            e.firm_type[h] = NO_FIRM
    e._public_head[:] = -1


def net(amount: int) -> int:
    return amount - income_tax(amount, PF_POLICY)


# ----- Task 1 minors ------------------------------------------------------------------------


def test_pro_rata_no_division_by_zero():
    from econostockes.public_finance import pro_rata

    assert pro_rata(np.array([0, 0]), -5).tolist() == [0, 0]
    assert pro_rata(np.array([0, 0]), 0).tolist() == [0, 0]


def test_government_spending_default_not_a_plan_a_field():
    assert SurvivalRecord.__dataclass_fields__["government_spending"].default == 0
    assert "government_spending" not in PLAN_A_FIELDS


# ----- configuration ------------------------------------------------------------------------


def test_public_finance_needs_wage_search():
    econ, money, banking, _ = arm_config("capital")
    graph = build_graph(2, "random", np.random.default_rng([0, 0]), density=DENSITY)
    with pytest.raises(ValueError, match="wage_search"):
        Economy(EconomyConfig(n_agents=40, **econ), graph, np.random.default_rng([0, 1]),
                PF_POLICY, system=SYSTEMS["capitalism"], money_config=money, banking=banking,
                survival=SurvivalConfig(record_survival=True))


def test_every_fire_call_names_a_kind():
    pkg = Path(__file__).parents[2].joinpath("src/econostockes")
    src = "\n".join(p.read_text() for p in sorted(pkg.glob("*economy*.py")))
    calls = re.findall(r"self\._fire\(([^()]*(?:\([^()]*\)[^()]*)*)\)", src)
    assert len(calls) >= 6
    for args in calls:
        assert re.search(r',\s*"(layoff|closure|distress|quit|move|coop|founder|death)"\s*$',
                         args), args


def test_unknown_kind_raises():
    e = pf_economy()
    make_firm(e, 0, [1])
    with pytest.raises(ValueError):
        e._fire(0, 1, "holiday")


# ----- setting and ending UI ------------------------------------------------------------------


def test_layoff_gets_ui():
    e = pf_economy()
    isolate(e)
    make_firm(e, 0, [1, 2])
    e._fire(0, 1, "layoff")
    assert (e._ui_amount[1], e._ui_left[1], e._ui_base[1]) == (25, 6, 50)
    e.treasury = 10**6
    for month in range(6):
        before = int(e.money[1])
        e._agent_welfare[:] = 0
        e._public_finance_step()
        assert e._agent_welfare[1] == 25
        assert int(e.money[1]) - before == net(25)  # taxed as income like a wage
        assert e._ui_left[1] == 5 - month
    # UI has run out: assistance, if poor
    e._pub_assist = 10
    e.money[1] = 0
    e._agent_welfare[:] = 0
    e._public_finance_step()
    assert e._agent_welfare[1] == 10 and e.money[1] == 10  # assistance is untaxed
    r = e._public_record()
    assert (r.ui_paid, r.assistance_paid, r.ui_recipients, r.assist_recipients) == (0, 10, 0, 1)


def test_quit_gets_no_ui():
    e = pf_economy()
    make_firm(e, 0, [1, 2, 3])
    e._fire(0, 1, "quit")
    e._fire(0, 2)  # no kind: no UI change
    e._fire(0, 3, "founder")
    assert not e._ui_left[[1, 2, 3]].any() and not e._ui_amount[[1, 2, 3]].any()


def test_job_to_job_no_ui():
    e = pf_economy()
    make_firm(e, 0, [1])
    make_firm(e, 5, [6])
    e._fire(0, 1, "move")
    e._hire(5, 1)
    assert e._ui_left[1] == 0 and e._ui_amount[1] == 0


def test_closure_staff_get_ui():
    e = pf_economy()
    isolate(e)
    make_firm(e, 0, [1, 2], index=0.8)  # posted 40
    e._firm_founded(0)
    e._close_firm(0, "distress_wage")
    assert e._ui_left[[1, 2]].tolist() == [6, 6]
    assert e._ui_amount[[1, 2]].tolist() == [20, 20]
    assert e._ui_left[0] == 0 and e._ui_amount[0] == 0  # the former owner


def test_former_owner_no_ui():
    e = pf_economy()
    make_firm(e, 0, [1])
    e._firm_founded(0)
    e._close_firm(0, "solvent_loss")
    assert e._ui_left[0] == 0 and e.firm_type[0] == NO_FIRM
    # a head is never a separating worker: no UI even if asked
    make_firm(e, 3, [4])
    e.employer[3] = 7  # malformed on purpose: an owner of its own firm
    e._staff[7].append(3)
    e._separation(3, "layoff")
    assert e._ui_left[3] == 0


def test_hire_ends_ui():
    e = pf_economy()
    isolate(e)
    make_firm(e, 0, [1, 2])
    e._fire(0, 1, "layoff")
    e._hire(0, 1)
    assert e._ui_left[1] == 0
    e.treasury = 10**6
    e._public_finance_step()
    assert e._agent_welfare[1] == 0


def test_founding_ends_ui():
    e = pf_economy(**PLAN_B_ON)
    isolate(e)
    make_firm(e, 0, [1, 2])
    e._fire(0, 1, "layoff")
    assert e._ui_left[1] == 6
    e._occupational_found(1)
    assert e._ui_left[1] == 0 and e.firm_type[1] == CAPITALIST


def test_heir_does_not_inherit_ui():
    e = pf_economy()
    make_firm(e, 0, [1, 2])
    e._fire(0, 1, "layoff")
    e._die(1)
    assert (e._ui_left[1], e._ui_amount[1], e._ui_base[1]) == (0, 0, 0)
    e._die(2)  # an employee's death is no layoff
    assert e._ui_left[2] == 0 and e.employer[2] == -1


def test_relayoff_restarts_ui():
    e = pf_economy()
    isolate(e)
    make_firm(e, 0, [1, 2])
    make_firm(e, 5, [6], index=1.2)  # posted 60
    e._fire(0, 1, "layoff")
    e.treasury = 10**6
    e._public_finance_step()
    e._public_finance_step()
    assert e._ui_left[1] == 4
    e._hire(5, 1)
    e._fire(5, 1, "layoff")
    assert (e._ui_left[1], e._ui_amount[1], e._ui_base[1]) == (6, 30, 60)
    # laid off twice without a rehire in between restarts as well
    e._hire(0, 1)
    e._fire(0, 1, "layoff")
    assert (e._ui_left[1], e._ui_amount[1]) == (6, 25)


def test_quit_after_rehire_no_ui():
    e = pf_economy()
    isolate(e)
    make_firm(e, 0, [1, 2])
    make_firm(e, 5, [6])
    e._fire(0, 1, "layoff")
    e._hire(5, 1)
    e._fire(5, 1, "move")
    assert e._ui_left[1] == 0
    e.treasury = 10**6
    e._public_finance_step()
    assert e._agent_welfare[1] == 0


# ----- assistance, funding and the budget ---------------------------------------------------


def test_assistance_asset_test():
    e = pf_economy()
    isolate(e)
    e._pub_assist = 10  # the test is money < 3 x 10
    e.money[1], e.money[2], e.money[3] = 29, 30, 31
    assert e._assist_eligible()[[1, 2, 3]].tolist() == [True, False, False]
    e.treasury = 10**6
    e._public_finance_step()
    assert e._agent_welfare[[1, 2, 3]].tolist() == [10, 0, 0]
    assert int(e._agent_welfare.sum()) == 10


def test_assistance_level_published_at_6c():
    e = pf_economy()
    recs = run(e, 3)
    w = e._wbar_all()
    assert not np.isnan(w)
    from econostockes.public_finance import assistance

    assert e._pub_assist == assistance(e._after_tax(w), PF_POLICY.assist_share)
    assert all(isinstance(r.public, PublicRecord) for r in recs)


def test_shortfall_pro_rata():
    e = pf_economy()
    isolate(e)
    no_public(e)  # the joint split with the public payroll: test_public_employer
    make_firm(e, 0, [1, 2, 3, 4])
    for w in (1, 2, 3):
        e._fire(0, w, "layoff")
    e.treasury = 30  # dues 75, reserve 0 (no state firm)
    assert e._reserve_target() == 0
    total = e.total_money()
    e._public_finance_step()
    r = e._public_record()
    assert e._agent_welfare[[1, 2, 3]].tolist() == [10, 10, 10]
    assert r.ui_paid == 30 and r.shortfall == 45 and r.ui_recipients == 3
    # the UI tax returns to the treasury; never below 0; money conserved
    assert e.treasury == 3 * income_tax(10, PF_POLICY) >= 0
    assert e.total_money() == total
    assert e._ui_left[[1, 2, 3]].tolist() == [5, 5, 5]  # a cut month still counts
    # floors only: the leftover coin stays in the treasury
    e.treasury = 31
    e._public_finance_step()
    assert e._agent_welfare[[1, 2, 3]].tolist() == [20, 20, 20]  # 10 more each
    assert e.treasury == 1 + 3 * income_tax(10, PF_POLICY)  # 1 coin kept, plus the UI tax


def _release(e: Economy) -> int:
    """Spec Amendment 1: the release term of the budget, from the treasury now."""
    return budget_release(int(e.treasury) - e._reserve_target(), e.policy.budget_release)


def test_budget_first_year():
    """B = the mean intake over the months available (0 at month 0) + the release of the
    treasury balance (spec Amendment 1)."""
    e = pf_economy()
    assert e._budget() == _release(e)  # window empty at month 0
    r = e.step_month()
    assert r.public is not None and r.public.budget == e._budget()
    assert r.public.intake == int(r.taxes.sum()) + sum(
        int(b.month.bank_tax) for b in e.banks)
    assert e._budget() == annual_budget([r.public.intake]) + _release(e)
    intakes = [r.public.intake]
    released = 0
    for _ in range(14):
        r = e.step_month()
        intakes.append(r.public.intake)
        assert e._budget() == annual_budget(intakes) + _release(e)
        assert e._budget_release() == _release(e)
        released += r.public.budget_release_paid
    assert released > 0


def test_budget_release_policy():
    e = pf_economy()
    e._intake_window.extend([900] * 12)
    e.treasury = 36_035
    assert e._reserve_target() == 0  # no state firm
    assert e._budget() == 900 + 1000
    e0 = pf_economy(policy=replace(PF_POLICY, budget_release=0.0))
    e0._intake_window.extend([900] * 12)
    e0.treasury = 36_035
    assert e0._budget() == 900
    e12 = pf_economy(policy=replace(PF_POLICY, budget_release=1 / 12))
    e12.treasury = 36_035
    assert e12._budget() == 36_035 // 12
    e.treasury = 0
    assert e._budget() == 900


def test_month_zero_entitlements_paid_from_treasury():
    e = pf_economy()
    isolate(e)
    no_public(e)
    make_firm(e, 0, [1, 2])
    e._fire(0, 1, "layoff")
    e.treasury = 100
    assert annual_budget(e._intake_window) == 0 and e._budget() == 100 // 36
    e._public_finance_step()
    assert e._agent_welfare[1] == 25  # B does not cap entitlements


@pytest.mark.parametrize("seed", [0, 1])
def test_identities_with_public_finance(seed):
    e = pf_economy(seed, n_agents=300, n_nodes=4, **PLAN_B_ON)
    ui = assist = shortfall = 0
    staffed = wages = 0
    k = e.graph.n_nodes
    for _ in range(36):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0 and e.firm_cash_gap() == 0
        assert (e.money >= 0).all() and e.treasury >= 0
        _check_pool(e, r)
        assert e._pool["capitalist_wages"] == e._wage_bill  # public wages are not in it
        p = r.public
        assert int(r.agent_welfare.sum()) == int(r.welfare.sum()) == p.ui_paid + p.assistance_paid
        # government purchases (task 4): spent = paid at step 9 - refunded at clearing
        assert r.survival.government_spending == p.purchases_paid - p.purchases_refunded
        assert int(p.purchases_by_node.sum()) == r.survival.government_spending
        # the public employer (task 3): one per node, managers included in the headcount
        assert np.count_nonzero(r.firm_type == PUBLIC) == k
        assert p.public_employees == int(p.public_staff_by_node.sum()) >= k
        assert int(r.firm_sold[r.firm_type == PUBLIC].sum()) == 0
        staffed = max(staffed, p.public_employees - k)
        wages += p.public_wages
        ui += p.ui_paid
        assist += p.assistance_paid
        shortfall += p.shortfall
    assert ui > 0 and assist > 0
    assert staffed > 0 and wages > 0  # public employment exists


# ----- off: bit-identical ---------------------------------------------------------------------


def test_off_unchanged():
    e = pf_economy(policy=MIXED_ECONOMY_POLICY)
    recs = run(e, 3)
    assert all(r.public is None for r in recs)
    assert not e._ui_left.any() and not e._ui_amount.any()
    assert sum(int(r.welfare.sum()) for r in recs) > 0  # pooled welfare still pays


@pytest.mark.slow
def test_off_matches_plan_b_fingerprints():
    from fingerprint_util import books_fingerprint
    from test_survival_b_pins import BOOKS_FINGERPRINT_09ca88c, FOUNDING_FINGERPRINT

    assert books_fingerprint() == BOOKS_FINGERPRINT_09ca88c
    assert books_fingerprint(**PLAN_B_ON) == FOUNDING_FINGERPRINT
