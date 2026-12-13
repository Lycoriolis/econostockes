"""Validation, defaults and cross-field rules of the survival switches (plan A, Task 1)."""

import dataclasses

import numpy as np
import pytest
from econostockes.capital import (
    BOOK_EXIT_CAUSES,
    EXIT_CAUSES,
    EXIT_RULES,
    CapitalConfig,
)
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.survival import SurvivalConfig
from econostockes.system import SYSTEMS
from experiments.money.capital_a import arm_config
from experiments.money.money_smoke import DENSITY
from test_survival_helpers import CAPITAL_ARM, survival_economy

NAN = float("nan")
BOOLS = ("record_survival", "posted_wage", "wage_search", "vacancy_wages", "rent_sharing",
         "firm_books", "guarantee")
# Whole numbers and their minimum.
WHOLES = {"search_sample": 1, "cut_patience": 1, "u_star_months": 2, "equity_months": 0,
          "buffer_days": 0}
FLOATS = ("otj_search", "reservation_decay", "raise_step", "rent_share")

BAD = (
    [(name, lo - 1) for name, lo in WHOLES.items()]
    + [(name, v) for name in WHOLES for v in (2.0, True)]
    + [(name, NAN) for name in FLOATS]
    + [("otj_search", 1.5), ("reservation_decay", 1.0), ("raise_step", 1.0),
       ("otj_search", -0.1), ("rent_share", 1.5)]
    + [("u_star_rule", "nairu"), ("u_star_rule", None)]
    + [(b, v) for b in BOOLS for v in (0, "on", None)]
)

# Each dependency: the settings, and the field the error names.
DEPENDENCIES = (
    (dict(wage_search=True), "wage_search"),
    (dict(posted_wage=True, vacancy_wages=True), "vacancy_wages"),
    (dict(posted_wage=True, wage_search=True, rent_sharing=True), "rent_sharing"),
    (dict(posted_wage=True, u_star_rule="vu"), "u_star_rule"),
    (dict(guarantee=True), "guarantee"),
)


@pytest.mark.parametrize("name, value", BAD)
def test_bad_value_raises_naming_the_field(name, value):
    with pytest.raises(ValueError, match=name):
        SurvivalConfig(**{name: value})


@pytest.mark.parametrize("kw, name", DEPENDENCIES)
def test_dependency_raises_naming_the_field(kw, name):
    with pytest.raises(ValueError, match=name):
        SurvivalConfig(**kw)


def test_edges_are_valid():
    SurvivalConfig(search_sample=1, otj_search=0.0, reservation_decay=0.0, raise_step=0.0,
                   cut_patience=1, rent_share=0.0, u_star_months=2, equity_months=0,
                   buffer_days=0)
    SurvivalConfig(otj_search=1.0, rent_share=1.0, reservation_decay=0.999, raise_step=0.999)
    SurvivalConfig(posted_wage=True, wage_search=True, vacancy_wages=True, rent_sharing=True,
                   u_star_rule="vu", firm_books=True, guarantee=True)
    SurvivalConfig(u_star_rule="adaptive")


def test_defaults_pinned_to_the_report():
    c = SurvivalConfig()
    assert (c.record_survival, c.posted_wage, c.wage_search, c.vacancy_wages, c.rent_sharing,
            c.firm_books, c.guarantee) == (False,) * 7
    assert (c.search_sample, c.otj_search, c.reservation_decay) == (5, 0.1, 0.1)
    assert (c.raise_step, c.cut_patience, c.rent_share) == (0.019, 24, 0.1)
    assert (c.u_star_rule, c.u_star_months) == ("fixed", 120)
    assert (c.equity_months, c.buffer_days) == (6, 27)
    assert EXIT_RULES == ("last_worker", "net_worth", "books")
    assert BOOK_EXIT_CAUSES == ("distress_wage", "distress_loan", "solvent_loss",
                                "solvent_dormant")
    assert not set(BOOK_EXIT_CAUSES) & set(EXIT_CAUSES)


PLAN_B = ("working_owner", "firm_types", "learning_exit", "customer_capital",
          "occupational_founding")
