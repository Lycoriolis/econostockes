"""Several banks, layer 0 (plan A, Task 2): per-bank books, routing, month-0 assignment and
share registers (spec 4b-f)."""

from collections import deque
from dataclasses import replace

import numpy as np
from econostockes.bank_choice import assign_initial_banks, bank_footprints, reachable_banks
from econostockes.banking import BankingConfig
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import INVESTOR_WINDOW_MONTHS, MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import CAPITALIST, COOPERATIVE, SystemConfig

BANK = dict(bank_enabled=True, price_response_enabled=True)
TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")
HH = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, bank_equity_init=0.1)
FIRM = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1)


def economy(money=None, banking=None, n=200, k=1, kind=None, seed=0, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, kind or ("random" if k > 1 else "empty"), rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, None, system,
                   money_config=money, banking=banking)


def test_one_bank_draws_nothing():
    off = economy(None, None, k=4)
    one = economy(MoneyConfig(**BANK), BankingConfig(), k=4)
    assert one.rng.bit_generator.state == off.rng.bit_generator.state
    assert one.banks == [one.bank] and one._bank_rng is None
    assert (one.deposit_bank == 0).all() and (one.cash_bank == 0).all()
    # several banks draw only from the spawned stream: the economy's own is untouched
    ten = economy(MoneyConfig(**BANK), BankingConfig(**TEN), k=4)
    assert ten.rng.bit_generator.state == off.rng.bit_generator.state
    assert ten.bank is None and len(ten.banks) == 10 and ten._bank_rng is not None
    assert off.banks == [] and off.bank is None


def test_footprints_on_a_ring():
    graph = build_graph(10, "ring", np.random.default_rng(0))
    footprints = bank_footprints(graph, 10, "mixed", 2)
    assert footprints[0].tolist() == footprints[1].tolist() == list(range(10))
    assert set(footprints[2].tolist()) == {0, 1, 9}
    assert set(footprints[9].tolist()) == {7, 8, 9}
    assert reachable_banks(graph, footprints)[5].tolist() == [0, 1, 5, 6, 7, 8]
    national = bank_footprints(graph, 3, "national", 2)
    assert all(f.tolist() == list(range(10)) for f in national)
    assert all(r.tolist() == [0, 1, 2] for r in reachable_banks(graph, national))


def test_month0_assignment_uniform_among_reachable():
    graph = build_graph(10, "ring", np.random.default_rng(0))
    home = np.arange(5000) % 10
    national = reachable_banks(graph, bank_footprints(graph, 10, "national", 2))
    counts = np.bincount(assign_initial_banks(home, national, np.random.default_rng(1)),
                         minlength=10)
    assert (np.abs(counts - 500) <= 100).all()
    mixed = reachable_banks(graph, bank_footprints(graph, 10, "mixed", 2))
    rng = np.random.default_rng(2)
    banks = assign_initial_banks(home, mixed, rng)
    assert all(b in mixed[h] for h, b in zip(home, banks))
    # one integers call over the per-account sizes
    other = np.random.default_rng(2)
    other.integers(np.array([len(mixed[h]) for h in home]))
    assert rng.bit_generator.state == other.bit_generator.state
    # the economy assigns its agents the same way
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN, bank_footprints="mixed"), n=500,
                k=10, kind="ring")
    assert all(b in e.reachable_banks[h] for h, b in zip(e.home, e.deposit_bank))
    assert len(set(e.deposit_bank.tolist())) == 10


def test_founding_capital_and_registers_per_bank():
    money = MoneyConfig(bank_enabled=True, bank_equity_init=0.03)
    e = economy(money, BankingConfig(**TEN), n=300, money_per_agent=7)
    for b, bank in enumerate(e.banks):
        mine = e.deposit_bank == b
        # floor(0.03 x 7 x depositors)
        assert bank.equity0 == bank.equity == 21 * int(mine.sum()) // 100
        assert (bank.shares == np.where(mine, 7, 0)).all()
        assert bank.treasury_shares == 0 and not bank.firm_shares.any()
    assert sum(bank.total_shares() for bank in e.banks) == e.total_money() == 2100
    assert e.money_identity_gap() == 0
    # an ending firm's shares go to the treasury at every bank
    e.banks[2].firm_shares[0] = 5
    e.banks[7].firm_shares[0] = 3
    e._end_firm(0)
    assert e.banks[2].treasury_shares == 5 and e.banks[7].treasury_shares == 3
    assert not any(bank.firm_shares.any() for bank in e.banks)
    # one bank: today's capital, and no register outside "bankrupt"
    one = economy(money, n=300, money_per_agent=7)
    assert one.bank.equity0 == 63 and one.bank.total_shares() == 0


