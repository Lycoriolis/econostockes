"""Bit-identity guards of the survival switches, and the survival records."""

import sys
from dataclasses import replace
from functools import partial

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.capital import BOOK_EXIT_CAUSES, CapitalConfig
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.money import MoneyConfig
from econostockes.policy import PolicyConfig
from econostockes.record import SurvivalRecord
from econostockes.survival import SurvivalConfig
from econostockes.system import PUBLIC
from experiments.money.several_banks import arm_config
from test_capital_checks import PINS
from test_capital_helpers import BASE_ARM
from test_survival_helpers import CAPITAL_ARM, run_hash_survival, survival_economy

# Pinned at 75fe72e (the survival plan's base commit), before any change of the survival plan:
# `run_hash_capital` of the layer2_banks5 arm's money, economy keywords and banking with
# `CapitalConfig(smooth_firing=True, exit_rule="net_worth", capital_enabled=True)`.
# recomputed after the logic review's wear carry (finding 3.1, 2026-12-09)
FINGERPRINT_CAPITAL_ARM = "677956331958e0ef440d5f97fc490a45f2b4045f7c95d32c3822ae6a9c222be2"
_CAPITAL_PIN = CapitalConfig(smooth_firing=True, exit_rule="net_worth", capital_enabled=True)

PER_HEAD = ("posted_wage", "vacancies", "hires", "draws", "injected", "equity", "buffer",
            "undrawn", "outlays")
INT_SCALARS = ("searching_unemployed", "vacancies_total", "job_to_job", "arrears_quits",
               "foundings", "raises", "cuts", "recoveries", "firm_cash_gap")
# The profit-pool terms (task 11) are filled whenever the survival config records.
POOL = ("profit", "owner_spending", "investment", "nonowner_net_saving", "noncapitalist_revenue",
        "government_spending")
FLOAT_SCALARS = ("u_star", "vu")


