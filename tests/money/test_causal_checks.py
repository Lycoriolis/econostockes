"""Bit-identity checks of the causal-credit switches: every switch off leaves the model as it was."""

import hashlib
from dataclasses import replace

import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY, PolicyConfig
from econostockes.system import SystemConfig
from test_snapshots import FINGERPRINT_POLICY_SEED7, FINGERPRINT_SEED7

BANK = dict(bank_enabled=True, price_response_enabled=True)

CREDIT_SWITCHES = [
    ("hh_reserve_instalments", dict(hh_reserve_instalments=True)),
    ("smooth_underwriting", dict(smooth_underwriting=True)),
    ("hh_smoothing_trigger", dict(hh_smoothing_trigger=True)),
    ("cash_interest_income", dict(cash_interest_income=True)),
    ("payout_above_target", dict(payout_above_target=True)),
    ("bank_failure", dict(bank_failure="bankrupt")),
]

DEATH_POLICY = replace(MIXED_ECONOMY_POLICY, death_rate=0.01, estate_tax_rate=0.3)
FIRM_TYPES = SystemConfig(firm_type_weights=(0.8, 0.15, 0.05))

# Pinned at aceff89, before any change of the causal-credit plan: bank on, both credit channels
# on, every new switch off.
FINGERPRINT_BANK_ON = "681c221be07c8cac27a0b298aa982faee5b1046828e92faee657a9d6b5952789"
FINGERPRINT_BANK_ON_FIRM_TYPES_DEATHS = (
    "a4e0696a827ffbd1b1484ef5603bc224ae962ae7927f6b3ce24184b25a5008a7"
)


def run_hash(money, economy_kw, policy=MIXED_ECONOMY_POLICY, system=None) -> str:
    rng = np.random.default_rng(5)
    graph = build_graph(4, "random", rng)
    e = Economy(EconomyConfig(n_agents=300, **economy_kw), graph, rng, policy, system,
                money_config=money)
    h = hashlib.sha256()
    for rec in run(e, 24):
        for a in (rec.class_counts, rec.flows, rec.node_money, rec.taxes, rec.welfare):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(str(rec.treasury).encode())
        m = rec.monetary
        if m is not None:
            h.update(str((m.money_stock, m.loans, m.bank_equity)).encode())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    return h.hexdigest()


def test_bank_on_credit_on_all_new_switches_off_matches_head():
    assert run_hash(MoneyConfig(**BANK), {}) == FINGERPRINT_BANK_ON


def test_bank_on_with_firm_types_and_deaths_matches_head():
    got = run_hash(MoneyConfig(**BANK), {}, policy=DEATH_POLICY, system=FIRM_TYPES)
    assert got == FINGERPRINT_BANK_ON_FIRM_TYPES_DEATHS


ALL_NEW_ON = dict(hh_reserve_instalments=True, smooth_underwriting=True,
                  hh_smoothing_trigger=True, cash_interest_income=True,
                  payout_above_target=True, bank_failure="bankrupt",
                  underwriting_months=3, invest_share=0.5)


def _fingerprints(economy_config, money):
    rng = np.random.default_rng(7)
    graph = build_graph(6, "random", rng)
    e = Economy(economy_config, graph, rng, money_config=money)
    h = hashlib.sha256()
    for rec in run(e, 36):
        for a in (rec.class_counts, rec.flows, rec.node_money):
            h.update(np.ascontiguousarray(a).tobytes())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    first = h.hexdigest()

    rng = np.random.default_rng(7)
    graph = build_graph(6, "random", rng)
    policy = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.4,
                          income_tax_threshold=80, wealth_tax_rate=0.02,
                          wealth_tax_exemption=100, welfare_target="unemployed",
                          death_rate=0.01, estate_tax_rate=0.3)
    e = Economy(economy_config, graph, rng, policy, money_config=money)
    h = hashlib.sha256()
    for rec in run(e, 36):
        for a in (rec.class_counts, rec.flows, rec.node_money, rec.taxes, rec.welfare):
            h.update(np.ascontiguousarray(a).tobytes())
        h.update(str((rec.treasury, rec.deaths)).encode())
    for a in (e.money, e.home, e.employer):
        h.update(np.ascontiguousarray(a).tobytes())
    return first, h.hexdigest()


