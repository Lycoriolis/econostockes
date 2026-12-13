"""Spec 4.6 (`payout_above_target`), and 4.7 under `bank_failure` "bankrupt": retention below
the capital target, the share register, the bail-in and the investors."""

import math
from dataclasses import replace

import numpy as np
from econostockes.bank import Bank
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, investors_buy
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import COOPERATIVE, SystemConfig


def economy(money, n=200, seed=0):
    rng = np.random.default_rng(seed)
    graph = build_graph(1, "empty", rng)
    return Economy(EconomyConfig(n_agents=n), graph, rng, None, None, money_config=money)


def month_end(money, equity, loans, profit=0, n=200):
    """An economy whose bank holds `equity` and `loans`, with `profit` of interest this month."""
    e = economy(money, n=n)
    b = e.bank
    b.equity = equity
    b.loans = loans
    b.month.interest_paid = profit
    e._bank_month_end()
    return e


ON = MoneyConfig(bank_enabled=True, bank_equity_init=0.03, payout_above_target=True)


def test_capital_target_arithmetic():
    b = Bank(equity=600, n_agents=3)
    b.loans = 10_000
    assert b.capital_target(0.18) == 1800
    b.loans = 0
    assert b.capital_target(0.18) == 600


def test_no_payout_below_target():
    e = month_end(ON, equity=1500, loans=10_000, profit=100)
    assert e.bank.month.bank_payout == 0 and e.bank.equity == 1500


def test_pays_all_above_target():
    e = month_end(ON, equity=2000, loans=10_000, n=150)
    assert e.bank.month.bank_payout > 0
    assert e.bank.capital_target(0.18) == 1800
    left = e.bank.equity - 1800
    assert e.bank.month.bank_payout + left == 200
    assert 0 <= left < int((e.money > 0).sum())


def test_target_floor_is_founding_capital():
    e = month_end(ON, equity=1000, loans=0)
    assert e.bank.capital_target(0.18) == e.bank.equity0
    assert e.bank.month.bank_payout == 400 and e.bank.equity == e.bank.equity0


def test_bank_payout_is_ignored():
    a = month_end(MoneyConfig(bank_enabled=True, bank_equity_init=0.03,
                              payout_above_target=True, bank_payout=0.3), 2000, 10_000, 50)
    b = month_end(MoneyConfig(bank_enabled=True, bank_equity_init=0.03,
                              payout_above_target=True, bank_payout=1.0), 2000, 10_000, 50)
    assert a.bank.month.bank_payout == b.bank.month.bank_payout > 0


def test_payout_with_a_loss_month():
    e2 = economy(ON)
    e2.bank.equity, e2.bank.loans = 2000, 10_000
    e2.bank.month.firm_write_offs = 30
    e2._bank_month_end()
    assert e2.bank.month.bank_payout > 0 and e2.bank.equity - 1800 < 200


def test_bankrupt_retains_below_target_even_with_switch_off():
    base = dict(bank_enabled=True, bank_equity_init=0.03)
    off = month_end(MoneyConfig(**base), equity=1500, loans=10_000, profit=1000)
    assert off.bank.month.bank_payout == 600  # recapitalise: today's 60%
    bk = month_end(MoneyConfig(**base, bank_failure="bankrupt"), 1500, 10_000, 1000)
    assert bk.bank.month.bank_payout == 0
    above = month_end(MoneyConfig(**base, bank_failure="bankrupt"), 2000, 10_000, 1000)
    assert above.bank.month.bank_payout == 200  # capped at equity - target
    assert above.bank.equity == 1800


def test_bankrupt_payout_never_ends_below_target():
    cfg = MoneyConfig(bank_enabled=True, bank_equity_init=0.03, bank_failure="bankrupt")
    for equity in (1800, 1801, 1850, 2000, 2400):
        e = month_end(cfg, equity=equity, loans=10_000, profit=1000, n=150)
        assert e.bank.equity >= 1800 - 0 and e.bank.equity >= e.bank.capital_target(0.18)


# ----- share register and bail-in (spec 4.7, "bankrupt") --------------------------------

BK = MoneyConfig(bank_enabled=True, bank_equity_init=0.03, bank_failure="bankrupt")


def small(n, money_per_agent=0, money=BK):
    rng = np.random.default_rng(0)
    graph = build_graph(1, "empty", rng)
    cfg = EconomyConfig(n_agents=n, money_per_agent=money_per_agent)
    return Economy(cfg, graph, rng, None, None, money_config=money)


def test_register_from_month0_money():
    e = small(50, money_per_agent=100)
    b = e.bank
    assert b.shares.tolist() == [100] * 50
    assert int(b.firm_shares.sum()) == 0 and b.treasury_shares == 0
    assert b.total_shares() == 5000
    e.money[0] += 7  # later money does not change the register
    assert b.shares[0] == 100


