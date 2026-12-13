"""Several banks, layer 0 (plan A, Task 5): a failed bank's loss falls only on its own
creditors, shareholders first, then uninsured deposits, then the guarantee fund; insured
balances are never cut."""

import numpy as np
import pytest
from econostockes.banking import BankingConfig
from econostockes.dgs import GuaranteeFund, bail_in_cuts
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from test_causal_checks import DEATH_POLICY, FIRM_TYPES

BANK = dict(bank_enabled=True, price_response_enabled=True)
TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")


def economy(money=None, banking=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


def test_ten_banks_bankrupt_identities_hold_every_month():
    """Guard for the bail-in rewrite (ruling carried from Task 3): ten banks fail and are bailed
    in under "bankrupt", with issuance moving coins both ways (ruling S6); both identities hold
    exactly every month, and a treasury at the central bank never takes shares in a bail-in
    (its shares can come only from a firm's shares under the asset lock)."""
    money = MoneyConfig(**BANK, bank_failure="bankrupt", bank_equity_init=0.001,
                        issuance_path=(400, -400) * 18)
    e = economy(money, BankingConfig(**TEN), k=4, seed=1, policy=DEATH_POLICY,
                system=FIRM_TYPES)
    bail_in = issued = withdrawn = 0
    held = [0] * 10  # each bank's treasury plus firm shares at the last month end
    for _ in range(36):
        m = e.step_month().monetary
        assert m.identity_gap == 0 and e.money_identity_gap() == 0
        assert (m.banks.book_gap == 0).all() and (e.bank_identity_gaps() == 0).all()
        for b, bank in enumerate(e.banks):
            if bank.month.bank_failures:
                assert bank.treasury_shares == 0  # no firm ends between step 15 and here
            assert bank.treasury_shares <= held[b]  # only the asset lock gives it shares
            held[b] = bank.treasury_shares + int(bank.firm_shares.sum())
        bail_in += m.bail_in
        issued += m.issued
        withdrawn += m.withdrawn
    assert bail_in > 0 and issued > 0 and withdrawn > 0


ONE = dict(treasury_at_cb=True, bail_in_rule="own_creditors")
BK = MoneyConfig(**BANK, bank_failure="bankrupt")


def failed(balances, loss, treasury=0, fund=0, cover=100, dgs=True, **banking):
    """One bank with no money at month 0 (founding capital 0) whose depositors 0..n-1 hold
    `balances`, the treasury `treasury` and the fund `fund`, and whose equity is -`loss`: the
    bank lent every coin, and the head n (no money left) defaults on `loss` of it."""
    n = len(balances)
    cfg = dict(ONE, dgs_enabled=dgs, deposit_cover=cover) | banking
    e = economy(BK, BankingConfig(**cfg), n=n + 1, money_per_agent=0)
    bank = e.banks[0]
    bank.lend_firm(0, sum(balances) + treasury + fund - loss)
    bank.lend_firm(n, loss)
    e.money[:] = list(balances) + [0]  # the lent coins, moved between accounts at the bank
    e.treasury = treasury
    e._post(0, e._treasury_bank, treasury)
    if fund:
        e.fund.balance = fund
        e._post(0, e._cb_bank, fund)
    bank.firm_write_off(n)
    assert bank.equity == -loss and identities_hold(e)
    return e, bank


def identities_hold(e):
    return e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_bail_in_cuts():
    cuts, rest = bail_in_cuts(100, [300, 150, 80], [100, 100, 80])
    assert cuts.tolist() == [80, 20, 0] and rest == 0
    cuts, rest = bail_in_cuts(50, [100, 0, 120], [100, 0, 100])
    assert cuts.tolist() == [0, 0, 20] and rest == 30
    cuts, rest = bail_in_cuts(30, [-5, 10], [0, 0])  # a negative balance counts as 0
    assert cuts.tolist() == [0, 10] and rest == 20
    with pytest.raises(ValueError, match="loss"):
        bail_in_cuts(-1, [1], [0])
    with pytest.raises(ValueError, match="insured_part"):
        bail_in_cuts(1, [1], [2])


def test_loss_stays_at_the_failed_bank():
    e = economy(BK, BankingConfig(**TEN | dict(n_banks=2)), n=40)
    assert set(e.deposit_bank.tolist()) == {0, 1}
    one, zero = e.banks[1], e.banks[0]
    head = int(np.flatnonzero(e.deposit_bank == 1)[0])
    one.lend_firm(head, one.equity + 100)
    e.money[head] += one.equity + 100  # lent at its own bank: no posting
    one.firm_write_off(head)
    assert one.equity == -100 and identities_hold(e)
    before0 = (zero.equity, zero.loans, zero.shares.copy(), zero.month.bail_in)
    money, cash, treasury = e.money.copy(), e.firm_cash.copy(), e.treasury
    reserves = [bank.reserves for bank in e.banks]
    e._bank_month_end()
    assert (zero.equity, zero.loans, zero.month.bail_in) == (before0[0], before0[1], 0)
    assert (zero.shares == before0[2]).all() and zero.month.bank_failures == 0
    at0 = e.deposit_bank == 0
    assert (e.money[at0] == money[at0]).all() and (e.firm_cash == cash).all()
    assert e.treasury == treasury
    cut = money - e.money
    assert int(cut.sum()) == 100 and (cut >= 0).all() and cut[~at0].any()
    assert one.equity == 0 and one.month.bail_in == 100 and one.shares.tolist() == cut.tolist()
    assert [bank.reserves for bank in e.banks] == reserves  # a bail-in posts nothing
    assert identities_hold(e) and not one.insolvent
    rec = e._banks_record()
    assert rec.bail_in.tolist() == [0, 100] and rec.fund_paid.tolist() == [0, 0]
    assert rec.insolvent.tolist() == [False, False]


def test_insured_balances_never_cut():
    e, bank = failed([300, 150, 80], 100)
    e._bank_month_end()
    assert (np.array([300, 150, 80, 0]) - e.money).tolist() == [80, 20, 0, 0]
    assert bank.shares.tolist() == [80, 20, 0, 0] and bank.fund_shares == 0
    assert bank.equity == 0 and e.fund.balance == 0 and bank.month.dgs_paid_in == 0
    assert bank.month.bail_in == 100 and e._insured_cut == 0
    assert e._banks_record().insured_cut == 0 and identities_hold(e)
    # the old rule, still the "all_holders" arm, cuts insured coins: insured_cut sees it
    e, bank = failed([100, 100], 20, bail_in_rule="all_holders")
    e._bank_month_end()
    assert e.money.tolist() == [90, 90, 0] and e._banks_record().insured_cut == 20


def test_balance_at_cover_is_fully_insured():
    # Review Focus 1: a balance exactly at the cover, and one of 0
    e, bank = failed([100, 0, 120], 50, fund=40)
    reserves = bank.reserves
    e._bank_month_end()
    assert e.money.tolist() == [100, 0, 100, 0]  # cuts [0, 0, 20]
    assert bank.shares.tolist() == [0, 0, 20, 0] and bank.fund_shares == 30
    assert bank.total_shares() == 50 and bank.equity == 0
    assert (e.fund.balance, e.fund.debt, e.fund.created) == (10, 0, 0)
    assert (bank.month.bail_in, bank.month.dgs_paid_in, bank.month.dgs_created) == (20, 30, 0)
    assert bank.reserves == reserves + 30  # the fund pays CB -> b
    assert e.money.min() >= 0 and identities_hold(e)
    assert e._banks_record().fund_paid.tolist() == [30]


def test_fund_short_borrows_then_creates():
    e, bank = failed([100, 100, 0], 30, treasury=5, fund=10)
    created, reserves = e.money_created(), bank.reserves
    e._bank_month_end()
    assert e.money.tolist() == [100, 100, 0, 0] and bank.month.bail_in == 0
    assert (e.fund.balance, e.fund.debt, e.fund.created, e.treasury) == (0, 5, 15, 0)
    assert bank.fund_shares == 30 and bank.equity == 0 and not bank.insolvent
    assert (bank.month.dgs_paid_in, bank.month.dgs_created) == (30, 15)
    assert e.money_created() == created + 15 and bank.reserves == reserves + 30
    assert identities_hold(e)
    rec = e._banks_record()
    assert (rec.fund_created, rec.fund_debt, rec.dgs_fund) == (15, 5, 0)
    # a treasury at bank 0 lends the same way (posted 0 -> CB, then CB -> 0)
    e, bank = failed([100, 100, 0], 30, treasury=5, fund=10, cover=200, treasury_at_cb=False)
    e._bank_month_end()
    assert bank.month.bail_in == 5 and e.treasury == 0  # the treasury is uninsured
    assert (e.fund.balance, e.fund.debt, e.fund.created) == (0, 0, 15)
    assert identities_hold(e)


def test_treasury_at_cb_not_bailed_in():
    for rule in ("own_creditors", "all_holders"):
        e, bank = failed([50, 50], 20, treasury=100, dgs=False, bail_in_rule=rule)
        e._bank_month_end()
        assert e.treasury == 100 and bank.treasury_shares == 0
        assert e.money.tolist() == [40, 40, 0] and bank.equity == 0 and identities_hold(e)
    # a treasury banking at the failed bank is one of its uninsured creditors
    e, bank = failed([50, 50], 20, treasury=100, dgs=False, treasury_at_cb=False)
    e._bank_month_end()
    assert e.treasury == 90 and bank.treasury_shares == 10
    assert e.money.tolist() == [45, 45, 0] and identities_hold(e)


def test_fund_off_remainder_stays_negative_equity():
    # ruling S4: no coin created, no treasury money used; the bank is flagged. Under
    # "all_holders" with the treasury at the CB this is the case the old H >= X assert crashed on.
    for rule in ("own_creditors", "all_holders"):
        e, bank = failed([10, 0], 30, treasury=50, dgs=False, bail_in_rule=rule)
        created = e.money_created()
        e._bank_month_end()
        assert e.money.tolist() == [0, 0, 0] and e.treasury == 50
        assert bank.equity == -20 and bank.insolvent and bank.month.bank_failures == 1
        assert e.money_created() == created and bank.created == 0
        assert identities_hold(e) and e._banks_record().insolvent.tolist() == [True]


def test_fund_paid_dividends_on_its_shares():
    for debt, to_treasury, to_balance in ((0, 0, 60), (25, 25, 35)):
        e, bank = failed([100, 0, 120], 50, fund=40)
        e._bank_month_end()  # fund shares 30 of 50, agent 2 holds 20
        target = bank.capital_target(e.money_config.capital_target_ratio)
        bank.start_month()
        e.fund.debt = debt
        bank.equity = target + 100
        bank.month.interest_paid = 1000
        gap, gaps = e.money_identity_gap(), e.bank_identity_gaps()
        money, treasury, reserves = e.money.copy(), e.treasury, bank.reserves
        e._bank_month_end()  # payout 100 by shares: 40 to agent 2, 60 to the fund
        assert bank.month.bank_payout == 100
        assert (e.money - money).tolist() == [0, 0, 40, 0]
        assert e.fund.balance == 10 + to_balance and e.fund.debt == debt - to_treasury
        assert e.treasury == treasury + to_treasury
        assert bank.reserves == reserves - 60  # b -> CB
        assert e.money_identity_gap() == gap and (e.bank_identity_gaps() == gaps).all()


def test_ten_banks_with_the_fund_keep_both_identities():
    money = MoneyConfig(**BANK, bank_failure="bankrupt", bank_equity_init=0.001,
                        issuance_path=(400, -400) * 18)
    banking = BankingConfig(**TEN, dgs_enabled=True, deposit_cover=300)
    e = economy(money, banking, k=4, seed=1, policy=DEATH_POLICY, system=FIRM_TYPES)
    m_last = e.total_money()
    paid = lent = 0
    for _ in range(36):
        m = e.step_month().monetary
        banks = m.banks
        assert m.identity_gap == 0 and (banks.book_gap == 0).all()
        assert banks.insured_cut == 0
        # by construction, not "no bank is insolvent" (seed-dependent): the recorded flag
        # follows the bank's equity and deficit, the deficit is never negative, and no bank's
        # fund payment exceeds its covered deposits
        for b, bank in enumerate(e.banks):
            assert bank.deficit >= 0 and banks.insolvent[b] == bank.insolvent
            assert bank.insolvent == (bank.deficit > 0) and bank.deficit >= max(-bank.equity, 0)
        assert (banks.fund_paid >= 0).all() and (banks.fund_paid <= banks.covered_by_bank).all()
        assert banks.covered_by_bank.sum() == banks.covered_deposits
        assert banks.bail_in.sum() == m.bail_in and banks.fund_paid.sum() == m.dgs_paid_in
        assert banks.fund_created == e.fund.created
        parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax
                 + m.bank_payout + m.legal_costs - m.bail_in - m.invested
                 + m.issued - m.withdrawn + m.dgs_premium - m.dgs_paid_in + m.dgs_created)
        assert m.money_stock - m_last == parts
        m_last = m.money_stock
        paid += m.dgs_paid_in
        lent = max(lent, banks.fund_debt)
    assert paid > 0 and lent > 0  # the fund paid, and borrowed from the treasury


