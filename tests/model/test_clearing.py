"""Several banks, layer 1 (plan A, Task 7): payments between banks go into a clearing ledger,
netted into reserves at month end (step 17c). Sum of net positions is 0, and gross and net
settlement end every month with the same stocks."""

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.bank import Bank
from econostockes.banking import BankingConfig
from econostockes.books import BankBooks
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.system import CAPITALIST

BANK = dict(bank_enabled=True, price_response_enabled=True)
TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")


def economy(money, banking, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


def reserves(e):
    return np.array([bank.reserves for bank in e.banks], dtype=np.int64)


def at_bank(e, b, skip=()):
    return next(i for i in range(e.config.n_agents) if e.deposit_bank[i] == b and i not in skip)


def three_banks():
    return [Bank(0, 1, deposits=100) for _ in range(3)]


def test_ledger_nets_multilaterally():
    banks = three_banks()
    books = BankBooks(banks, net=True)
    cb = books.cb
    postings = ((0, 1, 50), (1, 2, 30), (2, 0, 20), (0, cb, 5))
    for payer, payee, coins in postings:
        books.post(payer, payee, coins)
    assert [b.reserves for b in banks] == [100, 100, 100]  # nothing moves before settlement
    assert [books.month_outflow(b) for b in range(3)] == [35, -20, -10]
    net = books.settle()
    assert net.tolist() == [-35, 20, 10, 5] and int(net.sum()) == 0
    assert books.month_gross == 105
    assert [b.reserves for b in banks] == [65, 120, 110]
    assert books.settle().tolist() == [0, 0, 0, 0]  # the ledger is cleared
    assert [b.reserves for b in banks] == [65, 120, 110]
    assert [books.month_outflow(b) for b in range(3)] == [35, -20, -10]  # the month's, kept
    assert books.month_positions().tolist() == [-35, 20, 10, 5]
    # the array form nets the same; gross settlement moves at once and records the same month
    for net_mode in (True, False):
        banks = three_banks()
        books = BankBooks(banks, net=net_mode)
        books.post_many(np.array([0, 1, 2, 0]), np.array([1, 2, 0, cb]),
                        np.array([50, 30, 20, 5]))
        assert [b.reserves for b in banks] == ([100] * 3 if net_mode else [65, 120, 110])
        assert books.settle().tolist() == ([-35, 20, 10, 5] if net_mode else [0, 0, 0, 0])
        assert [b.reserves for b in banks] == [65, 120, 110]
        assert books.month_positions().tolist() == [-35, 20, 10, 5]
        assert books.month_gross == 105
        books.start_month()
        assert books.month_positions().tolist() == [0, 0, 0, 0] and books.month_gross == 0
    with pytest.raises(ValueError, match="coins"):
        BankBooks(three_banks(), net=True).post(0, 1, -1)


def test_same_bank_and_cb_postings():
    # Review Focus 5, through the economy under netting
    money = MoneyConfig(bank_enabled=True, bank_equity_init=0.0, firm_credit_enabled=False,
                        issuance_path=(-4,), issuance_target="employers")
    e = economy(money, BankingConfig(**TEN, clearing_enabled=True))
    books, cb = e._books, e._cb_bank
    start = reserves(e)
    # a payment inside bank 2 makes no entry
    head = at_bank(e, 2)
    e._pay_wage(head, at_bank(e, 2, skip=(head,)), 9)
    assert not books._ledger.any() and books.month_gross == 0
    # a withdrawal of 4 at bank 1 posts 1 -> CB
    owner = at_bank(e, 1)
    e._firm_owner[owner] = True
    e.firm_type[owner] = CAPITALIST
    e._issuance_step()
    assert e._withdrawn == 4
    expect = np.zeros((cb + 1, cb + 1), dtype=np.int64)
    expect[1, cb] = 4
    assert (books._ledger == expect).all()
    # a created recapitalisation of 6 posts CB -> 0
    agent = at_bank(e, 0)
    e.banks[0].lend_household(agent, 6, 0, 1)
    e.money[agent] += 6
    e.banks[0].household_write_off(agent)
    e._recapitalise(np.array([6] + [0] * 9, dtype=np.int64))
    assert e.banks[0].month.recap_created == 6
    expect[cb, 0] = 6
    assert (books._ledger == expect).all()
    assert (reserves(e) == start).all()  # nothing moved yet: banks 0 and 1 are out by 6 and 4
    gaps = e.bank_identity_gaps()
    assert gaps[1] == 4 and gaps[0] == -6 and (np.delete(gaps, [0, 1]) == 0).all()
    net = books.settle()
    assert net[cb] == 4 - 6 and int(net.sum()) == 0  # the CB row is inside the sum
    assert net[1] == -4 and net[0] == 6
    assert (e.bank_identity_gaps() == 0).all() and e.money_identity_gap() == 0


CONFIGS = {
    # the reserves identity test's config (ruling S6: the issuance path moves coins)
    "deaths_firm_types": (dict(**BANK, issuance_path=(400, -400) * 6),
                          dict(policy=tcc.DEATH_POLICY, system=tcc.FIRM_TYPES), {}),
    # stress: every credit switch, thin capital and the fund, so bail-ins, fund payouts,
    # recapitalising investors and their postings run under netting too
    "bankrupt_dgs": (dict(**BANK, **tcc.EVERY_CREDIT_SWITCH, bank_equity_init=0.001,
                          issuance_path=(400, -400) * 6),
                     dict(policy=tcc.STAGE_2B_POLICY, system=tcc.FIRM_TYPES,
                          monthly_payroll=True, owner_keeps_payroll=True),
                     dict(dgs_enabled=True, deposit_cover=150)),
}


@pytest.mark.parametrize("name", sorted(CONFIGS))
def test_net_and_gross_give_identical_month_end_stocks(name):
    money, kw, layer0 = CONFIGS[name]
    runs = {
        clearing: economy(MoneyConfig(**money),
                          BankingConfig(**TEN, **layer0, clearing_enabled=clearing),
                          k=4, seed=5, **kw)
        for clearing in (False, True)
    }
    gross = bail_in = 0
    before = {c: reserves(e) for c, e in runs.items()}
    held = {c: np.zeros(10, dtype=np.int64) for c in runs}  # advances at the last month end
    for _ in range(12):
        recs = {c: e.step_month().monetary for c, e in runs.items()}
        for c, m in recs.items():
            banks = m.banks
            assert m.identity_gap == 0 and (banks.book_gap == 0).all()
            assert banks.net_sum == 0 == int(banks.net_position.sum()) + banks.cb_position
            # the month's payments plus the facility's moves (advances and interest) are the
            # month's change in reserves, in either mode
            assert (banks.net_position + banks.advances - held[c] - banks.slf_interest
                    == banks.reserves - before[c]).all()
            before[c], held[c] = banks.reserves, banks.advances
        off, on = recs[False].banks, recs[True].banks
        assert (off.reserves == on.reserves).all()
        assert (off.net_position == on.net_position).all() and off.cb_position == on.cb_position
        assert off.gross_cleared == on.gross_cleared
        assert not runs[True]._books._ledger.any()  # nothing posted after settlement (S3)
        gross += on.gross_cleared
        bail_in += int(on.bail_in.sum())
    assert gross > 0 and int(np.abs(on.net_position).sum()) > 0
    assert (bail_in > 0) == (name == "bankrupt_dgs")  # the stress config fails banks
    off, on = runs[False], runs[True]
    assert (off.money == on.money).all() and (off.home == on.home).all()
    assert (off.firm_cash == on.firm_cash).all() and off.treasury == on.treasury
    assert off.total_money() == on.total_money()


def test_postings_outside_the_banks_and_cb_raise():
    for net_mode in (True, False):
        books = BankBooks(three_banks(), net=net_mode)
        cb = books.cb
        for payer, payee in ((-1, 0), (0, cb + 1), (cb + 1, cb + 1), (-1, -1)):
            with pytest.raises(ValueError, match="bank index"):
                books.post(payer, payee, 5)
            with pytest.raises(ValueError, match="bank index"):
                books.post_many(np.array([0, payer]), np.array([1, payee]), np.array([1, 5]))
        assert books.month_gross == 0 and books.pending() == 0
        assert [b.reserves for b in books.banks] == [100, 100, 100]


def test_gaps_needs_one_deposit_figure_per_bank():
    books = BankBooks(three_banks())
    assert books.gaps([100, 100, 100]).tolist() == [0, 0, 0]
    for deposits in ([100, 100], [100, 100, 100, 100]):
        with pytest.raises(ValueError):
            books.gaps(deposits)
