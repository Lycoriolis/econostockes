"""Bit-identity guards: one bank with every switch off or inert is today's economy."""

from functools import partial

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.banking import BankingConfig
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.record import UNEMPLOYED
from econostockes.system import SYSTEMS
from experiments.money.credit_causes import TOP_RUNG, arm_config
from test_snapshots import FINGERPRINT_POLICY_SEED7, FINGERPRINT_SEED7

INERT = BankingConfig(treasury_at_cb=True, clearing_enabled=True, bank_choice_enabled=True,
                      switch_cost=1.0, second_lender=True)


def run_hash_banking(money, banking, policy=MIXED_ECONOMY_POLICY, system=None) -> str:
    """`test_causal_checks.run_hash` with `banking` passed to the economy (no copy of its body)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tcc, "Economy", partial(Economy, banking=banking))
        return tcc.run_hash(money, {}, policy=policy, system=system)


def test_default_banking_matches_fingerprints():
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tcc, "Economy", partial(Economy, banking=BankingConfig()))
        got = tcc._fingerprints(EconomyConfig(n_agents=600), MoneyConfig())
    assert got == (FINGERPRINT_SEED7, FINGERPRINT_POLICY_SEED7)


def test_one_bank_inert_switches_match_bank_on_pins():
    money = MoneyConfig(**tcc.BANK)
    assert run_hash_banking(money, INERT) == tcc.FINGERPRINT_BANK_ON
    got = run_hash_banking(money, INERT, policy=tcc.DEATH_POLICY, system=tcc.FIRM_TYPES)
    assert got == tcc.FINGERPRINT_BANK_ON_FIRM_TYPES_DEATHS


TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")
ONE_CB = dict(treasury_at_cb=True, bail_in_rule="own_creditors")
FIELDS = ("loans", "equity", "unemployment", "firms_with_loan_share", "households_with_debt_share",
          "money")


def _rung7_run(banking, seed):
    """300 agents on a 4-node random graph (density 0.3), 60 months of rung 7; the means over
    months 31-60 of the compared fields and the final money stock. Gaps are 0 every month."""
    econ, money = arm_config(TOP_RUNG)
    graph = build_graph(4, "random", np.random.default_rng([seed, 0]), density=0.3)
    e = Economy(EconomyConfig(n_agents=300, **econ), graph, np.random.default_rng([seed, 1]),
                MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                banking=banking)
    recs = run(e, 60)
    for r in recs:
        m = r.monetary
        assert m.identity_gap == 0
        if m.banks is not None:
            assert (m.banks.book_gap == 0).all()
    late = [r.monetary for r in recs[30:]]
    cls = [r for r in recs[30:]]
    return {
        "loans": np.mean([m.loans for m in late]),
        "equity": np.mean([m.bank_equity for m in late]),
        "unemployment": np.mean([(r.agent_class == UNEMPLOYED).mean() for r in cls]),
        "firms_with_loan_share": np.mean([m.firms_with_loan / m.firms for m in late]),
        "households_with_debt_share": np.mean([m.households_with_debt / 300 for m in late]),
        "money": float(late[-1].money_stock),
    }


def paired(one, ten, f):
    """Paired difference ten - one over seeds: (mean, standard error, t)."""
    d = np.array([b[f] - a[f] for a, b in zip(one, ten)])
    se = d.std(ddof=1) / np.sqrt(d.size)
    return d.mean(), se, (d.mean() / se if se > 0 else 0.0)


# The paired test sees what the unpaired 2-sd bound cannot: the same seed shares its graph and
# initial draws. Ten banks hold about 6% less equity (paired t about -4): the payout above
# target is per bank (max(equity - max(ceil(ratio x loans), founding capital), 0)), so one
# bank's surplus is paid out while another's shortfall is not netted (with the payout switch off
# the sign flips and ten banks hold MORE: the profit tax is progressive per bank). That is a
# consequence of splitting, kept; so equity and loans are bounded in size (10%), and the fields
# with no such channel must have |t| <= 3.
SPLIT_EFFECT = {"equity": 0.10, "loans": 0.10}


@pytest.mark.slow
def test_ten_identical_banks_match_one_bank():
    one = [_rung7_run(BankingConfig(**ONE_CB), s) for s in range(5)]
    ten = [_rung7_run(BankingConfig(**TEN, bank_footprints="national"), s) for s in range(5)]
    for f in FIELDS:
        a = np.array([r[f] for r in one])
        b = np.array([r[f] for r in ten])
        gap, sd = abs(b.mean() - a.mean()), a.std(ddof=1)
        ok = gap == 0 if sd == 0 else gap <= 2 * sd
        assert ok, f"{f}: one {a.mean():.4f} (sd {sd:.4f}), ten {b.mean():.4f}, gap {gap:.4f}"
        mean, se, t = paired(one, ten, f)
        if f in SPLIT_EFFECT:
            assert abs(mean) <= SPLIT_EFFECT[f] * a.mean(), f"{f}: paired {mean:.2f} (t {t:.1f})"
        else:
            assert abs(t) <= 3, f"{f}: paired {mean:.4f} se {se:.4f} t {t:.1f}"


@pytest.mark.slow
def test_identity_every_month_with_layer0_on():
    money = MoneyConfig(**tcc.BANK, **tcc.EVERY_CREDIT_SWITCH, bank_equity_init=0.001,
                        issuance_path=(1000, -1000) * 30)
    banking = BankingConfig(**TEN, dgs_enabled=True, deposit_cover=150)
    rng = np.random.default_rng(3)
    graph = build_graph(6, "random", rng)
    cfg = EconomyConfig(n_agents=500, monthly_payroll=True, owner_keeps_payroll=True)
    e = Economy(cfg, graph, rng, tcc.STAGE_2B_POLICY, tcc.FIRM_TYPES, money_config=money,
                banking=banking)
    m_last = e.total_money()
    issued = withdrawn = 0
    for r in run(e, 60):
        m = r.monetary
        assert m.identity_gap == 0 and (m.banks.book_gap == 0).all()
        parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax + m.bank_payout
                 + m.legal_costs - m.recap_from_treasury + m.issued - m.withdrawn - m.bail_in
                 - m.invested + m.dgs_premium - m.dgs_paid_in + m.dgs_created)
        assert m.money_stock - m_last == m.money_change == parts
        assert r.agent_money.min() >= 0 and r.firm_cash.min() >= 0 and r.treasury >= 0
        assert (m.banks.deposits >= 0).all() and (m.banks.reserves >= 0).all()
        assert (m.banks.loans >= 0).all() and m.banks.dgs_fund >= 0 and m.banks.fund_debt >= 0
        m_last = m.money_stock
        issued += m.issued
        withdrawn += m.withdrawn
    assert issued > 0 and withdrawn > 0  # ruling S6: the issuance paths move coins
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


@pytest.mark.slow
@pytest.mark.parametrize(("path", "extra", "term"), [
    ((1000, -1000) * 30, {}, "deposit_interest"),
    # withdrawals drain reserves: the facility lends, at a spread high enough to cost coins
    ((-2000,) * 60, {"slf_spread": 1.0}, "slf_interest"),
])
def test_identity_every_month_with_layer2_on(path, extra, term):
    from experiments.money.bank_calibration import LAYER2
    money = MoneyConfig(**tcc.BANK, **tcc.EVERY_CREDIT_SWITCH, bank_equity_init=0.001,
                        issuance_path=path)
    banking = BankingConfig(**(LAYER2 | {"deposit_cover": 150} | extra))
    rng = np.random.default_rng(3)
    graph = build_graph(6, "random", rng)
    cfg = EconomyConfig(n_agents=500, monthly_payroll=True, owner_keeps_payroll=True)
    e = Economy(cfg, graph, rng, tcc.STAGE_2B_POLICY, tcc.FIRM_TYPES, money_config=money,
                banking=banking)
    m_last = e.total_money()
    seen = {"deposit_interest": 0, "slf_interest": 0, "switches": 0}
    for r in run(e, 60):
        m = r.monetary
        assert m.identity_gap == 0 and (m.banks.book_gap == 0).all()
        slf = int(m.banks.slf_interest.sum())
        parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax + m.bank_payout
                 + m.legal_costs - m.recap_from_treasury + m.issued - m.withdrawn - m.bail_in
                 - m.invested + m.dgs_premium - m.dgs_paid_in + m.dgs_created
                 + m.deposit_interest + slf)
        assert m.money_stock - m_last == m.money_change == parts
        assert m.banks.net_sum == 0
        m_last = m.money_stock
        seen["deposit_interest"] += m.deposit_interest
        seen["slf_interest"] += slf
        seen["switches"] += m.banks.hh_switches + m.banks.firm_switches
    assert seen[term] > 0 and seen["switches"] > 0, seen  # the stressed term is exercised
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()