def test_fund_pay_order():
    fund = GuaranteeFund(1)
    fund.balance = 10
    assert fund.pay(30, 5) == (10, 5, 15)
    assert (fund.balance, fund.debt, fund.created) == (0, 5, 15)
    fund.balance = 50
    assert fund.pay(20, 100) == (20, 0, 0) and fund.balance == 30
    assert fund.pay(0, 100) == (0, 0, 0)
    assert fund.pay(10, -3) == (10, 0, 0)  # a negative treasury lends nothing
    with pytest.raises(ValueError, match="coins"):
        fund.pay(-1, 0)


def test_fund_pays_at_most_the_insured_total():
    # controller ruling (fix round 1): no rescue beyond cover. The bank's insured total is 10
    # (agent 0's balance), so of the remainder 30 the fund pays 10 and nothing is created.
    e, bank = failed([10, 0], 30, fund=20, cover=100)
    created = e.money_created()
    e._bank_month_end()
    assert e.money.tolist() == [10, 0, 0] and bank.month.bail_in == 0
    assert bank.month.dgs_paid_in == 10 and bank.fund_shares == 10
    assert (e.fund.balance, e.fund.debt, e.fund.created) == (10, 0, 0)
    assert e.money_created() == created
    assert bank.equity == -20 and bank.insolvent and bank.deficit == 20
    assert identities_hold(e) and e._banks_record().insolvent.tolist() == [True]


