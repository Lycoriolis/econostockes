"""Several banks, layer 2 (plan A, Task 10): one main bank per firm, a second lender only after a
refusal, the credit register and the large-exposure cap (spec 4b-e)."""

import numpy as np
import test_causal_checks as tcc
from econostockes.bank import pro_rata_cuts
from econostockes.banking import REVIEW_TRIGGERS, BankingConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.system import CAPITALIST, COOPERATIVE, SystemConfig

TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")
SECOND = dict(TEN, second_lender=True)
CHOICE = dict(SECOND, bank_choice_enabled=True, switch_cost=0.0)
FIRM = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1)
BOTH = MoneyConfig(bank_enabled=True, bank_equity_init=0.1)
REFUSED = REVIEW_TRIGGERS.index("credit_refused")
AGENT, COOP = 0, 1


def economy(money=FIRM, banking=None, n=100, k=1, seed=0, system=None, policy=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


def set_rooms(e, rooms):
    """Fix each bank's lending room (the capital rule's output) for the test."""
    for bank, room in zip(e.banks, rooms):
        bank.room = lambda config, room=room: room


def hold(e, slot, coins, other=2):
    """Leave `slot` holding `coins`, the difference paid to or from `other` (posted)."""
    extra = int(e.money[slot]) - coins
    e.money[slot] -= extra
    e.money[other] += extra
    payer, payee = int(e.deposit_bank[slot]), int(e.deposit_bank[other])
    e._post(payer, payee, extra) if extra >= 0 else e._post(payee, payer, -extra)


def capitalist(e, head=5, line=500, staff=6):
    e._hire(head, staff)
    e.firm_type[head] = CAPITALIST
    e.firm_line[head] = line
    return head, int(e._main_bank(head))


def test_refused_firm_borrows_from_second_bank_within_its_line():
    e = economy(banking=BankingConfig(**CHOICE))
    head, main = capitalist(e)
    rooms = [50] * 10
    rooms[main] = 100
    # two non-main banks share the most room: the lower index is chosen
    rich = sorted(b for b in range(10) if b != main)[3:5]
    for b in rich:
        rooms[b] = 300
    set_rooms(e, rooms)
    money = int(e.money[head])
    assert e._borrow_for_wage(head, 200)  # the main bank's room (100) cuts it: a refusal
    second = rich[0]
    assert e.second_bank[head] == second
    assert e.banks[second].firm_debt[head] == 200 and e.banks[main].firm_debt[head] == 0
    assert int(e.money[head]) == money + 200
    assert e._firm_refusals == 1 and e._triggers[AGENT, REFUSED, head]
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()
    # the relationship is kept: a later refusal goes to the same second bank, not the richest
    rooms[rich[1]] = 1000
    rooms[main] = 0
    set_rooms(e, rooms)
    assert e._borrow_for_wage(head, 50)
    assert e.banks[second].firm_debt[head] == 250 and e.banks[rich[1]].firm_debt[head] == 0
    assert e._firm_refusals == 2
    # beyond the line (500 - 250 owed): the rules refuse, no bank is asked, no refusal
    assert not e._borrow_for_wage(head, 251)
    assert e._firm_owed(head) == 250 and e._firm_refusals == 2


def test_register_stops_double_credit():
    e = economy(banking=BankingConfig(**SECOND))
    head, main = capitalist(e)
    other = (main + 1) % 10
    rooms = [10_000] * 10
    rooms[main] = 0  # the main bank refuses anything; the others have room to spare
    set_rooms(e, rooms)
    for debts in ({main: 450}, {main: 300, other: 150}):
        for b in range(10):
            e.banks[b].firm_debt[head] = 0
        for b, amount in debts.items():
            e.banks[b].firm_debt[head] = amount
        # every bank sees the firm's total debt: 50 of the line is left anywhere
        assert all(e._unused_line(head, b) == (0 if b == main else 50) for b in range(10))
        assert not e._borrow_for_wage(head, 100)
        assert e._firm_owed(head) == 450 and (e.second_bank == -1).all()
    assert e._firm_refusals == 0  # the line refused, not a bank
    assert e._borrow_for_wage(head, 50)  # refused by the main bank, lent by a second
    assert e._firm_owed(head) == 500 and e._firm_refusals == 1


def test_exposure_cap_on_households_and_firms():
    banking = BankingConfig(**TEN, large_exposure_cap=0.25)
    # firms: E 400 at the main bank allows 100 to one borrower, its room aside
    e = economy(banking=banking)
    head, main = capitalist(e)
    bank = e.banks[main]
    bank.equity = 400
    assert e._exposure(main, head) == 0 and e._exposure_room(main, head) == 100
    assert e._unused_line(head, main) == 100 and e._unused_line(head) == 100
    assert not e._borrow_for_wage(head, 150)
    assert e._firm_refusals == 1  # the line allowed it, the cap cut it
    assert e._borrow_for_wage(head, 100)
    assert e._exposure(main, head) == 100 and e._exposure_room(main, head) == 0
    assert not e._borrow_for_wage(head, 1)
    bank.equity = -5  # negative equity allows nothing
    assert e._exposure_room(main, head) == 0
    # no cap: unlimited
    free = economy(banking=BankingConfig(**TEN))
    assert free._exposure_room(0, 5) >= 10**15
    # households: one borrower's firm debt and household debt count together
    e = economy(BOTH, banking)
    e._income_last[:] = 0
    head = 7
    loner = int(np.flatnonzero(e.deposit_bank != e.deposit_bank[head])[0])
    e._income_last[[head, loner]] = 10_000
    for agent in (head, loner):
        e.banks[int(e.deposit_bank[agent])].equity = 400
    e.banks[int(e.deposit_bank[head])].lend_firm(head, 60)
    e._household_borrowing()
    assert e._household_debt(head) == 40 and e._household_debt(loner) == 100
    # the cap is now full: a second round is refused at the household's own bank
    e._income_last[[head, loner]] = 10_000
    e.money[[head, loner]] = 0
    before = e._hh_refusals
    e._household_borrowing()
    assert e._household_debt(head) == 40 and e._hh_refusals == before + 2


def test_coop_end_recovers_debt_from_both_lenders():
    # Review Focus 3 under ruling S9 (pari passu, not bank order): cash 60 against 50 at bank 1
    # and 40 at bank 4 pays [33, 27]; each lender writes off the rest
    system = SystemConfig(firm_type_weights=(0.5, 0.5, 0.0))
    e = economy(banking=BankingConfig(**SECOND), system=system)
    e._hire(0, 1)
    e.firm_type[0] = COOPERATIVE
    for b, amount in ((1, 50), (4, 40)):
        e.banks[b].lend_firm(0, amount)
    e.second_bank[0] = 4
    e.firm_cash[0] = 60
    e.money[2] += 30  # 90 lent, 60 held as cash
    e._end_firm(0)
    for b, paid, written in ((1, 33, 17), (4, 27, 13)):
        assert e.banks[b].month.principal_repaid == paid
        assert e.banks[b].month.firm_write_offs == written and e.banks[b].firm_debt[0] == 0
    assert e.firm_cash[0] == 0 and e.money_identity_gap() == 0
    e._firm_repayments()  # nothing is owed at the second bank after step 10: it ends
    assert e.second_bank[0] == -1


def test_owner_pays_both_lenders_pari_passu():
    # owner liability: a head whose firm has closed owes 50 at bank 1 and 40 at bank 4 and
    # holds 60; step 10 splits the 60 by amount due, and each lender writes off the rest
    e = economy(banking=BankingConfig(**SECOND))
    head = 5
    e.firm_type[head] = CAPITALIST  # no staff: the firm is not alive, the owner is liable
    for b, amount in ((1, 50), (4, 40)):
        e._lend_firm(head, b, amount)
    hold(e, head, 60)
    e._firm_repayments()
    due = [e.banks[b].month.interest_paid + e.banks[b].month.principal_repaid
           + e.banks[b].month.firm_write_offs for b in (1, 4)]
    paid = [e.banks[b].month.interest_paid + e.banks[b].month.principal_repaid for b in (1, 4)]
    assert paid == pro_rata_cuts(60, np.array(due)).tolist() == [33, 27]
    assert [e.banks[b].month.firm_write_offs for b in (1, 4)] == [17, 13]
    assert e.money[head] == 0 and e._firm_owed(head) == 0 and not e._owner_debt[head]
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_rollover_judges_the_firms_total_debt():
    # 60 at each of two banks, no money: each 60 alone would roll at sales 70 (PD and cap),
    # the register's 120 does not, so both lenders write off; at sales 200 both roll
    for sales, rolls in ((70, False), (200, True)):
        e = economy(banking=BankingConfig(**SECOND))
        head, main = capitalist(e)
        other = (main + 1) % 10
        for b in (main, other):
            e._lend_firm(head, b, 60)
        e.second_bank[head] = other
        hold(e, head, 0)
        e._agent_revenue[head] = sales
        e._firm_repayments()
        if rolls:
            assert e._firm_debt_total()[head] == 120 and e.second_bank[head] == other
        else:
            assert [e.banks[b].month.firm_write_offs for b in (main, other)] == [60, 60]
            assert e._firm_owed(head) == 0 and e.second_bank[head] == -1
        assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_second_relationship_ends_when_repaid():
    e = economy(banking=BankingConfig(**SECOND))
    head, main = capitalist(e)
    rooms = [1000] * 10
    rooms[main] = 0
    set_rooms(e, rooms)
    assert e._borrow_for_wage(head, 200)
    second = int(e.second_bank[head])
    assert second not in (-1, main) and e.banks[second].firm_debt[head] == 200
    e._firm_repayments()  # firm_loan_term 1: the 200 and its interest are repaid
    assert e.banks[second].firm_debt[head] == 0 and e.second_bank[head] == -1
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_no_second_lender_without_the_switch():
    e = economy(banking=BankingConfig(**TEN, bank_choice_enabled=True, switch_cost=0.0))
    head, main = capitalist(e)
    rooms = [1000] * 10
    rooms[main] = 100
    set_rooms(e, rooms)
    assert not e._borrow_for_wage(head, 200)
    assert e._firm_owed(head) == 0 and (e.second_bank == -1).all()
    assert e._firm_refusals == 1 and e._triggers[AGENT, REFUSED, head]  # still a refusal
    # one bank with the switch on: no other bank to ask
    one = economy(banking=BankingConfig(second_lender=True))
    head, main = capitalist(one)
    set_rooms(one, [100])
    assert not one._borrow_for_wage(head, 200) and one.second_bank[head] == -1


def test_record_counts_firms_at_two_banks():
    e = economy(banking=BankingConfig(**SECOND))
    head, main = capitalist(e)
    rooms = [1000] * 10
    rooms[main] = 100
    set_rooms(e, rooms)
    assert e._borrow_for_wage(head, 80)  # main bank
    assert e._borrow_for_wage(head, 150)  # refused there, lent by the second
    solo, solo_main = capitalist(e, head=20, staff=21)
    e.banks[solo_main].lend_firm(solo, 30)
    e.money[solo] += 30
    e._post(solo_main, int(e.deposit_bank[solo]), 30)
    r = e._banks_record()
    assert r.firm_refusals == 1 and r.hh_refusals == 0 and r.firms_two_banks == 1
    assert r.main_bank_debt == 110 and r.second_bank_debt == 150
    assert r.firm_debt_total == 260 == int(r.loans.sum())


def test_ten_banks_with_the_cap_and_a_second_lender_keep_the_identities():
    money = MoneyConfig(bank_enabled=True, price_response_enabled=True,
                        **tcc.EVERY_CREDIT_SWITCH, bank_equity_init=0.01)
    banking = BankingConfig(**CHOICE, large_exposure_cap=0.25, bank_footprints="mixed",
                            clearing_enabled=True, dgs_enabled=True)
    e = economy(money, banking, n=300, k=6, seed=3, system=tcc.FIRM_TYPES,
                policy=tcc.DEATH_POLICY)
    refusals = 0
    for _ in range(24):
        r = e.step_month()
        m = r.monetary
        b = m.banks
        assert m.identity_gap == 0 and (b.book_gap == 0).all()
        assert r.agent_money.min() >= 0 and r.firm_cash.min() >= 0
        assert b.firm_debt_total == int(e._firm_debt_total().sum())
        assert b.main_bank_debt + b.second_bank_debt <= b.firm_debt_total
        assert b.firms_two_banks >= 0
        refusals += b.firm_refusals + b.hh_refusals
    assert refusals > 0  # the cap binds at these small banks


def test_second_bank_is_the_one_that_can_lend_this_borrower_most():
    # the richest bank by room has no exposure room left for this firm: the bank with the
    # largest unused line (room, cap and register together) is chosen instead
    e = economy(banking=BankingConfig(**SECOND, large_exposure_cap=0.25))
    head, main = capitalist(e)
    others = sorted(b for b in range(10) if b != main)
    rich, able, tied = others[2], others[5], others[6]
    rooms = [10_000] * 10
    rooms[main] = 0
    set_rooms(e, rooms)
    for b, bank in enumerate(e.banks):
        bank.equity = 400  # exposure room 100 per borrower
    e.banks[rich].equity = 100_000  # most capital, but this firm already owes it 25,000
    e.banks[rich].firm_debt[head] = 25_000
    e.firm_line[head] = 25_400
    for b in (able, tied):
        e.banks[b].equity = 800  # exposure room 200, the most for this firm
    assert e._unused_line(head, rich) == 0
    assert e._second_lender_for(head, main) == able  # ties to the lower index
    assert e._borrow_for_wage(head, 150)
    assert e.second_bank[head] == able and e.banks[able].firm_debt[head] == 150


def test_aggregate_firm_defaults_count_firms_not_lenders():
    e = economy(banking=BankingConfig(**SECOND))
    head, main = capitalist(e)
    other = (main + 1) % 10
    for b in (main, other):
        e._lend_firm(head, b, 60)
    hold(e, head, 0)
    e._agent_revenue[head] = 70  # the total fails the rollover test: both lenders write off
    e._firm_repayments()
    m = e._monetary_record()
    assert m.firm_defaults == 1
    assert m.banks.firm_defaults[main] == 1 and m.banks.firm_defaults[other] == 1
    assert int(m.banks.firm_defaults.sum()) == 2
