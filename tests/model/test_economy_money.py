import dataclasses
import math

import numpy as np
import pytest
from econostockes.bank import BankMonth
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, taylor_rate
from econostockes.policy import PolicyConfig
from econostockes.record import UNEMPLOYED, MonetaryRecord
from econostockes.system import CAPITALIST, COOPERATIVE, STATE, SystemConfig


def economy(money=None, n=200, k=1, seed=0, policy=None, system=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system, money_config=money)


BANK = dict(bank_enabled=True, price_response_enabled=True)


# ----- Task 3: month order, price index, central bank, monetary record -----------

def test_no_record_by_default():
    assert economy().step_month().monetary is None


def test_price_index_is_the_mean_of_recent_levels():
    recs = run(economy(MoneyConfig(price_response_enabled=True), n=300, k=3), 8)
    levels = [r.monetary.price_level for r in recs]
    assert recs[5].monetary.price_index == pytest.approx(np.nanmean(levels[3:6]))
    assert all(math.isnan(r.monetary.inflation_year) for r in recs)


def test_month_without_prices_keeps_the_index():
    e = economy(MoneyConfig(price_response_enabled=True), n=100)
    e.step_month(); before = e.price_index
    e._month_price[:] = np.nan; e._month_goods_sold[:] = 0
    e._update_price_index()
    assert e.price_index == before and e._inflation_month == 0.0
    e._update_policy_rate()
    assert math.isfinite(e.policy_rate)


def test_starting_equity_and_identity():
    e = economy(MoneyConfig(bank_enabled=True, firm_credit_enabled=False,
                            hh_credit_enabled=False, bank_equity_init=0.05), n=400)
    assert e.bank.equity == 2_000
    for rec in run(e, 12):
        assert rec.monetary.identity_gap == 0 and rec.monetary.bank_equity == 2_000


def test_fixed_rate_stays_and_taylor_follows_the_rule():
    fixed = run(economy(MoneyConfig(price_response_enabled=True, policy_rate_rule="fixed")), 15)
    assert all(r.monetary.policy_rate == 0.02 for r in fixed)
    recs = run(economy(MoneyConfig(price_response_enabled=True), n=300), 15)
    r13, r14 = recs[13].monetary, recs[14].monetary
    u = recs[13].class_counts[:, UNEMPLOYED].sum() / 300
    assert r14.policy_rate == pytest.approx(
        taylor_rate(r13.policy_rate, r13.inflation_year, u, MoneyConfig()))
    # before 13 months of index the rule sees the target (no inflation gap); this pair is
    # above the zero floor, which the pair above may hit
    r11, r12 = recs[11].monetary, recs[12].monetary
    assert math.isnan(r11.inflation_year) and r12.policy_rate > 0
    u = recs[11].class_counts[:, UNEMPLOYED].sum() / 300
    assert r12.policy_rate == pytest.approx(
        taylor_rate(r11.policy_rate, 0.02, u, MoneyConfig()))


# Extra checks of the skeleton's interface for Tasks 4-8.

def test_inflation_month_and_year_follow_the_index():
    recs = run(economy(MoneyConfig(price_response_enabled=True), n=300), 14)
    idx = [r.monetary.price_index for r in recs]
    assert math.isnan(recs[0].monetary.inflation_month)
    assert recs[1].monetary.inflation_month == pytest.approx(idx[1] / idx[0] - 1)
    assert recs[12].monetary.inflation_year == pytest.approx(idx[12] / idx[0] - 1)
    assert all(math.isnan(r.monetary.inflation_year) for r in recs[:12])


def test_record_fields_and_money_change():
    # credit off: the bank is on but lends nothing, so no loan changes the money stock
    e = economy(MoneyConfig(**BANK, firm_credit_enabled=False, hh_credit_enabled=False), n=200)
    recs = run(e, 3)
    m0 = 200 * 100
    names = {f.name for f in dataclasses.fields(MonetaryRecord)}
    # `failure_episodes` is per bank: `BanksRecord` has it, not the summed `MonetaryRecord`
    assert {f.name for f in dataclasses.fields(BankMonth)} - {"failure_episodes"} <= names
    first = recs[0].monetary
    assert first.money_change == first.money_stock - m0 == 0
    assert first.money_stock == recs[0].total_money and first.created == 0
    for r in recs:
        mr = r.monetary
        assert mr.agent_debt.shape == mr.wage_index.shape == mr.firm_debt.shape == (200,)
        assert (mr.wage_index == 1.0).all() and mr.mean_wage_index == 1.0
        assert mr.firms == np.count_nonzero(
            (r.firm_type == CAPITALIST) | (r.firm_type == COOPERATIVE))
        assert mr.issued == mr.withdrawn == mr.new_loans == 0


def test_identity_without_a_bank():
    e = economy(MoneyConfig(price_response_enabled=True))
    assert e.bank is None and e.money_identity_gap() == 0
    assert all(r.monetary.identity_gap == 0 for r in run(e, 3))


