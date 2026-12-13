"""Bit-identity guards of the capital switches, and the firm events the records carry."""

from functools import partial

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.capital import EXIT_CAUSES, CapitalConfig
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, STATE, SYSTEMS
from experiments.money.money_smoke import DENSITY
from experiments.money.several_banks import arm_config
from test_capital_helpers import BASE_ARM, base_economy, run_hash_capital
from test_snapshots import FINGERPRINT_POLICY_SEED7, FINGERPRINT_SEED7

# Pinned at e46f0d2, before any change of the capital plan: `run_hash_capital` of the
# layer2_banks5 arm's money, economy keywords and banking, with no `capital` keyword.
# Recomputed after Wave 2 audit fixes (_perceived_pds window alignment, firm closure state cleanup).
FINGERPRINT_LAYER2_BANKS5 = "73fe3c0dc9e5f6c6dd7bcf4a66007e85b483b84a5c6cd905adbe63f22ed4818c"


def _five_pins(capital):
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tcc, "Economy", partial(Economy, capital=capital))
        seed7 = tcc._fingerprints(EconomyConfig(n_agents=600), MoneyConfig())
        money = MoneyConfig(**tcc.BANK)
        bank_on = tcc.run_hash(money, {})
        deaths = tcc.run_hash(money, {}, policy=tcc.DEATH_POLICY, system=tcc.FIRM_TYPES)
    econ, money, banking = arm_config(BASE_ARM)
    base = run_hash_capital(money, econ, banking, capital)
    return (*seed7, bank_on, deaths, base)


PINS = (FINGERPRINT_SEED7, FINGERPRINT_POLICY_SEED7, tcc.FINGERPRINT_BANK_ON,
        tcc.FINGERPRINT_BANK_ON_FIRM_TYPES_DEATHS, FINGERPRINT_LAYER2_BANKS5)


def test_base_pin_without_capital():
    econ, money, banking = arm_config(BASE_ARM)
    assert run_hash_capital(money, econ, banking) == FINGERPRINT_LAYER2_BANKS5


@pytest.mark.slow
def test_default_capital_matches_every_pin():
    assert _five_pins(CapitalConfig()) == PINS


@pytest.mark.slow
def test_record_firms_changes_records_only():
    assert _five_pins(CapitalConfig(record_firms=True)) == PINS


def test_no_capital_record_by_default():
    e = base_economy(0, n_agents=60, n_nodes=2)
    assert all(r.capital is None for r in run(e, 2))


def test_exits_and_births_recorded():
    e = base_economy(3, record_firms=True)
    n = e.config.n_agents
    recs = run(e, 24)
    n_exits = 0
    for t, r in enumerate(recs):
        c = r.capital
        assert c is not None
        for name in ("born", "net_worth", "staff", "capital", "book", "invested_units",
                     "invested_coins", "wear"):
            a = getattr(c, name)
            assert a.shape == (n,) and a.dtype.kind == "i", name
        has_firm = r.firm_type != NO_FIRM
        assert ((c.born >= 0) == has_firm).all()
        assert (c.born <= r.month - 1).all()
        assert (c.staff[~has_firm] == 0).all() and (c.staff[has_firm] > 0).all()
        debt = r.monetary.agent_debt
        # capitalist heads: the exit rule's `_net_worth` (no capital here, so no book);
        # everyone else: money - household debt - the firm debt still owed (a former owner's;
        # none for a co-op head)
        firm_debt = np.where(r.firm_type == COOPERATIVE, 0, r.monetary.firm_debt)
        assert (c.net_worth == r.agent_money - debt - firm_debt).all()
        for name in ("dormant", "failed_units", "used_listed", "used_sold", "scrapped"):
            assert getattr(c, name) == 0
        for name in ("capital", "book", "invested_units", "invested_coins", "wear"):
            assert not getattr(c, name).any()
        for head, born, month, cause, _ftype in c.exits:
            assert cause in EXIT_CAUSES
            assert 0 <= born <= month == r.month - 1
            assert 0 <= head < n
        n_exits += len(c.exits)
        if t:
            prev = recs[t - 1].capital.born
            same = (prev >= 0) & (prev == c.born)
            exited = {h for h, *_ in c.exits}
            assert not any(same[h] for h in exited)
    assert n_exits > 0


def _check_births(recs, n):
    """Every month: a head has `born` >= 0 exactly when it heads a firm, born <= the month, and
    every exit has a valid cause, born <= its month and the record's step month."""
    causes = []
    for r in recs:
        c = r.capital
        has_firm = r.firm_type != NO_FIRM
        assert ((c.born >= 0) == has_firm).all()
        assert (c.born <= r.month - 1).all()
        for head, born, month, cause, _ftype in c.exits:
            assert 0 <= head < n and cause in EXIT_CAUSES
            assert 0 <= born <= month == r.month - 1
            causes.append(cause)
    return causes


def test_births_and_dissolutions_with_money_off():
    """Money off (no `_firm_founded`): the founding month is still kept for every firm type, and
    a dissolved co-op is recorded as "dissolved"."""
    rng = np.random.default_rng(11)
    e = Economy(EconomyConfig(n_agents=300), build_graph(4, "random", rng), rng,
                MIXED_ECONOMY_POLICY, tcc.FIRM_TYPES, capital=CapitalConfig(record_firms=True))
    recs = run(e, 24)
    assert all(r.monetary is None for r in recs)
    causes = _check_births(recs, 300)
    assert "last_worker" in causes
    assert set(causes) <= {"last_worker", "dissolved"}
    last = recs[-1]
    assert (last.firm_type == STATE).any() and (last.firm_type == COOPERATIVE).any()
    head = int(np.flatnonzero(last.firm_type == COOPERATIVE)[0])
    born = int(last.capital.born[head])
    e._dissolve(head)
    assert e._exits[-1] == (head, born, e.month, "dissolved", COOPERATIVE)


