"""Owner draws, injections and the investment budget (survival plan A, task 9; spec section 5,
layer 2 "Draws", "Injections"). Under `firm_books` a firm's undrawn profit (`_undrawn`: revenue
less profit tax, wages, wear and interest paid, from founding) is drawn at 10b down to its
buffer and the cash it keeps for wanted capital (`survival.owner_draw`); an owner whose
continuation test passes injects its own net money when firm cash and the line cannot meet a
payroll bill or step 10's due; the investment budget deducts step 10's true due. The firm-cash
identity stays exact with draws and injections occurring. (The buffer itself is task 6's,
`test_survival_rules.test_buffer_coins` and `test_survival_wages`.)"""

from dataclasses import replace

import pytest
from econostockes.system import CAPITALIST
from test_survival_books import BOOKS, LAYER1, _check_month, _firm
from test_survival_helpers import survival_economy

HEAD, A, B = 0, 1, 2


def _economy(seed=3, **kw):
    return survival_economy(seed, capital=BOOKS, firm_books=True, **kw)


def _start_books(e):
    """The firm-cash identity from the state a test has set."""
    e._cash_start = e._capitalist_cash()
    for term in e._cash_flows:
        e._cash_flows[term] = 0


def _no_capital_wanted(e):
    e._wanted_units = lambda head, s, k: 0


def test_draw_out_of_undrawn_profit():
    e = _economy()
    _firm(e, HEAD, [A], cash=300, money=0)
    _no_capital_wanted(e)
    e._buffer[HEAD] = 90
    e._undrawn[HEAD] = 150
    deposits = e.deposits_by_bank().copy()
    e._owner_draws()
    assert (e._draws[HEAD], e.firm_cash[HEAD], e.money[HEAD]) == (150, 150, 150)
    assert e._undrawn[HEAD] == 0 and e._cash_flows["draws"] == 150
    assert (e.deposits_by_bank() == deposits).all()  # same bank: one account to another
    e = _economy()
    _firm(e, HEAD, [A], cash=300, money=0)
    _no_capital_wanted(e)
    e._buffer[HEAD] = 90
    e._undrawn[HEAD] = 500
    e._owner_draws()
    assert (e._draws[HEAD], e.firm_cash[HEAD], e.money[HEAD]) == (210, 90, 210)
    assert e._undrawn[HEAD] == 290


def test_no_draw_without_undrawn_profit():
    e = _economy()
    _firm(e, HEAD, [A], cash=300, money=0)
    _no_capital_wanted(e)
    e._buffer[HEAD] = 90
    e._undrawn[HEAD] = -40  # losses since founding are made good first
    e._owner_draws()
    assert e._draws[HEAD] == 0 and e.firm_cash[HEAD] == 300 and e._undrawn[HEAD] == -40


def test_retention_for_wanted_capital():
    e = _economy()
    _firm(e, HEAD, [A], cash=300, money=0)
    e._buffer[HEAD] = 90
    e._undrawn[HEAD] = 150
    e.last_price[int(e.home[HEAD])] = 25.0
    e._wanted_units = lambda head, s, k: 10 if head == HEAD else 0
    e._owner_draws()
    assert e._draws[HEAD] == 0 and e.firm_cash[HEAD] == 300 and e.money[HEAD] == 0


def test_undrawn_accumulates_profit_at_10b():
    # revenue less profit tax at clearing; wages, wear and interest paid at 10b
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=0)
    cash = int(e.firm_cash[HEAD])
    e._book_revenue(HEAD, CAPITALIST, 200, int(e.home[HEAD]))
    net = int(e.firm_cash[HEAD]) - cash
    e._agent_wages_paid[HEAD] = 60
    e._wear_month[HEAD] = 7
    e._firm_interest_paid[HEAD] = 3
    e._book_undrawn()
    assert e._undrawn[HEAD] == net - 70