def test_last_month_values_are_saved_before_the_reset():
    e = economy(MoneyConfig(price_response_enabled=True), n=300, k=3,
                system=SystemConfig(firm_type_weights=(0.7, 0.3, 0.0), coop_quit_rate=0.0))
    rec = run(e, 3)[-1]
    paid = {c: int(rec.agent_member_income[rec.agent_firm == c].sum())
            for c in np.flatnonzero(rec.firm_type == COOPERATIVE)}
    caps = rec.firm_type == CAPITALIST
    e._money_save_last_month()
    assert (e._revenue_last[caps] == rec.agent_revenue[caps]).all()
    assert (e._wages_paid_last[caps] == rec.agent_wages_paid[caps]).all()
    assert caps.any() and paid
    for c, total in paid.items():
        assert e._wages_paid_last[c] == total
    expected = (rec.agent_wage_income + rec.agent_member_income + rec.agent_welfare
                + np.maximum(rec.agent_revenue - rec.agent_wages_paid, 0))
    assert (e._income_last == expected).all()
    assert e._unemployment_last == rec.class_counts[:, UNEMPLOYED].sum() / 300
    # the step runs inside step_month before the counters are zeroed
    e.step_month()
    assert (e._revenue_last[caps] == rec.agent_revenue[caps]).all()


def test_founding_month_is_kept_when_money_is_on():
    e = economy(MoneyConfig(bank_enabled=True), n=200)
    assert (e._founded_month == -1).all()
    rec = e.step_month()
    heads = rec.firm_type != -1
    assert heads.any() and (e._founded_month[heads] == 0).all()
    assert (economy()._founded_month == -1).all()


# ----- Task 4: issuance control arm -----------------------------------------------

def test_rate_issuance_to_everyone():
    e = economy(MoneyConfig(issuance_rate=0.01), n=400)
    e._issuance_step()
    assert (e.money == 101).all() and e._issued == 400 and e.money_identity_gap() == 0


def test_issuance_to_treasury_and_employers():
    e = economy(MoneyConfig(issuance_rate=0.01, issuance_target="treasury"), n=400)
    e._issuance_step(); assert e.treasury == 400
    e = economy(MoneyConfig(issuance_path=(400,), issuance_target="employers"),
                n=400, system=SystemConfig(firm_type_weights=(0.5, 0.5, 0)))
    e._hire(0, 2); e.firm_type[0] = CAPITALIST; e._hire(1, 3); e.firm_type[1] = COOPERATIVE
    e._issuance_step()
    assert e.money[0] == 300 and e.firm_cash[1] == 200


def test_path_carries_the_remainder_and_ends():
    e = economy(MoneyConfig(issuance_path=(250, 250)), n=200)
    e._issuance_step(); assert (e.money == 101).all() and e._issue_carry == 50
    e.month = 1; e._issuance_step(); assert e._issue_carry == 100
    e.month = 2; e._issued = 0; e._issuance_step(); assert e._issued == 0


def test_withdrawal_is_capped_at_money():
    e = economy(MoneyConfig(issuance_path=(-40_000,)), n=200)
    e.money[:100] = 0; e.money[100:] = 150
    e._money0 = e.total_money()  # the hand-set holdings are the opening money
    e._issuance_step()
    assert (e.money == 0).all() and e._withdrawn == 15_000 and e.money_identity_gap() == 0


def test_negative_carry_across_months():
    e = economy(MoneyConfig(issuance_path=(-250, -250)), n=200)
    e._issuance_step(); assert (e.money == 99).all() and e._issue_carry == -50
    e.month = 1; e._issuance_step(); assert (e.money == 98).all() and e._issue_carry == -100
    e.month = 2; e._issued = e._withdrawn = 0; e._issuance_step()  # -100 shares to 0 each
    assert (e.money == 98).all() and e._issue_carry == -100 and e._withdrawn == 0
    assert e.money_identity_gap() == 0


def test_employers_withdrawal_from_money_and_firm_cash():
    e = economy(MoneyConfig(issuance_path=(-400,), issuance_target="employers"), n=50,
                system=SystemConfig(firm_type_weights=(0.4, 0.3, 0.3)))
    for head, worker, kind in ((0, 3, CAPITALIST), (1, 4, COOPERATIVE), (2, 5, STATE)):
        e._hire(head, worker); e.firm_type[head] = kind
    e.money[0] = 300; e.firm_cash[1] = 100; e.firm_cash[2] = 200
    e._money0 = e.total_money()  # the hand-set holdings are the opening money
    e._issuance_step()  # share trunc(-400 / 3) = -133, carry -1
    assert e.money[0] == 167 and e.firm_cash[1] == 0 and e.firm_cash[2] == 67
    assert e._withdrawn == 133 + 100 + 133 and e._issue_carry == -1
    assert e.money_identity_gap() == 0


def test_treasury_withdrawal_is_capped_at_its_holdings():
    e = economy(MoneyConfig(issuance_path=(-500,), issuance_target="treasury"), n=50)
    e.money[0] -= 100; e.treasury = 300; e.money[1] -= 200
    e._issuance_step()  # the cap's shortfall is not carried
    assert e.treasury == 0 and e._withdrawn == 300 and e._issue_carry == 0
    assert e.money_identity_gap() == 0