# Each plan B switch with its prerequisites on, so that only the switch itself is new.
_B_BASE = dict(posted_wage=True, wage_search=True, firm_books=True)
PLAN_B_ON = (
    dict(working_owner=True),
    dict(firm_types=True),
    dict(firm_types=True, learning_exit=True),
    dict(firm_types=True, customer_capital=True),
    dict(firm_types=True, learning_exit=True, working_owner=True, occupational_founding=True),
)
PLAN_B_NEEDS = (
    (dict(working_owner=True), "working_owner"),
    (dict(posted_wage=True, firm_types=True), "firm_types"),
    (dict(firm_types=True, firm_books=True, posted_wage=True, wage_search=True,
          learning_exit=True) | dict(firm_books=False), "learning_exit"),
    (dict(posted_wage=True, wage_search=True, firm_books=True, learning_exit=True),
     "learning_exit"),
    (dict(posted_wage=True, wage_search=True, customer_capital=True), "customer_capital"),
    (dict(_B_BASE, firm_types=True, learning_exit=True, occupational_founding=True),
     "occupational_founding"),
    (dict(_B_BASE, firm_types=True, learning_exit=True, working_owner=False,
          occupational_founding=True), "occupational_founding"),
    (dict(posted_wage=True, wage_search=True, firm_books=True, firm_types=True,
          working_owner=True, occupational_founding=True), "occupational_founding"),
)


@pytest.mark.parametrize("kw, name", PLAN_B_NEEDS)
def test_plan_b_needs_raise_naming_the_field(kw, name):
    with pytest.raises(ValueError, match=name):
        SurvivalConfig(**kw)


@pytest.mark.parametrize("kw", PLAN_B_ON)
def test_plan_b_switch_is_not_default(kw):
    c = SurvivalConfig(**_B_BASE, **kw)
    assert not c.is_default and c.records
    assert c.draws  # wage_search draws (firm_types needs it)
    assert SurvivalConfig(**_B_BASE, **kw) == c


def test_plan_b_defaults_and_bad_values():
    c = SurvivalConfig()
    assert [getattr(c, n) for n in PLAN_B] == [False] * 5
    assert (c.type_sd, c.type_rho, c.outside_h) == (0.25, 0.995, 0.35)
    assert (c.customer_decay, c.appeal_elasticity, c.entrant_appeal) == (0.0174, 0.92, 0.41)
    assert c.h_dispersion == 0.5
    assert SurvivalConfig(type_rho=1.0, type_sd=0.15, h_dispersion=0.0).type_rho == 1.0
    # type_sd 0 (the types_flat control arm, task 8) is allowed without learning
    assert SurvivalConfig(type_sd=0.0).type_sd == 0.0
    for name, bad in (("type_sd", -0.1), ("type_sd", NAN), ("type_rho", 1.01),
                      ("type_rho", NAN), ("outside_h", 1.5), ("outside_h", NAN),
                      ("customer_decay", 0.0), ("customer_decay", 1.0),
                      ("appeal_elasticity", 0.0), ("entrant_appeal", 0.0),
                      ("entrant_appeal", 1.0), ("h_dispersion", -0.1),
                      ("h_dispersion", NAN)):
        with pytest.raises(ValueError, match=name):
            SurvivalConfig(**{name: bad})
    for name in PLAN_B:
        for v in (0, "on", None):
            with pytest.raises(ValueError, match=name):
                SurvivalConfig(**{name: v})


def test_is_default_records_and_draws():
    c = SurvivalConfig()
    assert c.is_default and not c.records and not c.draws
    on = SurvivalConfig(record_survival=True)
    assert on.is_default and on.records and not on.draws
    for kw in (dict(posted_wage=True), dict(firm_books=True), dict(u_star_rule="adaptive"),
               dict(posted_wage=True, wage_search=True),
               dict(posted_wage=True, wage_search=True, vacancy_wages=True),
               dict(firm_books=True, guarantee=True)):
        c = SurvivalConfig(**kw)
        assert not c.is_default and c.records, kw
    assert SurvivalConfig(posted_wage=True, wage_search=True).draws
    assert SurvivalConfig(posted_wage=True, wage_search=True, vacancy_wages=True).draws
    assert not SurvivalConfig(posted_wage=True, firm_books=True).draws
    # Parameters alone switch nothing on.
    assert SurvivalConfig(search_sample=9, raise_step=0.5, buffer_days=0).is_default


