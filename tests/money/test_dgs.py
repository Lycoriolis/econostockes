"""Several banks, layer 0 (plan A, Task 4): the guarantee fund, the cover, risk-based premiums."""

import math
from fractions import Fraction

import numpy as np
from econostockes.banking import DEPOSIT_COVER_COINS, BankingConfig
from econostockes.dgs import GuaranteeFund, insured, risk_multiplier
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, monthly_rate_ppb
from test_causal_checks import DEATH_POLICY, FIRM_TYPES

BANK = dict(bank_enabled=True, price_response_enabled=True)
TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")


def economy(money=None, banking=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


def test_insured_parts():
    out = insured([50, 150, 300], 100, [True, True, False])
    assert out.tolist() == [50, 100, 0]
    assert insured([-5, 40], 100, True).tolist() == [0, 40]


def test_risk_multiplier():
    for equity, want in ((50, Fraction(3, 2)), (100, Fraction(1)), (200, Fraction(3, 4))):
        assert risk_multiplier(equity, 1000, 0.08, 0.15) == want
    assert risk_multiplier(0, 0, 0.08, 0.15) == Fraction(3, 4)
    assert risk_multiplier(80, 1000, 0.08, 0.15) == 1  # at the minimum: not below it
    assert risk_multiplier(150, 1000, 0.08, 0.15) == Fraction(3, 4)  # at the target


def test_premium_accrues_in_milli():
    rate = monthly_rate_ppb(0.0008)
    fund = GuaranteeFund(2)
    assert [fund.premium(0, 10_000, rate) for _ in range(4)] == [0, 1, 0, 1]
    fund = GuaranteeFund(2)
    assert sum(fund.premium(0, 10_000, rate) for _ in range(12)) == 7
    assert fund.milli == [992, 0]


def test_premium_stops_at_target_and_repays_debt_first():
    e = economy(MoneyConfig(**BANK), BankingConfig(dgs_enabled=True, deposit_cover=1000))
    fund, bank = e.fund, e.banks[0]
    covered = e.covered_deposits()
    assert covered == 200 * 100
    target = math.floor(0.008 * covered)
    # at or above the target: nothing is charged and no milli accrues
    fund.balance = target
    e._dgs_premiums()
    assert (fund.balance, bank.equity, fund.milli[0], bank.month.dgs_premium) == (
        target, bank.equity0, 0, 0)
    # below it, with a debt: D = 20,000 at 3/4 (no loans) gives 1,000 milli a month
    fund.balance, fund.debt, fund.milli[0] = 0, 4, 5000
    treasury = e.treasury
    e._dgs_premiums()
    assert bank.month.dgs_premium == 6 and bank.equity == bank.equity0 - 6
    assert (fund.debt, fund.balance, e.treasury) == (0, 2, treasury + 4)
    assert fund.milli[0] == 0  # 5,000 + 1,000 milli = 6 coins
    assert bank.profit() == -6 and bank.cash_profit() == -6
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_flat_basis_ignores_the_multiplier():
    flat = economy(MoneyConfig(**BANK), BankingConfig(dgs_enabled=True, deposit_cover=1000,
                                                      dgs_premium_basis="flat"))
    risk = economy(MoneyConfig(**BANK), BankingConfig(dgs_enabled=True, deposit_cover=1000))
    flat._dgs_premiums()
    risk._dgs_premiums()
    assert flat.fund.milli[0] == 20_000 * monthly_rate_ppb(0.0008) // 1_000_000 % 1000
    assert risk.fund.milli[0] == 15_000 * monthly_rate_ppb(0.0008) // 1_000_000 % 1000


def test_cover_indexed_each_january():
    banking = BankingConfig(dgs_enabled=True, deposit_cover=462)
    e = economy(MoneyConfig(**BANK), banking)
    assert e._cover == 462
    e._index_ref, e.price_index, e.month = 10.0, 11.0, 24
    e._index_thresholds()
    assert e._cover == round(462 * 1.1)
    e.price_index, e.month = math.nan, 36
    e._index_thresholds()
    assert e._cover == 462  # a NaN ratio keeps the base
    e.price_index, e.month = 12.0, 30
    e._index_thresholds()
    assert e._cover == 462  # only in January
    # the cover follows the ratio even when the thresholds are not indexed
    e = economy(MoneyConfig(**BANK, index_thresholds=False), banking)
    e._index_ref, e.price_index, e.month = 10.0, 11.0, 24
    e._index_thresholds()
    assert e._cover == round(462 * 1.1)


def test_fund_off_has_no_fund():
    e = economy(MoneyConfig(**BANK), BankingConfig(clearing_enabled=True))
    assert e.fund is None


def test_fund_in_both_identities():
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN, dgs_enabled=True, deposit_cover=150),
                n=200, k=4, policy=DEATH_POLICY, system=FIRM_TYPES, seed=3)
    paid = 0
    for _ in range(24):
        rec = e.step_month()
        paid += sum(bank.month.dgs_premium for bank in e.banks)
        assert e.money_identity_gap() == 0 and rec.monetary.identity_gap == 0
        assert (e.bank_identity_gaps() == 0).all() and (rec.monetary.banks.book_gap == 0).all()
        assert paid == e.fund.balance == rec.monetary.banks.dgs_fund
    assert paid > 0
    banks = rec.monetary.banks
    assert banks.cover == e._cover and banks.fund_debt == 0
    assert banks.covered_deposits == e.covered_deposits() > 0


def test_default_cover_is_the_calibrated_one():
    assert BankingConfig().deposit_cover == DEPOSIT_COVER_COINS > 0
    assert BankingConfig(dgs_enabled=True).deposit_cover == DEPOSIT_COVER_COINS
