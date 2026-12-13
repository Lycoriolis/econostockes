"""Measures of a several-banks run: the switching rate counts transitions."""

from types import SimpleNamespace

import numpy as np
import pytest
from econostockes.banking_measures import switching_rate
from econostockes.system import COOPERATIVE, NO_FIRM


def record(deposit, firm_type=None, agent_firm=None, cash=None):
    n = len(deposit)
    banks = SimpleNamespace(deposit_bank=np.array(deposit),
                            cash_bank=np.array(cash if cash is not None else deposit))
    return SimpleNamespace(
        monetary=SimpleNamespace(banks=banks),
        firm_type=np.array(firm_type if firm_type is not None else [NO_FIRM] * n),
        agent_firm=np.array(agent_firm if agent_firm is not None else [-1] * n))


def test_switching_rate_on_synthetic_records():
    # 2 accounts, 25 records, one change after record 12: 12 transitions = 1 year, 2 account-years
    records = [record([0, 1]) for _ in range(13)] + [record([2, 1]) for _ in range(12)]
    assert switching_rate(records, "households") == pytest.approx(0.5)
    assert switching_rate(records, "households", start=13) == 0.0  # the change is before start+1


def test_firms_and_households_are_separate_accounts():
    # agent 0 heads a capitalist firm with worker 1; agent 2 is a household
    kw = dict(firm_type=[0, NO_FIRM, NO_FIRM], agent_firm=[0, 0, -1])
    records = [record([0, 0, 0], **kw)] * 12 + [record([1, 0, 0], **kw)]
    assert switching_rate(records, "firms", start=0) == pytest.approx(1.0)  # 1 firm, 12 months
    assert switching_rate(records, "households", start=0) == 0.0
    with pytest.raises(ValueError, match="kind"):
        switching_rate(records, "banks")


def test_a_coop_cash_switch_is_a_firm_switch_not_a_household_switch():
    # agent 0 heads a co-op with member 1; agent 2 is a household. The co-op moves its cash
    # (bank 0 -> 1) after record 12; then its head moves their own account (bank 0 -> 2).
    kw = dict(firm_type=[COOPERATIVE, NO_FIRM, NO_FIRM], agent_firm=[0, 0, -1])
    records = [record([0, 0, 0], cash=[0, 0, 0], **kw)] * 12 + [
        record([0, 0, 0], cash=[1, 0, 0], **kw)]
    assert switching_rate(records, "firms", start=0) == pytest.approx(1.0)  # 1 firm, 12 months
    assert switching_rate(records, "households", start=0) == 0.0
    moved = records[1:] + [record([2, 0, 0], cash=[1, 0, 0], **kw)]
    # 3 household accounts, 12 transitions: the head's own account moved once
    assert switching_rate(moved, "households", start=0) == pytest.approx(1 / 3)


# --- Task 13: concentration, pass-through, ratios and per-bank losses ---------------------------

import math  # noqa: E402

from econostockes.banking_measures import (  # noqa: E402
    banks_per_borrowing_firm,
    concentration,
    insured_share,
    household_months,
    kept_first_bank_share,
    main_bank_credit_share,
    pass_through_beta,
    per_bank_credit_and_losses,
    reserves_to_deposits,
)


def test_concentration_report_example():
    cr5, hhi = concentration([25, 15, 12, 9, 8, 7, 7, 6, 6, 5])
    assert cr5 == pytest.approx(0.69)
    assert hhi == pytest.approx(1334)
    assert concentration([3, 1]) == (pytest.approx(1.0), pytest.approx(6250))
    assert all(math.isnan(v) for v in concentration([0, 0, 0]))


def test_beta():
    policy = np.array([0.01, 0.02, 0.03, 0.05, 0.04])
    rates = [np.array([0.25 * p, 0.25 * p]) for p in policy]  # two banks, same rate
    assert pass_through_beta(rates, policy) == pytest.approx(0.25)
    assert pass_through_beta(0.25 * policy, policy) == pytest.approx(0.25)
    assert math.isnan(pass_through_beta(rates, np.full(5, 0.02)))