def test_register_empty_under_recapitalise():
    e = small(50, 100, MoneyConfig(bank_enabled=True))
    assert e.bank.total_shares() == 0


def test_shares_stay_with_the_slot_at_death():
    e = small(20, money_per_agent=100)
    e.bank.shares[5] = 42
    gen = int(e.generation[5])
    e._die(5)
    assert e.generation[5] == gen + 1
    assert e.bank.shares[5] == 42 and e.bank.total_shares() == 19 * 100 + 42


def test_payout_by_shares_not_money():
    e = small(200, money_per_agent=100)   # equity0 = 600 = target with no loans
    b = e.bank
    b.shares[:] = 0
    b.shares[0], b.shares[1] = 3, 1
    b.equity = 608
    b.month.interest_paid = 1000
    before = e.money.copy()
    gap = e.money_identity_gap()
    e._bank_month_end()
    assert b.month.bank_payout == 8
    assert (e.money - before)[:4].tolist() == [6, 2, 0, 0]
    assert (e.money - before)[2:].sum() == 0
    assert e._agent_bank_payout[:2].tolist() == [6, 2]
    assert e.money_identity_gap() == gap


def test_payout_remainder_stays_in_equity_and_reaches_firms_and_treasury():
    e = small(10, money_per_agent=100)   # equity0 = 30
    b = e.bank
    b.shares[:] = 0
    b.shares[0] = 1
    b.firm_shares[3] = 1
    b.treasury_shares = 1
    b.equity = 40
    b.month.interest_paid = 1000
    cash, treasury = int(e.firm_cash[3]), e.treasury
    gap = e.money_identity_gap()
    e._bank_month_end()   # payout 10 over 3 shares: 3 each, 1 left in equity
    assert b.month.bank_payout == 9 and b.equity == 31
    assert e.money[0] == 103 and e.firm_cash[3] == cash + 3 and e.treasury == treasury + 3
    assert e.money_identity_gap() == gap


def test_bail_in_pro_rata():
    e = small(3)                       # no money at month 0, equity0 = 0
    b = e.bank
    b.lend_firm(0, 900)
    b.lend_firm(2, 100)
    e.money[:] = [600, 300, 100]       # the 1,000 lent coins, moved between agents
    b.firm_write_off(2)                # equity -100, loans 900
    assert e.money_identity_gap() == 0
    e._bank_month_end()
    m = b.month
    assert e.money.tolist() == [540, 270, 90]
    assert b.shares.tolist() == [60, 30, 10] and b.total_shares() == 100
    assert b.equity == 0 and b.loans == 900 and b.firm_debt[0] == 900
    assert m.bank_failures == 1 and m.bail_in == 100
    assert m.recap_created == 0 and m.recap_from_treasury == 0 and b.created == 0
    assert e.money_identity_gap() == 0 and b.identity_gap() == 0


def test_bail_in_small_holdings():
    e = small(10)
    b = e.bank
    b.lend_firm(8, 4)
    b.lend_firm(9, 3)
    e.money[:] = [1] * 7 + [0] * 3
    b.firm_write_off(9)                # equity -3, loans 4
    e._bank_month_end()
    cuts = [1] * 7 + [0] * 3 - e.money
    assert int(cuts.sum()) == 3 and set(cuts.tolist()) <= {0, 1}
    assert cuts.tolist()[:3] == [1, 1, 1]      # ties go to the lower index
    assert e.money.min() >= 0 and b.equity == 0
    assert b.shares.tolist() == cuts.tolist()
    assert e.money_identity_gap() == 0


def test_firm_cash_and_treasury_take_shares():
    e = small(10, money_per_agent=100)  # M0 = 1,000, equity0 = 30
    b = e.bank
    e.firm_type[0] = COOPERATIVE
    e._hire(0, 1)
    e._hire(0, 2)
    e.money[3:5] -= 100
    e.firm_cash[0] += 200
    e.money[6] -= 100
    e.treasury += 100
    b.lend_firm(5, 130)
    e.money[5] += 130
    b.firm_write_off(5)                 # equity -100; holdings 1,130
    assert e.money_identity_gap() == 0
    e._bank_month_end()
    firm_cut = 200 - int(e.firm_cash[0])
    treasury_cut = 100 - e.treasury
    agent_cuts = np.array([100, 100, 100, 0, 0, 230, 0, 100, 100, 100]) - e.money
    assert firm_cut == 200 * 100 // 1130 or firm_cut == 200 * 100 // 1130 + 1
    assert b.firm_shares[0] == firm_cut > 0 and int(b.firm_shares.sum()) == firm_cut
    assert b.treasury_shares == treasury_cut > 0
    assert b.shares.tolist() == agent_cuts.tolist()
    assert b.total_shares() == 100 and b.equity == 0
    assert e.money_identity_gap() == 0
    e._fire(0, 1)
    e._fire(0, 2)                       # the co-op ends: asset lock
    assert e.firm_type[0] != COOPERATIVE
    assert b.firm_shares[0] == 0 and b.treasury_shares == treasury_cut + firm_cut
    assert b.total_shares() == 100


