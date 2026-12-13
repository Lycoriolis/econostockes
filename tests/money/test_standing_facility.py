"""Several banks, layer 1 (plan A, Task 8): the standing facility at policy + 25 bp against
loan collateral, its interest going to the treasury; an illiquid bank is flagged."""

import pytest
from econostockes.banking import BankingConfig
from econostockes.money import MoneyConfig
from test_clearing import BANK, TEN, economy


def facility_economy(**banking):
    money = MoneyConfig(bank_enabled=True, bank_equity_init=0.0, firm_credit_enabled=False)
    e = economy(money, BankingConfig(**TEN, clearing_enabled=True, **banking))
    return e


def set_books(e, b, loans, reserves, advances=0):
    """Put bank b's books in a given state with the per-bank identity kept: equity absorbs."""
    bank = e.banks[b]
    bank.loans, bank.reserves, bank.advances = loans, reserves, advances
    deposits = int(e.deposits_by_bank()[b])
    bank.equity = bank.reserves + bank.loans - deposits - bank.advances


def test_short_bank_borrows_against_loans():
    e = facility_economy()
    set_books(e, 3, loans=1000, reserves=-200)
    e._standing_facility()
    bank = e.banks[3]
    assert bank.advances == 200 and bank.reserves == 0
    assert e.bank_identity_gaps()[3] == 0
    assert bank.facility_draws == 200 and not bank.illiquid
    assert not any(b.facility_draws for i, b in enumerate(e.banks) if i != 3)


def test_beyond_collateral_flags_illiquid():
    e = facility_economy()
    set_books(e, 3, loans=100, reserves=-100)
    e._standing_facility()
    bank = e.banks[3]  # collateral floor(0.7 x 100) = 70 < 100: advanced all the same
    assert bank.advances == 100 and bank.reserves == 0 and bank.illiquid
    assert e.bank_identity_gaps()[3] == 0
    set_books(e, 4, loans=1000, reserves=-700, advances=0)
    e._standing_facility()  # exactly the collateral: not illiquid
    assert e.banks[4].advances == 700 and not e.banks[4].illiquid
    set_books(e, 5, loans=1000, reserves=-1, advances=700)
    e._standing_facility()  # the existing advance uses the collateral up
    assert e.banks[5].illiquid and e.banks[5].advances == 700 + 1 + e.banks[5].slf_interest


def test_repaid_from_surplus():
    e = facility_economy()
    set_books(e, 2, loans=1000, reserves=150, advances=400)
    e._standing_facility()
    assert e.banks[2].advances == 250 and e.banks[2].reserves == 0
    set_books(e, 6, loans=1000, reserves=900, advances=400)
    e._standing_facility()
    assert e.banks[6].advances == 0 and e.banks[6].reserves == 500
    assert (e.bank_identity_gaps() == 0).all()


def test_interest_at_policy_plus_25bp_to_treasury():
    e = facility_economy()  # the treasury is at the CB
    set_books(e, 1, loans=100_000, reserves=50_000, advances=10_000)
    treasury, equity, gap = e.treasury, e.banks[1].equity, e.money_identity_gap()
    e._rate_in_force = 0.02
    e._standing_facility()
    bank = e.banks[1]
    # 10,000 x (0.0225 / 12) = 18.75 coins: 18 paid, 750 milli carried; the surplus repays A
    assert bank.slf_interest == 18 and bank.slf_milli == 750
    assert e.treasury == treasury + 18 and bank.equity == equity - 18
    assert bank.advances == 0 and bank.reserves == 50_000 - 18 - 10_000
    assert e.bank_identity_gaps()[1] == 0 and e.money_identity_gap() == gap  # coins only moved
    # the carried milli-coins are not lost: another month on A = 10,000 pays 19 (18,750 + 750)
    set_books(e, 1, loans=100_000, reserves=50_000, advances=10_000)
    e._standing_facility()
    assert bank.slf_interest == 18 + 19 and bank.slf_milli == 500


def test_no_facility_without_clearing():
    money = MoneyConfig(bank_enabled=True, bank_equity_init=0.0, firm_credit_enabled=False)
    e = economy(money, BankingConfig(**TEN))
    e.banks[0].reserves = -5
    e._settlement_step()
    assert e.banks[0].advances == 0 and e.banks[0].reserves == -5


def test_ledger_must_be_empty_at_month_start():
    e = facility_economy()
    e._books.post(0, 1, 5)
    with pytest.raises(AssertionError, match="ledger"):
        e._start_money_month()


@pytest.mark.slow
def test_natural_regime_never_uses_the_facility():
    # 1,000 agents for 10 banks, as in docs/results/09-several-banks-a.md. With 30 agents a bank
    # (n=300) a small bank can be drained: before the audit fixes 7 of seeds 0-9 drew the
    # facility by month 29, and the fixes moved seed 3 onto such a path too. At this size no seed
    # of 0-9 draws it and the lowest reserves of any bank stay above 3,000 coins.
    money = MoneyConfig(**BANK)
    e = economy(money, BankingConfig(**TEN, clearing_enabled=True), n=1000, k=4, seed=3)
    for _ in range(36):
        banks = e.step_month().monetary.banks
        assert (banks.advances == 0).all() and (banks.facility_draws == 0).all()
        assert not banks.illiquid.any() and (banks.slf_interest == 0).all()
        assert (banks.reserves >= 0).all() and (banks.book_gap == 0).all()


def test_facility_interest_is_a_cost_of_next_months_profit():
    e = facility_economy()
    bank = e.banks[1]
    m = bank.month
    m.interest_paid = 1000
    base_profit, base_cash = bank.profit(), bank.cash_profit()
    set_books(e, 1, loans=100_000, reserves=50_000, advances=10_000)
    e._rate_in_force = 0.02
    e._standing_facility()
    assert bank.slf_interest == 18
    assert bank.profit() == base_profit  # this month's profit was fixed at step 15
    bank.start_month()  # month t + 1
    bank.month.interest_paid = 1000
    assert bank.profit() == base_profit - 18 and bank.cash_profit() == base_cash - 18
    bank.start_month()  # the cost is carried one month only
    bank.month.interest_paid = 1000
    assert bank.profit() == base_profit and bank.cash_profit() == base_cash