def test_no_employers_keeps_the_carry():
    e = economy(MoneyConfig(issuance_path=(300,), issuance_target="employers"), n=50)
    assert not e._firm_owner.any()
    e._issuance_step()
    assert e._issue_carry == 300 and e._issued == 0 and e.total_money() == 5000
    e._hire(0, 1); e.firm_type[0] = CAPITALIST
    e.month = 1; e._issuance_step()  # the path has ended: the carry alone is issued
    assert e.money[0] == 400 and e._issue_carry == 0 and e._issued == 300
    assert e.money_identity_gap() == 0


# ----- Task 8: bank month end ----------------------------------------------------

BK = MoneyConfig(bank_enabled=True, bank_equity_init=0.0)


def earn_100(e):
    """The bank lends 100 to head 5 and is paid 100 of interest: profit 100, equity 100."""
    e.bank.lend_firm(5, 100)
    e.bank.firm_payment(5, interest=100, principal=0)


def test_tax_and_payout_by_money_held():
    e = economy(BK, policy=PolicyConfig(income_tax_rate=0.3))
    earn_100(e)
    e.money[:] = 0
    e.money[0] = 100
    e.money[1] = 300
    e._bank_month_end()  # tax 30; payout floor(0.6 * 70) = 42, 10 + 31 paid
    assert e.treasury == 30 and e.money[0] == 110 and e.money[1] == 331
    assert e.bank.equity == 29 and e.bank.identity_gap() == 0
    assert e.bank.month.bank_payout == 41 and e._agent_bank_payout[1] == 31


def test_state_bank_pays_the_treasury():
    e = economy(MoneyConfig(bank_enabled=True, bank_equity_init=0.0, bank_owner="treasury"))
    earn_100(e)
    e._bank_month_end()
    assert e.treasury == 60 and e.bank.equity == 40


def test_no_payout_without_profit():
    # equity 1,000 and a profit tax: a loss month and a zero-profit month pay nothing out
    cfg = MoneyConfig(bank_enabled=True, bank_equity_init=0.05)
    e = economy(cfg, policy=PolicyConfig(income_tax_rate=0.3))
    assert e.bank.equity == 1000
    e.bank.lend_firm(5, 5)
    e.money[5] += 5
    e.bank.firm_write_off(5)          # profit -5, equity 995
    for profit in (-5, 0):
        assert e.bank.profit() == profit
        equity, treasury, money = e.bank.equity, e.treasury, e.money.copy()
        e._bank_month_end()
        m = e.bank.month
        assert m.bank_payout == 0 and m.bank_tax == 0 and m.bank_failures == 0
        assert e.bank.equity == equity and e.treasury == treasury
        assert np.array_equal(e.money, money) and not e._agent_bank_payout.any()
        assert e.money_identity_gap() == 0
        e.bank.start_month()


def test_payout_is_capped_at_equity():
    e = economy(BK)
    e.bank.lend_firm(1, 50)
    e.money[1] += 50
    e.bank.firm_write_off(1)          # an earlier month's loss: equity -50
    e.bank.start_month()
    e.bank.lend_firm(5, 100)
    e.bank.firm_payment(5, interest=100, principal=0)  # profit 100, equity 50
    # (the 100 lent paid the 100 of interest); every coin is moved to agent 0
    total = int(e.money.sum())
    e.money[:] = 0
    e.money[0] = total
    e._bank_month_end()               # floor(0.6 * 100) = 60, capped at equity 50
    assert e.bank.month.bank_payout == 50 and e._agent_bank_payout[0] == 50
    assert e.bank.equity == 0 and e.bank.month.bank_failures == 0
    assert e.money_identity_gap() == 0


def test_recapitalisation_fully_from_the_treasury():
    e = economy(BK)
    e.bank.lend_firm(0, 1000)
    e.money[0] += 1000
    e.bank.lend_firm(1, 50)
    e.money[1] += 50
    e.bank.firm_write_off(1)          # equity -50, loans 1000
    e.money[2] -= 200
    e.treasury += 200
    created = e.money_created()
    e._bank_month_end()               # target 80: need 130, all from the treasury's 200
    m = e.bank.month
    assert m.recap_from_treasury == 130 and m.recap_created == 0 and m.bank_failures == 1
    assert e.bank.equity == 80 and e.treasury == 70 and e.bank.created == 0
    assert e.money_created() == created and e.money_identity_gap() == 0


def test_recapitalisation_from_treasury_then_creation():
    e = economy(BK)
    e.bank.lend_firm(0, 1000)
    e.money[0] += 1000
    e.bank.lend_firm(1, 50)
    e.money[1] += 50
    e.bank.firm_write_off(1)  # equity -50, loans 1000
    e.money[2] -= 100
    e.treasury += 100
    e._bank_month_end()  # target ceil(0.08 * 1000) = 80: 100 + 30 created
    assert e.bank.equity == 80 and e.treasury == 0 and e.bank.created == 30
    assert e.bank.month.recap_from_treasury == 100 and e.bank.month.bank_failures == 1
    assert e.money_identity_gap() == 0