def test_recapitalise_unchanged_by_the_register():
    e = small(3, money=MoneyConfig(bank_enabled=True))
    b = e.bank
    b.lend_firm(0, 900)
    b.lend_firm(2, 100)
    e.money[:] = [600, 300, 100]
    b.firm_write_off(2)
    e._bank_month_end()
    assert b.month.bail_in == 0 and b.month.recap_created > 0 and b.total_shares() == 0


def test_identity_every_month_with_bail_ins():
    """A run with deaths, co-ops and state firms whose bank fails: no coin is created."""
    rng = np.random.default_rng(3)
    graph = build_graph(4, "random", rng)
    policy = replace(MIXED_ECONOMY_POLICY, death_rate=0.01, estate_tax_rate=0.3)
    money = MoneyConfig(bank_enabled=True, price_response_enabled=True,
                        bank_equity_init=0.005, bank_failure="bankrupt",
                        invest_share=0.0)  # the bail-in alone: investors off
    e = Economy(EconomyConfig(n_agents=300), graph, rng, policy,
                SystemConfig(firm_type_weights=(0.8, 0.15, 0.05)), money_config=money)
    recs = run(e, 36)
    m_last = 300 * 100
    for r in recs:
        m = r.monetary
        assert m.identity_gap == 0
        assert m.recap_created == 0 and m.recap_from_treasury == 0
        parts = (m.new_loans - m.principal_repaid - m.interest_paid + m.bank_tax
                 + m.bank_payout + m.legal_costs - m.bail_in)
        assert m.money_stock - m_last == parts
        m_last = m.money_stock
        assert r.agent_money.min() >= 0 and r.firm_cash.min() >= 0 and r.treasury >= 0
        assert m.bank_equity >= 0
    assert sum(r.monetary.bail_in for r in recs) > 0
    assert e.bank.created == 0


# ----- investors (spec 4.7, "bankrupt", part 2) -----------------------------------------


def test_investors_buy_rule():
    assert investors_buy(120, 1000, 0.0) is True
    assert investors_buy(-1, 1000, 0.0) is False
    assert investors_buy(-10, 1000, 0.02) is True
    assert investors_buy(0, 0, 0.0) is False
    assert investors_buy(5, 0, 0.0) is True
    assert investors_buy(5, 1000, math.nan) is False


def ready(e, target, ybar, profit=10, inflation=0.0, equity_start=None):
    """Hand-set the investor step's inputs: a full profit window of `profit` a month, the
    12-month inflation, the target (patched) and everyone's trailing income `ybar`."""
    b = e.bank
    b.profit_window.clear()
    b.profit_window.extend([profit] * 12)
    if equity_start is not None:
        b.equity_window.clear()
        b.equity_window.extend([equity_start] * 12)
    e._inflation_year = inflation
    b.capital_target = lambda ratio: target
    n = e.config.n_agents
    e._trailing_income = lambda: np.full(n, ybar, dtype=np.int64)


def test_investors_fill_to_target_in_wealth_order():
    e = small(10)                      # no money at month 0: equity0 = 0, no shares
    b = e.bank
    e.money[:] = 0
    e.money[[4, 1, 7]] = [500, 1000, 400]
    ready(e, target=300, ybar=50)
    gap = e.money_identity_gap()
    m_before = e.total_money()
    e._investor_step()
    assert (1000 - e.money[1], 500 - e.money[4], 400 - e.money[7]) == (170, 70, 50)
    assert b.equity == 290 and b.month.invested == 290
    assert m_before - e.total_money() == 290
    assert b.shares[[1, 4, 7]].tolist() == [170, 70, 50] and b.total_shares() == 290
    assert e.money_identity_gap() == gap and b.identity_gap() == 0
    assert b.equity_window[-1] == 290  # month-end equity recorded after the purchases


def test_investors_stop_at_the_target():
    e = small(10)
    e.money[:] = 0
    e.money[:3] = [1000, 900, 800]
    ready(e, target=250, ybar=0)       # amounts 200, 180, 160, capped by what is missing
    e._investor_step()
    assert e.money[:3].tolist() == [800, 850, 800]
    assert e.bank.equity == 250 and e.bank.month.invested == 250