def test_new_fields_inert_with_bank_off_match_fingerprints():
    got = _fingerprints(EconomyConfig(n_agents=600), MoneyConfig(**ALL_NEW_ON))
    assert got == (FINGERPRINT_SEED7, FINGERPRINT_POLICY_SEED7)


def test_wright_switches_off_match_fingerprints():
    cfg = EconomyConfig(n_agents=600, monthly_payroll=False, owner_keeps_payroll=False)
    assert _fingerprints(cfg, MoneyConfig()) == (FINGERPRINT_SEED7, FINGERPRINT_POLICY_SEED7)


@pytest.mark.parametrize("name, kw", CREDIT_SWITCHES, ids=[n for n, _ in CREDIT_SWITCHES])
def test_credit_switch_alone_with_credit_off_is_bit_identical(name, kw):
    off = dict(**BANK, firm_credit_enabled=False, hh_credit_enabled=False)
    assert run_hash(MoneyConfig(**off, **kw), {}) == run_hash(MoneyConfig(**off), {})


STAGE_2B_POLICY = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.4,
                               income_tax_threshold=80, wealth_tax_rate=0.02,
                               wealth_tax_exemption=100, welfare_target="unemployed",
                               death_rate=0.01, estate_tax_rate=0.3)
EVERY_CREDIT_SWITCH = dict(hh_reserve_instalments=True, smooth_underwriting=True,
                           hh_smoothing_trigger=True, cash_interest_income=True,
                           payout_above_target=True, bank_failure="bankrupt")


def _check_month(r, m_last):
    m = r.monetary
    assert m.identity_gap == 0
    assert m.money_change == m.money_stock - m_last
    parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax + m.bank_payout
             + m.legal_costs - m.recap_from_treasury + m.issued - m.withdrawn - m.bail_in
             - m.invested)
    assert m.money_change == parts
    assert r.agent_money.min() >= 0 and r.firm_cash.min() >= 0 and r.treasury >= 0
    return m.money_stock


@pytest.mark.slow
def test_identity_every_month_with_every_switch_on():
    rng = np.random.default_rng(3)
    graph = build_graph(6, "random", rng)
    money = MoneyConfig(**BANK, **EVERY_CREDIT_SWITCH)
    cfg = EconomyConfig(n_agents=500, monthly_payroll=True, owner_keeps_payroll=True)
    e = Economy(cfg, graph, rng, STAGE_2B_POLICY,
                SystemConfig(firm_type_weights=(0.8, 0.15, 0.05)), money_config=money)
    recs = run(e, 60)
    m_last = 500 * 100
    for r in recs:
        m_last = _check_month(r, m_last)
    assert e.bank.created == 0
    assert sum(r.monetary.new_loans > 0 for r in recs) >= 1


@pytest.mark.slow
def test_failures_resolve_by_bail_in():
    # Seed 11: investors buy shares from month 12 and the bank still fails at month 25, so the
    # bail-in cancels investor-held shares. Of seeds 0-19 (72 months) it is the only one with a
    # failure after the first investment: the investors usually keep the bank from failing.
    rng = np.random.default_rng(11)
    graph = build_graph(6, "random", rng)
    money = MoneyConfig(**BANK, bank_failure="bankrupt", bank_equity_init=0.001)
    e = Economy(EconomyConfig(n_agents=500), graph, rng, STAGE_2B_POLICY,
                SystemConfig(firm_type_weights=(0.8, 0.15, 0.05)), money_config=money)
    recs = run(e, 36)
    m_last = 500 * 100
    for r in recs:
        m_last = _check_month(r, m_last)
        assert r.monetary.recap_created == 0
    assert any(r.monetary.bail_in > 0 for r in recs)
    first_invested = next(i for i, r in enumerate(recs) if r.monetary.invested > 0)
    assert any(r.monetary.bail_in > 0 for r in recs[first_invested + 1:])
    assert e.bank.created == 0