def _economy(survival, *, econ=None, money=None, capital=CAPITAL_ARM, rule="output"):
    """The capital arm's base with the given replacements (two nodes, 40 agents)."""
    base_econ, base_money, banking, _ = arm_config("capital")
    econ = {**base_econ, "revenue_rule": rule, **(econ or {})}
    money = dataclasses.replace(base_money, **(money or {}))
    graph = build_graph(2, "random", np.random.default_rng([0, 0]), density=DENSITY)
    return Economy(EconomyConfig(n_agents=40, **econ), graph, np.random.default_rng([0, 1]),
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                   banking=banking, capital=capital, survival=survival)


def test_economy_rejects_bad_survival():
    posted = SurvivalConfig(posted_wage=True)
    for bad in ("on", object(), CapitalConfig()):
        with pytest.raises(ValueError, match="survival"):
            _economy(bad)
    # The four requirements, each missing in turn (the survival check runs first, ruling N12).
    with pytest.raises(ValueError, match="survival"):
        _economy(posted, rule="wright")
    with pytest.raises(ValueError, match="survival"):
        _economy(posted, money=dict(bank_enabled=False))
    with pytest.raises(ValueError, match="survival"):
        _economy(posted, econ=dict(monthly_payroll=False))
    with pytest.raises(ValueError, match="survival"):
        _economy(posted, money=dict(price_response_enabled=False))
    # wage_search reads the firm windows of smooth firing.
    with pytest.raises(ValueError, match="survival"):
        _economy(SurvivalConfig(posted_wage=True, wage_search=True),
                 capital=dataclasses.replace(CAPITAL_ARM, smooth_firing=False))
    # firm_books and exit_rule="books" go together.
    with pytest.raises(ValueError, match="survival"):
        _economy(SurvivalConfig(firm_books=True))
    with pytest.raises(ValueError, match="survival"):
        _economy(None, capital=dataclasses.replace(CAPITAL_ARM, exit_rule="books"))
    with pytest.raises(ValueError, match="survival"):
        _economy(SurvivalConfig(), capital=dataclasses.replace(CAPITAL_ARM, exit_rule="books"))
    # Allowed: the defaults and record_survival anywhere, the switches on the capital base.
    _economy(None)
    rng = np.random.default_rng(0)
    for survival in (None, SurvivalConfig(), SurvivalConfig(record_survival=True)):
        Economy(EconomyConfig(n_agents=30, revenue_rule="wright"),
                build_graph(1, "random", rng), rng, survival=survival)
    _economy(posted)
    _economy(SurvivalConfig(posted_wage=True, wage_search=True))
    _economy(SurvivalConfig(firm_books=True),
             capital=dataclasses.replace(CAPITAL_ARM, exit_rule="books"))


def test_no_survival_generator_unless_drawing():
    default = survival_economy(0, n_agents=40, n_nodes=2)
    assert default._survival_rng is None
    assert survival_economy(0, n_agents=40, n_nodes=2, posted_wage=True)._survival_rng is None
    books = dataclasses.replace(CAPITAL_ARM, exit_rule="books")
    assert survival_economy(0, n_agents=40, n_nodes=2, capital=books,
                            firm_books=True)._survival_rng is None
    search = survival_economy(0, n_agents=40, n_nodes=2, posted_wage=True, wage_search=True)
    assert isinstance(search._survival_rng, np.random.Generator)
    assert search.rng.bit_generator.state == default.rng.bit_generator.state
    # Spawned after the capital generator, so that one is the default's.
    assert (search._capital_rng.bit_generator.state
            == default._capital_rng.bit_generator.state)


def test_flat_types_need_no_learning():
    # task 8: a zero type sd gives a zero prior sd, which the learning filter cannot use
    base = dict(posted_wage=True, wage_search=True, firm_books=True, firm_types=True)
    assert SurvivalConfig(**base, type_sd=0.0).firm_types
    with pytest.raises(ValueError, match="type_sd"):
        SurvivalConfig(**base, learning_exit=True, type_sd=0.0)


def test_legal_form_needs_guarantee_and_posted_wage():
    with pytest.raises(ValueError, match="guarantee"):
        SurvivalConfig(legal_form=True, firm_books=True, posted_wage=True)
    with pytest.raises(ValueError, match="posted_wage"):
        SurvivalConfig(legal_form=True, firm_books=True, guarantee=True)
    SurvivalConfig(legal_form=True, firm_books=True, guarantee=True, posted_wage=True)