def _banks(**kw):
    base = dict(reserves=np.array([60, 0, 40]), deposits=np.array([90, 0, 50]),
                loans=np.array([40, 0, 20]), new_loans=np.array([5, 0, 2]),
                firm_write_offs=np.array([3, 0, 0]), hh_write_offs=np.array([1, 0, 0]),
                covered_deposits=100, main_bank_debt=30, firm_debt_total=40)
    return SimpleNamespace(**(base | kw))


def _rec(banks):
    return SimpleNamespace(monetary=SimpleNamespace(banks=banks))


def test_measures_survive_an_empty_bank():
    # bank 1 has no depositors, no loans and no losses (Review Focus 4)
    with np.errstate(all="raise"):
        banks = _banks()
        assert reserves_to_deposits(banks) == pytest.approx(100 / 140)
        assert insured_share(banks) == pytest.approx(100 / 140)
        assert main_bank_credit_share(banks) == pytest.approx(0.75)
        cr5, hhi = concentration(banks.reserves + banks.loans)
        assert cr5 == pytest.approx(1.0) and hhi == pytest.approx(100 ** 2 * (100 / 160) ** 2
                                                                  + 100 ** 2 * (60 / 160) ** 2)
        per = per_bank_credit_and_losses([_rec(banks), _rec(banks)])
        assert per["loans"].tolist() == [40, 0, 20]
        assert per["new_loans"].tolist() == [10, 0, 4]
        assert per["firm_write_offs"].tolist() == [6, 0, 0]
        assert per["hh_write_offs"].tolist() == [2, 0, 0]
        assert per["firm_loss_share"][0] == pytest.approx(0.75)
        assert math.isnan(per["firm_loss_share"][1]) and math.isnan(per["firm_loss_share"][2])
        empty = _banks(reserves=np.zeros(3, int), deposits=np.zeros(3, int), covered_deposits=0,
                       main_bank_debt=0, firm_debt_total=0)
        assert math.isnan(reserves_to_deposits(empty))
        assert math.isnan(insured_share(empty))
        assert math.isnan(main_bank_credit_share(empty))
        assert math.isnan(banks_per_borrowing_firm([np.zeros((3, 4), dtype=bool)]))


def test_banks_per_borrowing_firm_pools_firm_months():
    # month 1: firm 0 owes banks 0 and 2, firm 1 bank 1; month 2: firm 0 bank 0
    m1 = np.array([[1, 0, 0], [0, 1, 0], [1, 0, 0]], dtype=bool)
    m2 = np.array([[1, 0, 0], [0, 0, 0], [0, 0, 0]], dtype=bool)
    assert banks_per_borrowing_firm([m1, m2]) == pytest.approx(4 / 3)


def test_kept_first_bank_share_counts_households_who_never_left():
    first = np.array([0, 1, 2, 0])
    kw = dict(firm_type=[0, NO_FIRM, NO_FIRM, NO_FIRM], agent_firm=[0, 0, -1, -1])
    records = [record([0, 1, 2, 0], **kw), record([1, 1, 0, 0], **kw), record([0, 1, 2, 0], **kw)]
    # agent 0 heads a firm with staff (its changes are firm switches); agent 2 left and came
    # back: not kept; agents 1 and 3 kept theirs
    assert kept_first_bank_share(records, first) == pytest.approx(2 / 3)
    # a household that becomes a head with staff and switches then is still a keeper
    later = [record([0, 1, 2, 0]), record([1, 1, 2, 0], **kw), record([1, 1, 2, 0])]
    assert kept_first_bank_share(later, first) == pytest.approx(1.0)
    # household months: transitions as a household at both ends (month 0 -> record 0 included)
    assert household_months(records, first) == pytest.approx(3.0)  # agents 1, 2, 3: 3 each
    assert household_months(later, first) == pytest.approx((1 + 3 + 3 + 3) / 4)