def test_bank_with_no_depositors():
    money = MoneyConfig(**BANK, bank_failure="bankrupt")
    e = economy(money, BankingConfig(**TEN), n=4)
    empty = [b for b in range(10) if not (e.deposit_bank == b).any()]
    assert len(empty) >= 6
    for b in empty:
        bank = e.banks[b]
        assert bank.equity == bank.equity0 == 0 and bank.total_shares() == 0
    run(e, INVESTOR_WINDOW_MONTHS + 2)  # months run, the investors' step included
    assert e.money_identity_gap() == 0
    for b in empty:
        assert e.banks[b].total_shares() == 0 and e.banks[b].month.bank_payout == 0
    # a profit at a bank with no shareholders: the payout is skipped, nothing divides by 0
    bank = e.banks[empty[0]]
    before = e.money.copy()
    bank.month.interest_paid = 10
    bank.equity += 10
    e._bank_month_end()
    assert bank.month.bank_payout == 0 and bank.equity == 10
    assert (e.money == before).all()


def two_loans(own, money=40):
    """Agent 0 banks at `own` and owes 30 at bank 1 and 30 at bank 3, each due in one month;
    it holds `money` (the rest moved to agent 2, so the identity holds)."""
    e = economy(HH, BankingConfig(**TEN))
    e.deposit_bank[0] = own
    for b in (1, 3):
        e.banks[b].lend_household(0, 30, 0, 1)
    e.money[0] += 60
    e.money[2] += e.money[0] - money
    e.money[0] = money
    return e


def test_loans_at_two_banks_paid_own_bank_first_and_claimed_pari_passu():
    # Review Focus 2, under ruling S9: all-or-nothing per lender, own bank first
    for own, paid, missed in ((1, 1, 3), (3, 3, 1), (0, 1, 3)):
        e = two_loans(own)
        e._household_instalments()
        assert 0 not in e.banks[paid].hh_loans and e.banks[paid].hh_missed[0] == 0
        assert e.banks[missed].household_debt(0) == 30 and e.banks[missed].hh_missed[0] == 1
        assert e.money[0] == 10 and e._agent_instalments[0] == 60
        assert e._household_debt(0) == 30 and e._instalments_due(0) == 30
        assert e.money_identity_gap() == 0
    # at death the estate of 20 is split pari passu by claim; both write off the rest
    e = two_loans(1, money=20)
    e._bank_claim_at_death(0)
    assert e.money[0] == 0
    for b in (1, 3):
        assert e.banks[b].month.principal_repaid == 10
        assert e.banks[b].month.hh_write_offs == 20 and 0 not in e.banks[b].hh_loans
    assert e.money_identity_gap() == 0
    # a ban at any bank bars credit; a death clears every bank's count and ban
    e = two_loans(1)
    e.banks[5].ban_until[0] = 99
    e.banks[3].hh_missed[0] = 2
    assert e._banned(0)
    e._die(0)
    assert not e._banned(0) and not any(bank.hh_missed[0] for bank in e.banks)


def test_household_borrows_at_its_own_bank():
    e = economy(HH, BankingConfig(**TEN))
    e.deposit_bank[0] = 6
    e._income_last[0] = 100
    e.money[2] += e.money[0]
    e.money[0] = 0
    e._household_borrowing()
    assert e.banks[6].household_debt(0) > 0
    assert sum(bank.household_debt(0) for bank in e.banks) == e.banks[6].household_debt(0)
    # the loan stays with its lender after the account moves
    e.deposit_bank[0] = 2
    assert e.banks[6].household_debt(0) == e._household_debt(0) > 0
    assert e.money_identity_gap() == 0


def test_firm_borrows_at_its_main_bank():
    system = SystemConfig(firm_type_weights=(0.5, 0.5, 0.0))
    e = economy(FIRM, BankingConfig(**TEN), system=system)
    e._hire(0, 1)
    e.firm_type[0] = COOPERATIVE
    e.deposit_bank[0] = 2
    e._firm_founded(0)
    assert e.cash_bank[0] == 2
    e.cash_bank[0] = 4
    assert e._main_bank(0) == 4
    e.firm_line[0] = 50
    assert e._borrow_for_wage(0, 20)
    assert e.banks[4].firm_debt[0] == 20 and e.firm_cash[0] == 20
    assert sum(int(bank.firm_debt[0]) for bank in e.banks) == 20
    # the unused line is the line less what the firm owes at every bank (debt + suspense)
    e.banks[6].lend_firm(0, 10)
    e.firm_cash[0] += 10
    e.banks[6].firm_suspense[0] = 5
    assert e._firm_owed(0) == 35 and e._unused_line(0) == 15
    # a capitalist head borrows at its own deposit bank, whatever its cash bank says
    e._hire(5, 6)
    e.firm_type[5] = CAPITALIST
    e.deposit_bank[5] = 7
    e.cash_bank[5] = 1
    e.firm_line[5] = 40
    assert e._main_bank(5) == 7 and e._borrow_for_wage(5, 15)
    assert e.banks[7].firm_debt[5] == 15 and e.banks[1].firm_debt[5] == 0
    e.banks[6].firm_suspense[0] = 0
    assert e.money_identity_gap() == 0