# Every behavioural switch off, with the parameters it governs changed: the five pins hold.
SWITCH_OFF_PARAMS = {
    "monthly_production": {},  # no parameters: the switch alone
    "smooth_firing": {"firing_window": 5},
    "exit_rule": {"dormancy_max": 2, "exit_patience": 2, "net_worth_floor": 500},
    "capital_enabled": {"capital_bonus": 0.9, "capital_per_worker": 10, "depreciation": 0.05,
                        "book_life": 40, "investment_band": 0.5, "investment_window": 3,
                        "max_capital_growth": None, "return_gate": False,
                        "cash_buffer_months": 0, "fire_sale_haircut": 0.2,
                        "used_unsold_months": 2},
}


@pytest.mark.slow
@pytest.mark.parametrize("switch", sorted(SWITCH_OFF_PARAMS))
def test_each_switch_alone_off_matches_pins(switch):
    capital = CapitalConfig(**SWITCH_OFF_PARAMS[switch])
    assert capital.is_default
    assert _five_pins(capital) == PINS


EVERY_SWITCH = dict(monthly_production=True, smooth_firing=True, exit_rule="net_worth",
                    capital_enabled=True)


def _check_everything_on(e, months):
    """Identities every month; returns (units installed, used units sold) over the run."""
    invested = used_sold = 0
    for _ in range(months):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert (r.monetary.banks.book_gap == 0).all()
        assert e.capital_identity_gap() == 0
        assert (e.money >= 0).all() and r.firm_cash.min() >= 0 and r.treasury >= 0
        invested += int(r.capital.invested_units.sum())
        used_sold += r.capital.used_sold
    return invested, used_sold


@pytest.mark.slow
@pytest.mark.parametrize("seed, extra", [(0, {}), (1, {}), (0, dict(return_gate=False))])
def test_identities_every_month_everything_on(seed, extra):
    e = base_economy(seed, n_agents=300, n_nodes=4, **EVERY_SWITCH, **extra)
    invested, used_sold = _check_everything_on(e, 120)
    if extra:  # capital and the used market really ran
        assert invested > 0 and used_sold > 0


@pytest.mark.slow
def test_identities_every_month_everything_on_mixed_firm_types():
    econ, money, banking = arm_config(BASE_ARM)
    econ = {**econ, "monthly_payroll": False}  # ruling S10, as the exit tests' firm types
    graph = build_graph(4, "random", np.random.default_rng([2, 0]), density=DENSITY)
    e = Economy(EconomyConfig(n_agents=300, **econ), graph, np.random.default_rng([2, 1]),
                MIXED_ECONOMY_POLICY, system=tcc.FIRM_TYPES, money_config=money,
                banking=banking, capital=CapitalConfig(**EVERY_SWITCH))
    founded = []  # (head, firm_type before, dormant before) of every state firm founded
    original = e._found_state_firm

    def spy(a):
        before = e.firm_type.copy()
        dormant_before = (before == CAPITALIST) & ~e._firm_owner
        original(a)
        for h in np.flatnonzero((e.firm_type == STATE) & (before != STATE)):
            founded.append((int(h), int(before[h]), bool(dormant_before[h])))

    e._found_state_firm = spy
    active = 0
    for _ in range(60):
        r = e.step_month()
        assert r.monetary.identity_gap == 0 and e.money_identity_gap() == 0
        assert not e.bank_identity_gaps().any()
        assert e.capital_identity_gap() == 0
        assert (e.money >= 0).all()
        active += r.capital.dormant + int(r.capital.invested_units.sum())
        dormant = (e.firm_type == CAPITALIST) & ~e._firm_owner
        state_heads = np.flatnonzero(e.firm_type == STATE)
        for h in state_heads:
            assert not dormant[h]
    assert (e.firm_type == STATE).any() and (e.firm_type == COOPERATIVE).any()
    # a state firm's manager (its head) is never the head of a dormant firm (ruling S11)
    assert founded and all(t == NO_FIRM and not d for _, t, d in founded)
    assert active > 0  # dormancy or investment really happened


@pytest.mark.slow
def test_one_bank_regression():
    """Rung 7 with one bank and `record_firms` reproduces rung 7 without it."""
    econ, money, banking = arm_config("one_bank")
    kw = dict(system=SYSTEMS["capitalism"], money_config=money)
    finals = []
    for extra in ({}, {"banking": banking, "capital": CapitalConfig(record_firms=True)}):
        graph = build_graph(4, "random", np.random.default_rng([4, 0]), density=DENSITY)
        e = Economy(EconomyConfig(n_agents=300, **econ), graph, np.random.default_rng([4, 1]),
                    MIXED_ECONOMY_POLICY, **kw, **extra)
        run(e, 48)
        finals.append((int(e.total_money()), e.home.copy(), e.employer.copy()))
    assert finals[0][0] == finals[1][0]
    assert (finals[0][1] == finals[1][1]).all() and (finals[0][2] == finals[1][2]).all()