def test_injection_meets_payroll():
    e = _economy(posted_wage=True)
    _firm(e, HEAD, [A, B], cash=40, money=200)
    e.firm_line[HEAD] = 0
    _start_books(e)
    assert e._posted(HEAD) == 50
    e._pay_posted(HEAD, [A, B])
    assert e._injected[HEAD] == 60 and e._cash_flows["injected"] == 60
    assert e._agent_wage_income[A] == e._agent_wage_income[B] == 50
    assert e.money[HEAD] == 140 and e.firm_cash[HEAD] == 0
    assert not e._arrears[A] and not e._arrears[B] and not e._wage_unpaid[HEAD]
    assert e.firm_cash_gap() == 0
    e = _economy(posted_wage=True)
    e._household_debt = lambda agent: 180 if agent == HEAD else 0
    _firm(e, HEAD, [A, B], cash=40, money=200)
    e.firm_line[HEAD] = 0
    e._pay_posted(HEAD, [A, B])
    assert e._injected[HEAD] == 20 and e.money[HEAD] == 180
    assert e._agent_wage_income[A] == e._agent_wage_income[B] == 30
    assert e._arrears[A] and e._arrears[B] and e._wage_unpaid[HEAD]


def test_line_before_injection():
    e = _economy(posted_wage=True)
    _firm(e, HEAD, [A, B], cash=40, money=200)
    e.firm_line[HEAD] = 25
    e._pay_posted(HEAD, [A, B])
    assert e._firm_owed(HEAD) == 25 and e._injected[HEAD] == 35 and e.money[HEAD] == 165


def test_no_injection_when_test_fails():
    e = _economy(posted_wage=True)
    _firm(e, HEAD, [A, B], cash=40, money=200)
    e.firm_line[HEAD] = 0
    e._loss_months[HEAD] = e.capital.exit_patience  # 6
    e._pay_posted(HEAD, [A, B])
    assert e._injected[HEAD] == 0 and e.money[HEAD] == 200
    assert e._agent_wage_income[A] == e._agent_wage_income[B] == 20
    e = _economy(posted_wage=True)
    _firm(e, HEAD, [A, B], cash=40, money=200)
    e.firm_line[HEAD] = 0
    e._dormant_months[HEAD] = e.capital.dormancy_max + 1
    e._pay_posted(HEAD, [A, B])
    assert e._injected[HEAD] == 0 and e.money[HEAD] == 200


def test_injection_in_wright_wage():
    # without posted wages: line, then injection, then W1's draw in [0, funds]
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=10_000)
    e.firm_line[HEAD] = 0
    state = e.rng.bit_generator.state
    w = int(e.rng.integers(e.config.wage_min, e.config.wage_max + 1))
    w = round(float(e.wage_index[HEAD]) * w)
    e.rng.bit_generator.state = state
    e._pay_one(HEAD, A, *e._wage_draw_terms(HEAD))
    assert e._injected[HEAD] == w and e._agent_wage_income[A] == w
    assert e.money[HEAD] == 10_000 - w and e.firm_cash[HEAD] == 0


def _due_80(e):
    _firm(e, HEAD, [A], cash=0, money=200)
    e.firm_line[HEAD] = 100
    e._lend_firm(HEAD, e._main_bank(HEAD), 80)
    e.firm_cash[HEAD] = 30
    _start_books(e)


def test_injection_at_step_10():
    e = _economy()
    _due_80(e)
    assert e._firm_due(HEAD) == 80  # under a coin of interest this month
    e._repay_head(HEAD, e._trailing_firm_tests() if e._smooth_on else None)
    assert e._injected[HEAD] == 50 and e._firm_owed(HEAD) == 0
    assert e.money[HEAD] == 150 and e.firm_cash[HEAD] == 0
    assert e.firm_cash_gap() == 0


def test_called_line_of_dormant_firm_takes_injection():
    # Review Focus 5: a dormant books firm's line is called; firm cash, then an injection
    e = _economy()
    _due_80(e)
    e._fire(HEAD, A)
    assert e.firm_type[HEAD] == CAPITALIST and not e._firm_owner[HEAD]
    e._repay_head(HEAD, e._trailing_firm_tests() if e._smooth_on else None)
    assert e._firm_owed(HEAD) == 0 and e._injected[HEAD] == 50 and e.money[HEAD] == 150
    assert not e._defaulted[HEAD]