def test_step10_repays_each_lender():
    e = economy(FIRM, BankingConfig(**TEN))
    e._hire(5, 6)
    e.firm_type[5] = CAPITALIST
    for b, amount in ((3, 10), (7, 20)):
        e.banks[b].lend_firm(5, amount)
        e.money[5] += amount
    e._firm_repayments()
    # firm_loan_term 1: each lender is paid its whole balance and its interest
    for b, amount in ((3, 10), (7, 20)):
        assert e.banks[b].firm_debt[5] == 0 and e.banks[b].month.principal_repaid == amount
    assert e._firm_owed(5) == 0 and e.money_identity_gap() == 0


def test_coop_end_recovers_from_both_lenders_pari_passu():
    # Review Focus 3 under ruling S9: cash 60 against 50 at bank 1 and 40 at bank 4
    system = SystemConfig(firm_type_weights=(0.5, 0.5, 0.0))
    e = economy(FIRM, BankingConfig(**TEN), system=system)
    e._hire(0, 1)
    e.firm_type[0] = COOPERATIVE
    for b, amount in ((1, 50), (4, 40)):
        e.banks[b].lend_firm(0, amount)
    e.firm_cash[0] = 60
    e.money[2] += 30  # 90 lent, 60 held as cash
    assert e._is_coop_debt(0)
    e._end_firm(0)
    for b, paid, written in ((1, 33, 17), (4, 27, 13)):
        assert e.banks[b].month.principal_repaid == paid
        assert e.banks[b].month.firm_write_offs == written and e.banks[b].firm_debt[0] == 0
    assert e.firm_cash[0] == 0 and e.money_identity_gap() == 0


def test_payout_goes_to_the_banks_own_shareholders():
    def profit_at(money, b):
        e = economy(money, BankingConfig(**TEN))
        payer = int(np.flatnonzero(e.deposit_bank != b)[0])
        bank = e.banks[b]
        e.money[payer] -= 100  # 100 of interest received
        bank.equity += 100
        bank.coins_out -= 100
        bank.month.interest_paid += 100
        return e, payer

    e, payer = profit_at(MoneyConfig(bank_enabled=True, bank_equity_init=0.1), 3)
    before = e.money.copy()
    e._bank_month_end()
    gained = e.money - before
    mine = e.deposit_bank == 3
    n3 = int(mine.sum())
    assert (gained[mine] == 60 // n3).all() and not gained[~mine].any()
    assert e.banks[3].month.bank_payout == 60 // n3 * n3
    assert sum(bank.month.bank_payout for bank in e.banks) == e.banks[3].month.bank_payout
    assert e.money_identity_gap() == 0
    # the treasury as owner takes it all
    e, _ = profit_at(MoneyConfig(bank_enabled=True, bank_equity_init=0.1,
                                 bank_owner="treasury"), 3)
    before = e.money.copy()
    e._bank_month_end()
    assert e.treasury == 60 and (e.money == before).all()


def test_ten_banks_keep_the_identity_every_month():
    policy = replace(MIXED_ECONOMY_POLICY, death_rate=0.01, estate_tax_rate=0.3)
    system = SystemConfig(firm_type_weights=(0.8, 0.15, 0.05))
    for failure in ("recapitalise", "bankrupt"):
        rng = np.random.default_rng(5)
        graph = build_graph(4, "random", rng)
        e = Economy(EconomyConfig(n_agents=200), graph, rng, policy, system,
                    money_config=MoneyConfig(**BANK, bank_failure=failure),
                    banking=BankingConfig(**TEN))
        for _ in range(24):
            m = e.step_month().monetary
            assert m.identity_gap == 0
            assert m.loans == sum(bank.loans for bank in e.banks)
            assert m.bank_equity == sum(bank.equity for bank in e.banks)
            assert (e.money >= 0).all() and (e.firm_cash >= 0).all() and e.treasury >= 0
        assert m.loans > 0 and sum(bank.loans > 0 for bank in e.banks) == 10


def test_investors_take_banks_by_return_on_equity():
    money = MoneyConfig(bank_enabled=True, bank_failure="bankrupt", invest_share=0.5)
    e = economy(money, BankingConfig(**TEN), n=200)
    e._inflation_year = 0.0
    e.money[1:] = 0
    e.money[0] = 1000
    for b, profit in ((2, 1), (5, 3)):  # bank 5 earned more on the same equity
        bank = e.banks[b]
        bank.profit_window = deque([profit] * INVESTOR_WINDOW_MONTHS,
                                   maxlen=INVESTOR_WINDOW_MONTHS)
        bank.equity_window = deque([1000], maxlen=INVESTOR_WINDOW_MONTHS)
        bank.equity0 = 10_000  # target far above equity
    e._investor_step()
    assert e.banks[5].month.invested == 500 and e.banks[2].month.invested == 250
    assert e.money[0] == 250