def _six_pins(survival):
    """`test_capital_checks.PINS` (no capital) and `FINGERPRINT_CAPITAL_ARM` with `survival`
    passed to every economy."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tcc, "Economy", partial(Economy, survival=survival))
        seed7 = tcc._fingerprints(EconomyConfig(n_agents=600), MoneyConfig())
        money = MoneyConfig(**tcc.BANK)
        bank_on = tcc.run_hash(money, {})
        deaths = tcc.run_hash(money, {}, policy=tcc.DEATH_POLICY, system=tcc.FIRM_TYPES)
    econ, money, banking = arm_config(BASE_ARM)
    base = run_hash_survival(money, econ, banking, survival=survival)
    arm = run_hash_survival(money, econ, banking, _CAPITAL_PIN, survival)
    return (*seed7, bank_on, deaths, base, arm)


@pytest.mark.slow
def test_capital_arm_pin_without_survival():
    econ, money, banking = arm_config(BASE_ARM)
    assert run_hash_survival(money, econ, banking, _CAPITAL_PIN) == FINGERPRINT_CAPITAL_ARM


@pytest.mark.slow
def test_default_survival_matches_every_pin():
    expected = (*PINS, FINGERPRINT_CAPITAL_ARM)
    assert _six_pins(SurvivalConfig()) == expected
    assert _six_pins(None) == expected


@pytest.mark.slow
def test_record_survival_changes_records_only():
    assert _six_pins(SurvivalConfig(record_survival=True)) == (*PINS, FINGERPRINT_CAPITAL_ARM)


def test_no_survival_record_by_default():
    e = survival_economy(0, n_agents=40, n_nodes=2)
    assert all(r.survival is None for r in run(e, 2))


def test_survival_record_shapes():
    e = survival_economy(1, n_agents=40, n_nodes=2, record_survival=True)
    n = e.config.n_agents
    for r in run(e, 3):
        s = r.survival
        assert isinstance(s, SurvivalRecord)
        for name in PER_HEAD:
            a = getattr(s, name)
            assert a.shape == (n,) and a.dtype == np.int64 and not a.any(), name
        assert s.reservation.shape == (n,) and s.reservation.dtype == np.float64
        assert np.isnan(s.reservation).all()
        assert s.arrears.shape == (n,) and s.arrears.dtype == np.bool_ and not s.arrears.any()
        for name in INT_SCALARS:
            assert type(getattr(s, name)) is int and getattr(s, name) == 0, name
        for name in POOL:
            assert type(getattr(s, name)) is int, name
        assert s.government_spending == 0  # public finance off (task 4)
        assert s.profit == (s.owner_spending + s.investment + s.government_spending
                            - s.nonowner_net_saving - s.noncapitalist_revenue)
        for name in FLOAT_SCALARS:
            assert type(getattr(s, name)) is float and np.isnan(getattr(s, name)), name


def test_books_exit_rule_closes_on_book_causes():
    """Under `exit_rule="books"` (task 10; ruling B1) a firm closes only for a book cause
    (`capital.BOOK_EXIT_CAUSES`), recorded in `CapitalRecord.exits`; a firm that loses its staff
    is dormant first, its dormancy counted as under "net_worth"."""
    books = CapitalConfig(record_firms=True, smooth_firing=True, exit_rule="books",
                          capital_enabled=True)
    e = survival_economy(2, n_agents=120, n_nodes=2, capital=books, firm_books=True)
    recs = run(e, 24)
    causes = {x[3] for r in recs for x in r.capital.exits}
    assert causes and causes <= set(BOOK_EXIT_CAUSES)
    assert "solvent_dormant" in causes  # dormancy beyond dormancy_max closes (review m-5)
    assert all(r.survival is not None for r in recs)
    assert e._firm_windows_on and e._exit_rule_on
    assert any(r.capital.dormant > 0 for r in recs)


# ----- task 11: profit pool and acceptance checks ---------------------------------------------

BOOKS_ARM = replace(CAPITAL_ARM, exit_rule="books")
# Every switch of layers 1-2 on (spec section 5): books with the guarantee, the adaptive u*.
EVERYTHING = dict(posted_wage=True, wage_search=True, vacancy_wages=True, rent_sharing=True,
                  firm_books=True, guarantee=True, u_star_rule="adaptive")
# Each parameter changed from its default, every switch off (ruling N15).
INERT = SurvivalConfig(search_sample=3, otj_search=0.3, reservation_decay=0.2, raise_step=0.03,
                       cut_patience=12, rent_share=0.15, u_star_months=60, equity_months=2,
                       buffer_days=62)


def _check_pool(e, r):
    """The pool identity on the record, and the independent cross-check (ruling N16): at the
    markets with goods, revenue = final spending (orders included), and final spending =
    owners' + everyone else's E1 spending + capital orders + government purchases (public
    finance task 4, preflight B4; 0 off), each classed when it was spent. The pool's
    capitalist wages are every wage paid by a head but a state firm's: without state firms
    exactly `agent_wages_paid` summed (read per head at month end, a firm that paid wages and
    ended this month is no longer a capitalist head, so the sum is over every head); with
    them at most that sum less `_state_wages` (an ended state firm's wages are cleared from
    `_state_wages` by `_end_firm`). Public wages are not among them (they are paid by the
    treasury: a public head pays none)."""
    s, p = r.survival, e._pool
    assert s.government_spending == p["government_spending"]
    assert s.profit == (s.owner_spending + s.investment + s.government_spending
                        - s.nonowner_net_saving - s.noncapitalist_revenue)
    assert p["capitalist_revenue"] + p["noncapitalist_revenue"] == p["final_spending"]
    assert p["final_spending"] == (p["owner_spending"] + p["other_spending"] + p["investment"]
                                   + p["government_spending"])
    assert r.revenue == p["final_spending"]
    if e._state_on:
        assert p["capitalist_wages"] <= int(r.agent_wages_paid.sum()) - int(e._state_wages.sum())
    else:
        assert p["capitalist_wages"] == int(r.agent_wages_paid.sum())
    assert not r.agent_wages_paid[r.firm_type == PUBLIC].any()


@pytest.mark.slow
@pytest.mark.parametrize("everything", [False, True])
def test_pool_identity_every_month(everything):
    if everything:
        e = survival_economy(0, capital=BOOKS_ARM, **EVERYTHING)
    else:
        e = survival_economy(0, record_survival=True)
    owners = investment = 0
    for _ in range(36):
        r = e.step_month()
        _check_pool(e, r)
        # all capitalist: every wage is a capitalist wage (task 11 review)
        assert e._pool["capitalist_wages"] == e._wage_bill
        owners += r.survival.owner_spending
        investment += r.survival.investment
    assert owners > 0 and investment > 0


@pytest.mark.slow
def test_parameters_inert_with_switches_off():
    assert INERT.is_default
    assert _six_pins(INERT) == (*PINS, FINGERPRINT_CAPITAL_ARM)


@pytest.mark.slow
@pytest.mark.parametrize("seed, rule", [(0, "adaptive"), (1, "adaptive"), (0, "vu")])
def test_identities_everything_on(seed, rule):
    e = survival_economy(seed, capital=BOOKS_ARM, **{**EVERYTHING, "u_star_rule": rule})
    draws = moves = cuts = 0
    for _ in range(120):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        assert (e.money >= 0).all() and (e.firm_cash >= 0).all()
        _check_pool(e, r)
        draws += int(r.survival.draws.sum())
        moves += r.survival.job_to_job
        cuts += r.survival.cuts
    # Raises are not asserted run by run: with searching u near 0.4 in these runs almost every
    # vacancy fills, so an unfilled vacancy (the raise trigger) is rare (seed 0: 1 raise in 120
    # months, seed 1: none; task 11 report). The raise rule has its own tests (task 6).
    assert draws > 0 and moves > 0 and cuts > 0


@pytest.mark.slow
@pytest.mark.parametrize("system", ["cooperative", "state"])
def test_pool_identity_with_noncapitalist_revenue(system):
    # task 11 review: co-op and state revenue (and the state wages left out of the pool's
    # wages) run through `_check_pool`
    from econostockes.graph import build_graph
    from econostockes.policy import MIXED_ECONOMY_POLICY
    from econostockes.system import SYSTEMS
    from experiments.money.capital_a import arm_config as capital_a_arm
    from experiments.money.money_smoke import DENSITY

    econ, money, banking, _ = capital_a_arm("capital")
    graph = build_graph(4, "random", np.random.default_rng([4, 0]), density=DENSITY)
    e = Economy(EconomyConfig(n_agents=300, **econ), graph, np.random.default_rng([4, 1]),
                MIXED_ECONOMY_POLICY, system=SYSTEMS[system], money_config=money,
                banking=banking, capital=CAPITAL_ARM,
                survival=SurvivalConfig(record_survival=True))
    noncap = 0
    for _ in range(24):
        r = e.step_month()
        _check_pool(e, r)
        noncap += r.survival.noncapitalist_revenue
    assert noncap > 0


# ----- plan B task 7: acceptance checks --------------------------------------------------------

# The `founding` arm: the books switches with every plan B layer on.
PLAN_B_ON = dict(working_owner=True, firm_types=True, learning_exit=True, customer_capital=True,
                 occupational_founding=True)
# Every plan B parameter changed from its default (the sweep values), every switch off.
INERT_B = dict(type_sd=0.15, type_rho=0.99, outside_h=0.2, customer_decay=0.03,
               appeal_elasticity=0.8, entrant_appeal=0.5, h_dispersion=1.0)


@pytest.mark.slow
@pytest.mark.parametrize("seed", [0, 1])
def test_identities_everything_on_b(seed):
    from fingerprint_util import BOOKS_SWITCHES

    e = survival_economy(seed, capital=BOOKS_ARM, **BOOKS_SWITCHES, **PLAN_B_ON)
    solo = founded = 0
    causes = set()
    for _ in range(120):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        assert (e.money >= 0).all() and (e.firm_cash >= 0).all()
        _check_pool(e, r)
        solo += r.survival.solo_firms
        founded += r.survival.occupational_foundings
        causes |= {x[3] for x in r.capital.exits}
    assert solo > 0 and founded > 0 and "outside_option" in causes


@pytest.mark.slow
def test_plan_b_switches_inert_off():
    from fingerprint_util import books_fingerprint
    from test_survival_b_pins import BOOKS_FINGERPRINT_09ca88c

    inert = SurvivalConfig(**INERT_B)
    assert inert.is_default
    assert _six_pins(inert) == (*PINS, FINGERPRINT_CAPITAL_ARM)
    assert books_fingerprint(**INERT_B) == BOOKS_FINGERPRINT_09ca88c


# ----- public finance task 6: acceptance checks -----------------------------------------------


@pytest.mark.slow
@pytest.mark.parametrize("seed", [0, 1])
def test_identities_everything_on_pf(seed):
    """The `founding_pf` arm (plan B's top under `public_finance`), 300 agents on 4 nodes, 120
    months: every identity, the pool (with its government term) and its cross-check exact
    every month, money, firm cash and the treasury never below 0; UI, assistance, public
    employment and purchases all happen."""
    from test_public_finance_benefits import pf_economy

    e = pf_economy(seed, n_agents=300, n_nodes=4, **PLAN_B_ON)
    ui = assistance = public = purchases = 0
    for _ in range(120):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert e.firm_cash_gap() == 0 and r.survival.firm_cash_gap == 0
        assert (e.money >= 0).all() and (e.firm_cash >= 0).all()
        assert e.treasury >= 0 and r.treasury >= 0
        _check_pool(e, r)
        p = r.public
        assert r.survival.government_spending == int(p.purchases_by_node.sum())
        ui += p.ui_paid
        assistance += p.assistance_paid
        public += p.public_employees - int(np.count_nonzero(r.firm_type == PUBLIC))
        purchases += r.survival.government_spending
    assert ui > 0 and assistance > 0 and public > 0 and purchases > 0


# Every public-finance parameter changed from its default, the switch off (preflight N23).
INERT_PF = dict(ui_months=12, assist_share=0.4, public_wage_share=0.7, ui_replacement=0.6,
                budget_release=0.05)


@pytest.mark.slow
def test_public_finance_inert_off(monkeypatch):
    """N23: every economy the pins build (the six pins and every plan B fingerprint) gets its
    policy (the 4th positional argument, or the `policy` keyword, or the default) with
    `INERT_PF`, the switch off; every pin is unchanged.
    `tcc.run_hash` binds its `policy` default at definition, so `Economy` itself is wrapped in
    each module that builds the pins."""
    import test_survival_helpers
    from fingerprint_util import books_fingerprint
    from test_survival_b_pins import (
        BOOKS_FINGERPRINT_09ca88c,
        BOOKS_OWNER_FINGERPRINT,
        CUSTOMERS_FINGERPRINT,
        FOUNDING_FINGERPRINT,
        LEARNING_FINGERPRINT,
        TYPES_FINGERPRINT,
    )

    seen = []
    real = Economy

    def inert(*args, **kwargs):
        args = list(args)
        if len(args) >= 4 and args[3] is not None:
            args[3] = replace(args[3], **INERT_PF)
            seen.append(args[3])
        else:
            policy = kwargs.get("policy") or PolicyConfig()
            kwargs["policy"] = replace(policy, **INERT_PF)
            seen.append(kwargs["policy"])
        return real(*args, **kwargs)

    for module in (tcc, test_survival_helpers, sys.modules[__name__]):
        monkeypatch.setattr(module, "Economy", inert)
    assert _six_pins(SurvivalConfig()) == (*PINS, FINGERPRINT_CAPITAL_ARM)
    assert books_fingerprint() == BOOKS_FINGERPRINT_09ca88c
    # every plan B fingerprint (test_survival_b_pins), each arm's switches on
    owner = dict(working_owner=True)
    types = dict(owner, firm_types=True)
    learning = dict(types, learning_exit=True)
    customers = dict(learning, customer_capital=True)
    assert books_fingerprint(**owner) == BOOKS_OWNER_FINGERPRINT
    assert books_fingerprint(**types) == TYPES_FINGERPRINT
    assert books_fingerprint(**learning) == LEARNING_FINGERPRINT
    assert books_fingerprint(**customers) == CUSTOMERS_FINGERPRINT
    assert books_fingerprint(**PLAN_B_ON) == FOUNDING_FINGERPRINT
    assert seen and all(not p.public_finance and p.ui_months == 12 and p.assist_share == 0.4
                        for p in seen)
