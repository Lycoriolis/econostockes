"""Legal form (owner-credit plan, task 2): at step 4 a capitalist head short of a household
instalment draws the gap from its firm, a sole proprietor from all its cash, a company within
the two distribution tests (MBCA 6.40); all or nothing, lenders in index order."""

from econostockes.money import monthly_rate_ppb
from econostockes.system import CAPITALIST
from test_survival_books import BOOKS, _firm
from test_survival_draws import _start_books
from test_survival_helpers import survival_economy

HEAD, A = 0, 1


def _economy(seed=3, **kw):
    kw.setdefault("legal_form", True)
    return survival_economy(seed, capital=BOOKS, firm_books=True, guarantee=True,
                            posted_wage=True, **kw)


def _at_bank_zero(e, head=HEAD):
    e.deposit_bank[head] = 0
    e.cash_bank[head] = 0


def _loan(e, b, instalment, agent=HEAD):
    bank = e.banks[b]
    bank.lend_household(agent, 100, monthly_rate_ppb(0.12), 24)
    bank.hh_loans[agent][-1].instalment = instalment


def _identities(e, before):
    """The setting up of coins by hand leaves a constant offset; the instalments keep it."""
    assert e.firm_cash_gap() == 0
    assert (e.bank_identity_gaps() == before).all()


def test_sole_proprietor_pays_from_firm_cash():
    e = _economy()
    _firm(e, HEAD, [], cash=100, money=10)
    _at_bank_zero(e)
    _loan(e, 0, 30)
    _start_books(e)
    before = e.bank_identity_gaps().copy()
    e._household_instalments()
    assert e.firm_cash[HEAD] == 80 and e._draws[HEAD] == 0 and e.money[HEAD] == 0
    assert all(b.hh_missed[HEAD] == 0 for b in e.banks)
    _identities(e, before)


def test_draw_takes_undrawn_then_equity_and_books_only_profit_as_income():
    e = _economy()
    _firm(e, HEAD, [], cash=100, money=10)
    _loan(e, 0, 30)
    e._undrawn[HEAD] = 5
    equity = int(e._equity[HEAD])
    _start_books(e)
    e._household_instalments()
    assert e._undrawn[HEAD] == 0 and e._equity[HEAD] == equity - 15
    assert e._draws[HEAD] == 5  # only the undrawn-profit part is income, not returned equity
    assert e._cash_flows["draws"] == 5 and e._cash_flows["equity_returned"] == 15
    assert e.firm_cash_gap() == 0


def _company(e, cash):
    _firm(e, HEAD, [A], cash=cash, money=0)
    _at_bank_zero(e)
    wage = 50
    e._posted = lambda head: wage
    e._firm_due = lambda head: 0
    e._book_coins = lambda head, month=None: 1000
    e._firm_owed = lambda head: 0
    _loan(e, 0, 30)
    _start_books(e)


def test_company_draws_within_the_tests():
    e = _economy()
    _company(e, 100)
    e._undrawn[HEAD] = 30
    assert e._lawful_draw(HEAD) == 50
    before = e.bank_identity_gaps().copy()
    e._household_instalments()
    assert e.firm_cash[HEAD] == 70 and e._draws[HEAD] == 30
    assert all(b.hh_missed[HEAD] == 0 for b in e.banks)
    _identities(e, before)


def test_company_keeps_payroll_and_debt_due():
    e = _economy()
    _company(e, 60)
    assert e._lawful_draw(HEAD) == 10
    e._household_instalments()
    assert e.banks[0].hh_missed[HEAD] == 1
    assert e.firm_cash[HEAD] == 60 and e.money[HEAD] == 0 and e._draws[HEAD] == 0


def test_company_with_negative_book_equity_draws_nothing():
    e = _economy()
    _company(e, 100)
    e._firm_owed = lambda head: 5000
    assert e._lawful_draw(HEAD) == 0
    e._household_instalments()
    assert e.banks[0].hh_missed[HEAD] == 1 and e.firm_cash[HEAD] == 100


def test_two_lenders_served_in_order():
    e = _economy()
    _firm(e, HEAD, [], cash=40, money=0)
    e._undrawn[HEAD] = 40
    _at_bank_zero(e)
    _loan(e, 0, 30)
    _loan(e, 1, 30)
    _start_books(e)
    before = e.bank_identity_gaps().copy()
    e._household_instalments()
    assert e.banks[0].hh_missed[HEAD] == 0 and e.banks[1].hh_missed[HEAD] == 1
    assert e.firm_cash[HEAD] == 10 and e._draws[HEAD] == 30
    _identities(e, before)


def test_switch_off_unchanged():
    e = _economy(legal_form=False)
    _firm(e, HEAD, [], cash=100, money=10)
    _loan(e, 0, 30)
    e._household_instalments()
    assert e.banks[0].hh_missed[HEAD] == 1 and e.firm_cash[HEAD] == 100


def test_lawful_draw_with_real_payroll_and_due():
    """No stubs, inside real months at step 4 (before step 8 pays wages): every staffed
    head's lawful draw is at most its cash less the payroll it owes and step 10's due."""
    e = _economy(seed=3)
    seen = []
    original = e._household_instalments

    def at_step_4():
        for h in range(e.config.n_agents):
            if e.firm_type[h] == CAPITALIST and len(e._staff[h]) > 0:
                paid = e._payroll_paid.get(h, set())
                unpaid = [w for w in e._staff[h] if w not in paid]
                seen.append((h, int(e.firm_cash[h]), e._payroll_owed(h), e._firm_due(h),
                             e._lawful_draw(h), e._posted(h) * len(unpaid), len(unpaid)))
        return original()

    e._household_instalments = at_step_4
    for _ in range(3):
        e.step_month()
    assert len(seen) > 100
    assert sum(owed > 0 for _, _, owed, _, _, _, _ in seen) > 50
    assert sum(draw > 0 for *_, draw, _, _ in seen) > 0
    for h, cash, owed, due, draw, from_staff, n_unpaid in seen:
        assert owed == from_staff  # the payroll is the posted wage of each unpaid employee
        assert owed >= e._posted(h) or n_unpaid == 0
        assert draw <= max(0, cash - owed - due)