def test_insolvent_bank_takes_no_further_cuts():
    # controller ruling (fix round 1): an insolvent bank is cut again only for a loss beyond its
    # deficit, and an insolvency is one failure
    e, bank = failed([10, 0], 30, treasury=50, dgs=False)
    e._bank_month_end()
    assert bank.equity == -20 and bank.insolvent and bank.deficit == 20
    assert bank.shares.tolist() == [10, 0, 0] and bank.month.bank_failures == 1
    # next month a new depositor brings 7 coins (from the treasury at the CB): no loss beyond
    # the deficit, so nothing is cut and the shares stay
    bank.start_month()
    e.treasury -= 7
    e.money[1] += 7
    e._post(e._cb_bank, 0, 7)
    e._bank_month_end()
    assert e.money.tolist() == [0, 7, 0] and bank.shares.tolist() == [10, 0, 0]
    assert bank.month.bank_failures == 0 and bank.month.bail_in == 0
    assert bank.equity == -20 and bank.insolvent and identities_hold(e)
    # a further loss of 5 is cut from the bank's uninsured creditors; still one failure
    bank.start_month()
    bank.lend_firm(2, 5)
    e.treasury += 5
    e._post(0, e._cb_bank, 5)  # the lent coins went to the treasury at the CB
    bank.firm_write_off(2)
    assert bank.equity == -25 and identities_hold(e)
    e._bank_month_end()
    assert e.money.tolist() == [0, 2, 0] and bank.month.bail_in == 5
    assert bank.month.bank_failures == 0 and bank.shares.tolist() == [0, 5, 0]
    assert bank.equity == -20 and bank.deficit == 20 and identities_hold(e)
    # the deficit follows the equity while the bank is insolvent: a profit of 8 shrinks it
    bank.start_month()
    bank.equity += 8
    bank.month.interest_paid = 8
    e.treasury -= 8  # paid from the treasury at the CB
    e._post(e._cb_bank, 0, 8)
    e._bank_month_end()
    assert bank.equity == -12 and bank.deficit == 12 and bank.month.bail_in == 0
    assert identities_hold(e)


def test_investors_end_the_insolvency():
    e, bank = failed([10, 0], 30, treasury=50, dgs=False)
    e._bank_month_end()
    assert bank.insolvent
    bank.equity += 20  # as if investors had put in 20 coins at step 17b
    e._end_insolvency()
    assert not bank.insolvent and bank.deficit == 0