def test_shares_at_current_price():
    b = Bank(equity=50, n_agents=3)
    b.shares[0] = 100
    assert b.shares_for(10) == 20
    b.equity = 0
    assert b.shares_for(10) == 10       # at equity 0, one share per coin
    b.equity, b.shares[0] = 1000, 10
    assert b.shares_for(1) == 0

    e = small(10)                      # E = 0 with shares outstanding, just after a failure
    e.money[:] = 0
    e.money[0] = 50
    e.bank.shares[5] = 100
    ready(e, target=600, ybar=0)
    e._investor_step()                 # puts in 10, buys 10 shares
    assert e.money[0] == 40 and e.bank.shares[0] == 10 and e.bank.equity == 10

    e = small(10)                      # a 1-coin purchase at E = 1,000, S = 10: skipped
    e.money[:] = 0
    e.money[0] = 5
    e.bank.equity = 1000
    e.bank.shares[5] = 10
    ready(e, target=2000, ybar=0)
    gap = e.money_identity_gap()
    e._investor_step()
    assert e.money[0] == 5 and e.bank.shares[0] == 0
    assert e.bank.equity == 1000 and e.bank.month.invested == 0
    assert e.money_identity_gap() == gap


def test_invest_books():
    b = Bank(equity=0, n_agents=3)
    b.invest(2, 40, 40)
    assert b.equity == 40 and b.shares[2] == 40 and b.coins_out == -40
    assert b.month.invested == 40 and b.identity_gap() == 0


def _investing(**kw):
    e = small(10)
    e.money[:] = 0
    e.money[0] = 1000
    ready(e, target=300, ybar=0, **kw)
    return e


def test_no_investment_before_12_months_or_when_the_test_fails():
    e = _investing()
    e.bank.profit_window.popleft()     # 11 months of bank history
    e._investor_step()
    assert e.bank.month.invested == 0 and e.money[0] == 1000

    e = _investing(profit=-1)          # the bank loses money: ROE below -inflation 0
    e._investor_step()
    assert e.bank.month.invested == 0

    e = _investing(inflation=math.nan)
    e._investor_step()
    assert e.bank.month.invested == 0

    e = _investing()
    e.bank.equity = 300                # at the target
    e._investor_step()
    assert e.bank.month.invested == 0

    e = _investing()                   # control: the same state does invest
    e._investor_step()
    assert e.bank.month.invested == 200


def test_equity_at_the_start_of_the_profit_window_is_the_oldest():
    # profit -10 over the year, inflation 2%: buy if E_start = 1000 (-10 > -20), not if 100
    e = _investing(profit=-1, inflation=0.02)
    e.bank.profit_window[-1] = -10 + 11
    e.bank.equity_window.clear()
    e.bank.equity_window.extend([100] + [1000] * 11)
    e._investor_step()
    assert e.bank.month.invested == 0
    e = _investing(profit=-1, inflation=0.02)
    e.bank.profit_window[-1] = -10 + 11
    e.bank.equity_window.clear()
    e.bank.equity_window.extend([1000] + [100] * 11)
    e._investor_step()
    assert e.bank.month.invested > 0


def test_windows_seeded_and_appended_in_a_run():
    e = small(50, money_per_agent=100)
    b = e.bank
    assert list(b.equity_window) == [b.equity0] and len(b.profit_window) == 0
    run(e, 14)
    assert len(b.equity_window) == 12 and len(b.profit_window) == 12
    assert b.equity_window[-1] == b.equity


def test_no_windows_with_credit_off_does_not_fail():
    money = MoneyConfig(bank_enabled=True, firm_credit_enabled=False, hh_credit_enabled=False,
                        bank_failure="bankrupt")
    e = small(10, money_per_agent=100, money=money)
    ready(e, target=10**6, ybar=0)
    del e._trailing_income              # the real one: no windows, zeros
    e._investor_step()
    assert e.bank.month.invested > 0


def test_investors_repay_before_investing():
    # spare money is net of household debt (principal + suspense): 0.2 x (1000 - 350) = 130
    e = small(10)
    e.money[:] = 0
    e.money[0] = 1000
    loan = e.bank.lend_household(0, 300, 0, 10)
    e.bank.household_suspend(loan, 50)
    ready(e, target=600, ybar=0)
    gap = e.money_identity_gap()
    e._investor_step()
    assert e.bank.month.invested == 130 and e.money[0] == 870
    assert e.money_identity_gap() == gap


def test_profit_window_only_under_bankrupt():
    e = small(10, money_per_agent=100, money=MoneyConfig(bank_enabled=True))
    e._bank_month_end()
    assert len(e.bank.profit_window) == 0
    e = small(10, money_per_agent=100)
    e._bank_month_end()
    assert len(e.bank.profit_window) == 1