def test_no_injection_at_step_10_when_test_fails():
    e = _economy()
    _due_80(e)
    e._fire(HEAD, A)
    e._dormant_months[HEAD] = e.capital.dormancy_max + 1
    e._repay_head(HEAD, e._trailing_firm_tests() if e._smooth_on else None)
    assert e._injected[HEAD] == 0 and e.money[HEAD] == 200 and e.firm_cash[HEAD] == 0
    assert e._defaulted[HEAD]


def test_investment_budget_from_firm_cash():
    e = _economy()
    _firm(e, HEAD, [A], cash=0, money=900)
    e.firm_line[HEAD] = 100
    e._lend_firm(HEAD, e._main_bank(HEAD), 60)
    e.firm_cash[HEAD] = 400
    e._buffer[HEAD] = 90
    assert e.money_config.firm_loan_term == 1
    assert e._investment_budget(HEAD) == 250


def test_investment_budget_deducts_step_10_due():
    # term > 1 and suspense: the instalment is step 10's due (interest + suspense +
    # ceil(debt / term) at each lender), not ceil(owed / term)
    e = _economy()
    e.money_config = replace(e.money_config, firm_loan_term=3)
    _firm(e, HEAD, [A], cash=0, money=900)
    e.firm_line[HEAD] = 100
    bank = e.banks[e._main_bank(HEAD)]
    e._lend_firm(HEAD, e._main_bank(HEAD), 60)
    bank.firm_suspense[HEAD] = 9
    e.firm_cash[HEAD] = 400
    e._buffer[HEAD] = 90
    assert e._firm_due(HEAD) == 9 + 20
    assert e._investment_budget(HEAD) == 400 - 90 - 29  # ceil(69 / 3) would give 23


def test_firm_due_matches_step_10():
    # with the rate fixed, what step 10 takes is exactly `_firm_due` (interest with its
    # milli-coin carry, suspense, instalment)
    e = _economy()
    e.money_config = replace(e.money_config, firm_loan_term=4)
    e._firm_pd = lambda *args: 0.0
    _firm(e, HEAD, [A], cash=0, money=0)
    e.firm_line[HEAD] = 100_000
    e._lend_firm(HEAD, e._main_bank(HEAD), 50_003)
    e.banks[e._main_bank(HEAD)].firm_suspense[HEAD] = 11
    e.firm_cash[HEAD] = 100_000
    tests = e._trailing_firm_tests() if e._smooth_on else None
    e._repay_head(HEAD, tests)  # sets the rate
    for _ in range(2):
        cash, due = int(e.firm_cash[HEAD]), e._firm_due(HEAD)
        e._repay_head(HEAD, tests)
        assert cash - int(e.firm_cash[HEAD]) == due > 0


def test_founding_equity_against_average_wage_uses_rule():
    # review M2: without posted wages w_f = `_two_avg_wage // 2` through `founding_equity`
    e = _economy()
    e._two_avg_wage = 101
    e.firm_type[HEAD] = CAPITALIST
    e._firm_founded(HEAD)
    e.money[HEAD] = 10_000
    e._found_equity(HEAD, None)
    assert e._equity[HEAD] == e.survival.equity_months * 50


@pytest.mark.slow
@pytest.mark.parametrize("layer1", [False, True])
def test_gap_zero_with_draws_and_injections(layer1):
    e = _economy(0, **(LAYER1 if layer1 else {}))
    flows = dict.fromkeys(e._cash_flows, 0)
    # a closing firm keeps its month totals until the month ends, so the month-end sums count them
    draws = injected = 0
    for _ in range(36):
        r = e.step_month()
        _check_month(e, r)
        assert (r.survival.draws == e._draws).all()
        draws += int(e._draws.sum())
        injected += int(e._injected.sum())
        for k, v in e._cash_flows.items():
            flows[k] += v
    assert flows["draws"] > 0 and flows["injected"] > 0
    assert flows["draws"] == draws and flows["injected"] == injected  # task 9 review M1
    assert (e._undrawn[e.firm_type != CAPITALIST] == 0).all()
