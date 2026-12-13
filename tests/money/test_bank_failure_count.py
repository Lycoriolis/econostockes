"""Counting bank failures: an episode is a failure of a bank that started the month with
positive equity; zero-equity months and `failure_measures` read them from the records."""

from types import SimpleNamespace

import numpy as np
from econostockes.banking import BankingConfig
from econostockes.banking_measures import failure_measures
from test_economy_bail_in_banks import BK, TEN, economy, identities_hold


def failing_bank():
    """Two banks, the second with its own founding equity, which then lends it all and
    writes off 100 more: equity -100 at its month end."""
    e = economy(BK, BankingConfig(**TEN | dict(n_banks=2)), n=40)
    bank = e.banks[1]
    head = int(np.flatnonzero(e.deposit_bank == 1)[0])
    bank.start_month()
    assert bank.equity > 0
    bank.lend_firm(head, bank.equity + 100)
    e.money[head] += bank.equity + 100
    bank.firm_write_off(head)
    assert bank.equity == -100
    return e, bank


def test_first_failure_is_an_episode():
    e, bank = failing_bank()
    e._bank_month_end()
    assert bank.month.bank_failures == 1 and bank.month.failure_episodes == 1
    rec = e._banks_record()
    assert rec.failure_episodes.tolist() == [0, 1]
    assert rec.zero_equity.tolist() == [False, True]
    assert identities_hold(e)


def test_repeat_failure_at_zero_is_not_an_episode():
    e, bank = failing_bank()
    e._bank_month_end()
    assert bank.equity == 0
    bank.start_month()
    bank.pay_out(2, "premium")
    e._bank_month_end()
    assert bank.month.bank_failures == 1 and bank.month.failure_episodes == 0
    assert e._banks_record().zero_equity.tolist() == [False, True]


def month(episodes, zero, failures):
    banks = SimpleNamespace(failure_episodes=np.array(episodes), zero_equity=np.array(zero))
    monetary = SimpleNamespace(banks=banks, bank_failures=failures, hh_write_offs=2,
                               firm_write_offs=3, loans=10, money_stock=100)
    return SimpleNamespace(monetary=monetary)


def test_failure_measures_counts():
    records = [month([1, 0], [True, False], 1), month([0, 0], [True, False], 1),
               month([0, 0], [True, True], 2)]
    out = failure_measures(records, 0)
    assert out["failure_episodes"] == 1 and out["zero_equity_bank_months"] == 4
    assert out["credit_dead_months"] == 1 and out["bank_failures"] == 4
    assert out["hh_write_offs"] == 6 and out["firm_write_offs"] == 9
    assert out["mean_loans"] == 10 and out["mean_money_stock"] == 100
    assert failure_measures(records, 1)["failure_episodes"] == 0


def test_failure_measures_none_without_banks():
    rec = SimpleNamespace(monetary=SimpleNamespace(banks=None))
    assert failure_measures([rec, rec], 0) is None
