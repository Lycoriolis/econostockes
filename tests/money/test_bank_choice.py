"""Several banks, layer 2 (plan A, Task 9): footprints in use, reviews and the logit choice
among sampled reachable banks (spec 5 "Choice and switching", 4b-a, 4b-f)."""

import math
from collections import deque

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.bank_choice import (
    bank_footprints,
    choice_probabilities,
    perceived_pd,
    reachable_banks,
    sample_candidates,
    uninsured_share,
)
from econostockes.banking import REVIEW_TRIGGERS, BankingConfig
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.system import CAPITALIST, COOPERATIVE

BANK = dict(bank_enabled=True, price_response_enabled=True)
TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")
CHOICE = dict(TEN, bank_choice_enabled=True, switch_cost=0.0, risk_penalty=0.0)
AGENT, COOP = 0, 1  # the two kinds of account that review
MOVED = REVIEW_TRIGGERS.index("moved")
REFUSED = REVIEW_TRIGGERS.index("credit_refused")
RESOLUTION = REVIEW_TRIGGERS.index("resolution")
CUT = REVIEW_TRIGGERS.index("dividend_cut")


def economy(money=None, banking=None, n=200, k=1, kind=None, seed=0, system=None, policy=None,
            **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, kind or ("random" if k > 1 else "empty"), rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


class StubRng:
    """Stands in for `_bank_rng`: `random(n)` gives `review` for every account (1.0: no
    review by hazard), a bare `random()` gives `pick` (0.999: the last option of the set),
    `integers(h)` gives 0 (the first candidate with weight)."""

    def __init__(self, review=1.0, pick=0.999):
        self.review, self.pick = review, pick

    def random(self, size=None):
        return self.pick if size is None else np.full(size, self.review)

    def integers(self, high):
        return 0


def _ring():
    graph = build_graph(10, "ring", np.random.default_rng(0))
    footprints = bank_footprints(graph, 10, "mixed", 2)
    reach = reachable_banks(graph, footprints)
    return graph, footprints, reach


def test_sample_excludes_current_and_unreachable():
    _, footprints, reach = _ring()
    node = 5
    banks = reach[node]  # [0, 1, 5, 6, 7, 8]
    at_node = np.array([node in footprints[b] for b in banks])
    rng = np.random.default_rng(1)
    seen = set()
    for _ in range(300):
        got = sample_candidates(6, banks, at_node, (1, 2), 3, rng)
        assert len(got) == 3 == len(set(got.tolist()))
        assert 6 not in got and set(got.tolist()) <= set(banks.tolist())
        seen |= set(got.tolist())
    assert seen == {0, 1, 5, 7, 8}
    # fewer candidates than k: all of them, each once
    got = sample_candidates(6, banks, at_node, (1, 2), 10, rng)
    assert sorted(got.tolist()) == [0, 1, 5, 7, 8]
    # one candidate: none other than the current bank leaves an empty sample
    assert sample_candidates(3, np.array([3]), np.array([True]), (1, 2), 3, rng).size == 0


def test_reach_zero_samples_only_banks_at_the_node():
    _, footprints, reach = _ring()
    node = 5
    banks = reach[node]
    at_node = np.array([node in footprints[b] for b in banks])
    assert banks[at_node].tolist() == [0, 1, 6, 7]  # 5 and 8 are only next door
    rng = np.random.default_rng(2)
    for _ in range(200):
        got = sample_candidates(0, banks, at_node, (0, 1), 3, rng)
        assert sorted(got.tolist()) == [1, 6, 7]
    # with reach 1/2 a bank at the node weighs twice one next door: first picks 2 : 1
    first = [int(sample_candidates(0, banks, at_node, (1, 2), 1, rng)[0]) for _ in range(6000)]
    share_at = np.mean([b in (1, 6, 7) for b in first])
    assert abs(share_at - 6 / 8) < 0.02  # weights 2, 2, 2 at the node against 1, 1


def test_choice_probabilities():
    assert np.allclose(choice_probabilities(np.zeros(3)), 1 / 3)
    p = choice_probabilities(np.array([math.log(3), 0.0, 0.0, 0.0]))
    assert p[0] == pytest.approx(0.5) and p.sum() == pytest.approx(1.0)
    # numerically stable at large utilities
    big = choice_probabilities(np.array([1000.0, 1000.0]))
    assert np.allclose(big, 0.5)


def test_perceived_pd():
    assert perceived_pd(-50, 1000) == pytest.approx(0.05)
    assert perceived_pd(100, 1000) == 0.0
    assert perceived_pd(-1, 0) == 1.0
    assert perceived_pd(5, 0) == 0.0 and perceived_pd(0, -3) == 1.0
    assert perceived_pd(-5000, 1000) == 1.0
    assert uninsured_share(300, 100) == pytest.approx(2 / 3)
    assert uninsured_share(300, 0) == 1.0 and uninsured_share(0, 100) == 0.0
    assert uninsured_share(50, 100) == 0.0


@pytest.mark.parametrize("clearing", [False, True])
def test_switch_moves_the_balance_through_reserves(clearing):
    e = economy(MoneyConfig(**BANK), BankingConfig(**CHOICE, clearing_enabled=clearing), n=50)
    e._bank_rng = StubRng()
    agent, old = 7, int(e.deposit_bank[7])
    new = [b for b in range(10) if b != old][2]  # first three others sampled, the last picked
    balance = int(e.money[agent])
    # a co-op account: 40 of its head's coins put into the firm's cash at the same bank
    head = 11
    e.money[head] -= 40
    e.firm_cash[head] += 40
    e.cash_bank[head] = e.deposit_bank[head]
    e.firm_type[head] = COOPERATIVE
    coop_old = int(e.cash_bank[head])
    coop_new = [b for b in range(10) if b != coop_old][2]
    reserves = np.array([b.reserves for b in e.banks])
    gap = e.money_identity_gap()
    e._set_trigger(AGENT, "moved", agent)
    e._set_trigger(COOP, "credit_refused", head)
    e._bank_review_step()
    assert e.deposit_bank[agent] == new and e.cash_bank[head] == coop_new
    assert e.deposit_bank[head] == coop_old  # the head's own account did not review
    assert e._hh_switches == 1 and e._firm_switches == 1 and e._reviews == 2
    expect = reserves.copy()
    expect[old] -= balance
    expect[new] += balance
    expect[coop_old] -= 40
    expect[coop_new] += 40
    if clearing:
        assert [b.reserves for b in e.banks] == reserves.tolist()  # waits in the ledger
        e._books.settle()
    assert [b.reserves for b in e.banks] == expect.tolist()
    assert (e.bank_identity_gaps() == 0).all() and e.money_identity_gap() == gap


def test_no_review_no_switch():
    banking = BankingConfig(**CHOICE, hh_review_hazard=0.0, firm_review_hazard=0.0,
                            review_triggers=(), bank_footprints="mixed")
    e = economy(MoneyConfig(**BANK), banking, n=200, k=4, system=tcc.FIRM_TYPES,
                policy=tcc.DEATH_POLICY, mobility=0.5)
    first_cash = {}
    for r in run(e, 12):
        b = r.monetary.banks
        assert b.reviews == b.hh_switches == b.firm_switches == 0
        assert (b.trigger_reviews == 0).all()
        assert (b.deposit_bank == e.first_bank).all()
        for head in np.flatnonzero(r.firm_type == COOPERATIVE).tolist():
            first_cash.setdefault(head, int(b.cash_bank[head]))
            assert b.cash_bank[head] == first_cash[head]
    assert (e.deposit_bank == e.first_bank).all()


def test_trigger_reviews_next_month():
    banking = BankingConfig(**CHOICE, review_triggers=("moved",))
    e = economy(MoneyConfig(**BANK), banking, n=200, k=4, mobility=1.0)
    e._bank_rng = StubRng()  # no review by hazard; every reviewer takes the last option
    moved = []
    migrate = e._migration_rule

    def spy(a):
        before = int(e.home[a])
        migrate(a)
        if e.home[a] != before:
            moved.append(a)

    e._migration_rule = spy
    labels = e.deposit_bank.copy()
    r0 = e.step_month()
    movers = sorted(set(moved))
    assert movers, "nobody moved in month 0"
    b0 = r0.monetary.banks
    assert b0.reviews == 0 and (b0.deposit_bank == labels).all()
    moved.clear()
    r1 = e.step_month()
    b1 = r1.monetary.banks
    # a mover who founded a firm since switches as a firm (all firms are capitalist here)
    assert b1.reviews == len(movers) == b1.trigger_reviews[MOVED]
    assert b1.hh_switches + b1.firm_switches == len(movers)
    assert np.flatnonzero(b1.deposit_bank != b0.deposit_bank).tolist() == movers
    # month 1's movers review in month 2, and nobody else
    movers1 = sorted(set(moved))
    b2 = e.step_month().monetary.banks
    assert b2.reviews == len(movers1)
    assert np.flatnonzero(b2.deposit_bank != b1.deposit_bank).tolist() == movers1


def test_dividend_cut_is_a_suspension():
    e = economy(MoneyConfig(**BANK), BankingConfig(**CHOICE), n=300)
    e._bank_rng = StubRng()
    e._payouts[2] = deque([5] * 12 + [0] * 12, maxlen=24)  # suspended: a cut
    e._payouts[4] = deque([5] * 12 + [1] * 12, maxlen=24)  # lower, not suspended
    e._payouts[6] = deque([0] * 24, maxlen=24)  # never paid
    e.month = 25  # not January: no check
    e._bank_review_step()
    assert not e._triggers.any()
    e.month = 24
    e._bank_review_step()
    at_two = e.deposit_bank == 2
    assert (e._triggers[AGENT, CUT] == at_two).all() and at_two.any()
    e.month = 25
    e._bank_review_step()
    assert e._reviews == int(at_two.sum()) == e._trigger_reviews[CUT]


def test_resolution_and_refusal_triggers():
    money = MoneyConfig(**BANK, bank_failure="bankrupt")
    e = economy(money, BankingConfig(**CHOICE), n=100)
    e._bail_in(3, 5)
    assert (e._triggers[AGENT, RESOLUTION] == (e.deposit_bank == 3)).all()
    # household: the rules allow a loan, the bank's room cuts it to 0
    e._triggers[:] = False
    e._income_last[:] = 0
    poor, rich = 5, 6
    e._income_last[[poor, rich]] = 10_000
    e.banks[int(e.deposit_bank[poor])].equity = 0  # room 0
    assert e.deposit_bank[rich] != e.deposit_bank[poor]
    e._household_borrowing()
    assert e._triggers[AGENT, REFUSED].tolist() == [i == poor for i in range(100)]
    assert e._household_debt(rich) > 0 and e._household_debt(poor) == 0
    # firm: a shortfall inside the line but over the main bank's room is a refusal
    e._triggers[:] = False
    head = poor
    e.firm_type[head] = CAPITALIST
    e.firm_line[head] = 500
    assert not e._borrow_for_wage(head, 200)
    assert e._triggers[AGENT, REFUSED, head]
    e._triggers[:] = False
    assert not e._borrow_for_wage(head, 600)  # beyond the line: the rules refuse, no trigger
    assert not e._triggers.any()


def test_choice_off_draws_nothing_from_the_bank_stream():
    e = economy(MoneyConfig(**BANK), BankingConfig(**TEN), n=100, k=4)
    state = e._bank_rng.bit_generator.state
    run(e, 3)
    assert e._bank_rng.bit_generator.state == state


def test_switching_keeps_both_identities_and_stays_within_reach():
    money = MoneyConfig(**BANK, **tcc.EVERY_CREDIT_SWITCH, bank_equity_init=0.01)
    banking = BankingConfig(**TEN, bank_choice_enabled=True, switch_cost=1.0,
                            hh_review_hazard=0.2, firm_review_hazard=0.2,
                            bank_footprints="mixed", dgs_enabled=True, clearing_enabled=True)
    e = economy(money, banking, n=300, k=6, seed=3, system=tcc.FIRM_TYPES,
                policy=tcc.DEATH_POLICY, mobility=0.2)
    first = e.deposit_bank.copy()
    home, labels, cash = e.home.copy(), e.deposit_bank.copy(), e.cash_bank.copy()
    coops = set()
    heads = (e.firm_type == CAPITALIST) & e._firm_owner  # firms' working accounts at review
    switches = firm_switches = 0
    for _ in range(24):
        r = e.step_month()
        m = r.monetary
        b = m.banks
        assert m.identity_gap == 0 and (b.book_gap == 0).all()
        assert r.agent_money.min() >= 0 and r.firm_cash.min() >= 0
        assert (b.deposit_bank == e.deposit_bank).all() and (b.cash_bank == e.cash_bank).all()
        changed = np.flatnonzero(b.deposit_bank != labels)
        head_switches = int(np.count_nonzero(heads[changed]))
        assert len(changed) == b.hh_switches + head_switches
        assert b.firm_switches >= head_switches
        # a switch goes to a bank reachable from the node the account had at its review
        assert all(b.deposit_bank[i] in e.reachable_banks[home[i]] for i in changed)
        # co-ops alive last month and not founded again since keep their cash bank or switch
        kept = [c for c in coops
                if r.firm_type[c] == COOPERATIVE and e._founded_month[c] < e.month - 1]
        moved_cash = [c for c in kept if b.cash_bank[c] != cash[c]]
        assert all(b.cash_bank[c] in e.reachable_banks[home[c]] for c in moved_cash)
        switches += b.hh_switches
        firm_switches += b.firm_switches
        labels, cash, home = b.deposit_bank.copy(), b.cash_bank.copy(), r.agent_home.copy()
        coops = set(np.flatnonzero(r.firm_type == COOPERATIVE).tolist())
        heads = (r.firm_type == CAPITALIST) & (r.agent_firm == np.arange(len(r.agent_firm)))
    assert (e.first_bank == first).all()
    assert switches > 0 and firm_switches > 0


def test_switched_firm_owes_two_banks_and_repays_each():
    # ruling N13: a switch moves the main bank, the old loan stays with its lender
    money = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1)
    e = economy(money, BankingConfig(**CHOICE), n=50)
    e._bank_rng = StubRng()
    head = 5
    e._hire(head, 6)
    e.firm_type[head] = CAPITALIST
    e.firm_line[head] = 500
    old = int(e.deposit_bank[head])
    assert e._borrow_for_wage(head, 30)
    e._set_trigger(AGENT, "moved", head)
    e._bank_review_step()
    new = int(e.deposit_bank[head])
    assert new != old and e._main_bank(head) == new and e._firm_switches == 1
    assert e._hh_switches == 0  # a capitalist head with staff counts once, as a firm
    assert e._borrow_for_wage(head, 20)
    assert e.banks[old].firm_debt[head] == 30 and e.banks[new].firm_debt[head] == 20
    assert e._firm_owed(head) == 50 and e._unused_line(head) == 450
    e._firm_repayments()  # firm_loan_term 1: each lender is paid its own balance
    for b, amount in ((old, 30), (new, 20)):
        assert e.banks[b].firm_debt[head] == 0 and e.banks[b].month.principal_repaid == amount
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_capitalist_head_with_staff_reviews_at_the_firm_hazard():
    banking = BankingConfig(**CHOICE, hh_review_hazard=0.0, firm_review_hazard=1.0,
                            review_triggers=())
    e = economy(MoneyConfig(**BANK), banking, n=50)
    head, solo = 5, 9
    e._hire(head, 6)
    e.firm_type[head] = CAPITALIST
    e.firm_type[solo] = CAPITALIST  # no staff: an agent like any other
    e._bank_rng = StubRng(review=0.5)  # every draw 0.5: below 1, not below 0
    old = e.deposit_bank.copy()
    e._bank_review_step()
    assert e._reviews == 1
    assert np.flatnonzero(e.deposit_bank != old).tolist() == [head]
    assert e._firm_switches == 1 and e._hh_switches == 0
