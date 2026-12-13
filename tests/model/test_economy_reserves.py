"""Several banks, layer 1 (plan A, Task 3): reserves move with every payment between banks
(gross), the treasury at the central bank, and the per-bank identity R + L = D + A + E."""

import numpy as np
import pytest
from econostockes.bank import Bank
from econostockes.banking import BankingConfig
from econostockes.books import BankBooks
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.record import BanksRecord
from test_causal_checks import DEATH_POLICY, FIRM_TYPES

BANK = dict(bank_enabled=True, price_response_enabled=True)
TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")


def economy(money=None, banking=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


def reserves(e):
    return np.array([bank.reserves for bank in e.banks], dtype=np.int64)


def at_bank(e, b, skip=()):
    return next(i for i in range(e.config.n_agents) if e.deposit_bank[i] == b and i not in skip)


def test_books_post_and_gaps():
    banks = [Bank(5, 3, deposits=10), Bank(0, 3, deposits=0)]
    books = BankBooks(banks)
    assert books.cb == 2 and [b.reserves for b in banks] == [15, 0]
    books.post(0, 0, 9)  # inside one bank: nothing
    books.post(0, 1, 0)  # 0 coins: nothing
    assert [b.reserves for b in banks] == [15, 0]
    books.post(0, 1, 4)
    books.post(books.cb, 0, 3)
    books.post(1, books.cb, 1)
    assert [b.reserves for b in banks] == [14, 3]
    books.post_many(np.array([0, 1, 1]), 2, np.array([2, 0, 3]))
    assert [b.reserves for b in banks] == [12, 0]
    assert books.gaps(np.array([10, 0])).tolist() == [12 - 10 - 5, 0]
    with pytest.raises(ValueError, match="coins"):
        books.post(0, 1, -1)
    with pytest.raises(ValueError, match="coins"):
        books.post_many(np.array([0]), np.array([1]), np.array([-2]))


def test_reserves_start_as_deposits_plus_capital():
    e = economy(MoneyConfig(**BANK, bank_equity_init=0.03), BankingConfig(**TEN), n=300)
    deposits = e.deposits_by_bank()
    for b, bank in enumerate(e.banks):
        assert bank.reserves == int(deposits[b]) + bank.equity0
        assert bank.advances == 0
    assert (e.bank_identity_gaps() == 0).all()
    one = economy(MoneyConfig(**BANK, bank_equity_init=0.03), BankingConfig(), n=300)
    assert one.bank.reserves == 300 * 100 + 900


def test_bank_with_no_depositors_has_no_reserves():
    # ruling S2: the empty bank's reserves and gap are 0, also after months run
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN), n=4)
    empty = [b for b in range(10) if not (e.deposit_bank == b).any()]
    assert empty and all(e.banks[b].reserves == 0 for b in empty)
    run(e, 3)
    assert (e.bank_identity_gaps() == 0).all()
    assert all(e.banks[b].book_gap(0) == 0 for b in empty)


def test_wage_between_banks_moves_reserves():
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN))
    head = at_bank(e, 0)
    worker = at_bank(e, 1)
    before = reserves(e)
    e._pay_wage(head, worker, 30)
    moved = reserves(e) - before
    assert moved[0] == -30 and moved[1] == 30 and (np.delete(moved, [0, 1]) == 0).all()
    assert (e.bank_identity_gaps() == 0).all()
    # inside one bank nothing moves
    other = at_bank(e, 0, skip=(head,))
    before = reserves(e)
    e._pay_wage(head, other, 20)
    assert (reserves(e) == before).all() and (e.bank_identity_gaps() == 0).all()


def test_spending_waits_at_the_cb_until_clearing():
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN), k=4)
    start = reserves(e)
    for a in range(60):
        e._expenditure_rule(a)
    spent = int(e._spent.sum())
    assert spent > 0
    assert int(start.sum() - reserves(e).sum()) == spent  # the coins wait at the CB
    assert (e.bank_identity_gaps() == 0).all()
    # goods at one node: its spending is paid to the owner, the other nodes refund
    node = int(np.argmax(e._spent))
    owner = next(i for i in range(e.config.n_agents) if e.home[i] == node)
    e.goods[owner] = 3
    e._clear_markets()
    assert (e.bank_identity_gaps() == 0).all()
    assert int(reserves(e).sum()) == int(start.sum())  # no tax: every coin is back at a bank
    assert int(e.money.sum()) == 200 * 100


def test_treasury_at_cb_moves_reserves():
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN))
    agent = at_bank(e, 2)
    e.treasury = 10  # coins at the CB (this test checks the bank books only)
    before = reserves(e)
    eligible = np.zeros(e.config.n_agents, dtype=bool)
    eligible[agent] = True
    assert e._pay_welfare(eligible) == 10
    moved = reserves(e) - before
    assert moved[2] == 10 and moved.sum() == 10 and e.treasury == 0
    assert (e.bank_identity_gaps() == 0).all()
    assert e._treasury_bank == e._books.cb
    # the treasury at bank 0 (one bank): welfare moves no reserves
    one = economy(MoneyConfig(**BANK), BankingConfig())
    one.treasury = 10
    one.money[0] -= 10
    r = one.bank.reserves
    one._pay_welfare(eligible)
    assert one._treasury_bank == 0 and one.bank.reserves == r
    assert (one.bank_identity_gaps() == 0).all()


def test_recapitalisation_splits_the_treasury_pro_rata():
    # controller ruling: after all banks' taxes the treasury's min(sum of needs, treasury) is
    # split over the needs with pro_rata_cuts; the rest is created
    e = economy(MoneyConfig(bank_enabled=True, bank_equity_init=0.0,
                            firm_credit_enabled=False), BankingConfig(**TEN))
    for b, need in ((1, 30), (3, 10)):
        agent = at_bank(e, b)
        e.banks[b].lend_household(agent, need, 0, 1)
        e.money[agent] += need
        e.banks[b].household_write_off(agent)
    payer = at_bank(e, 0)
    e.money[payer] -= 20
    e.treasury += 20
    e._post(0, e._treasury_bank, 20)
    assert (e.bank_identity_gaps() == 0).all() and e.money_identity_gap() == 0
    before = reserves(e)
    e._bank_month_end()
    for b, treasury, created in ((1, 15, 15), (3, 5, 5)):
        month = e.banks[b].month
        assert (month.recap_from_treasury, month.recap_created) == (treasury, created)
        assert e.banks[b].equity == 0
    assert e.treasury == 0
    moved = reserves(e) - before
    assert moved[1] == 30 and moved[3] == 10 and moved.sum() == 40
    assert (e.bank_identity_gaps() == 0).all() and e.money_identity_gap() == 0


def test_identity_every_month_ten_banks():
    # ruling S6: an issuance path that moves coins (each share of 400 / 200 agents is 2)
    money = MoneyConfig(**BANK, issuance_path=(400, -400) * 6)
    e = economy(money, BankingConfig(**TEN), k=4, seed=5, policy=DEATH_POLICY,
                system=FIRM_TYPES)
    issued = withdrawn = 0
    for _ in range(12):
        m = e.step_month().monetary
        assert m.identity_gap == 0
        banks = m.banks
        assert isinstance(banks, BanksRecord)
        assert (banks.book_gap == 0).all() and (e.bank_identity_gaps() == 0).all()
        assert (banks.reserves + banks.loans
                == banks.deposits + banks.advances + banks.equity).all()
        assert banks.loans.sum() == m.loans and banks.equity.sum() == m.bank_equity
        assert banks.new_loans.sum() == m.new_loans
        assert banks.interest_paid.sum() == m.interest_paid
        assert banks.deposits.sum() + e.treasury == m.money_stock  # _spent is 0 at month end
        assert banks.deposit_rate.shape == (10,)
        issued += m.issued
        withdrawn += m.withdrawn
    assert issued > 0 and withdrawn > 0
    assert m.loans > 0 and len(set(reserves(e).tolist())) > 1


def test_one_bank_reserves_are_the_base():
    money = MoneyConfig(**BANK, issuance_path=(400, -400) * 6)
    for banking in (BankingConfig(), BankingConfig(treasury_at_cb=True)):
        e = economy(money, banking, k=4, seed=5, policy=DEATH_POLICY, system=FIRM_TYPES)
        base = e._money0 + e.bank.equity0
        for _ in range(12):
            m = e.step_month().monetary
            held = 0 if banking.treasury_at_cb else e.treasury
            # with the treasury at the bank R0 = M0 + E0 + C; at the CB, R0 = that - treasury
            assert e.bank.reserves == base + m.created - e.treasury + held
            assert (e.bank_identity_gaps() == 0).all()
        assert (m.banks is None) == banking.is_default
