"""Regression tests for the Wave 1 and Wave 2 audit fixes."""

import math
import numpy as np
import pytest

from econostockes.bank import Bank
from econostockes.books import BankBooks
from econostockes.economy import Economy, EconomyConfig
from econostockes.firm_learning import weighted_shares
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, annuity_instalment, max_principal
from econostockes.policy import PolicyConfig
from econostockes.survival import SurvivalConfig
from econostockes.survival_measures import buffer_days, exit_cause_shares
from test_survival_books import BOOKS, _firm
from test_survival_draws import _start_books
from test_survival_helpers import survival_economy


# ----- Wave 1: validation & measure fixes -------------------------------------------------------


def test_outside_h_zero_rejected_with_occupational_founding():
    with pytest.raises(ValueError, match="outside_h"):
        SurvivalConfig(
            posted_wage=True, wage_search=True, vacancy_wages=True, firm_books=True,
            working_owner=True, firm_types=True, learning_exit=True,
            occupational_founding=True, outside_h=0.0,
        )


def test_policy_config_validates_public_finance_and_is_active():
    with pytest.raises(ValueError, match="public_finance"):
        PolicyConfig(public_finance="yes")  # type: ignore[arg-type]
    assert PolicyConfig(public_finance=True, welfare_target="unemployed").is_active


def test_economy_rejects_bad_policy_type_and_bool_floats():
    rng = np.random.default_rng(0)
    g = build_graph(2, "complete", rng)
    with pytest.raises(ValueError, match="policy"):
        Economy(EconomyConfig(n_agents=10), g, rng, policy="bad")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="reach"):
        EconomyConfig(n_agents=10, reach=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="price_sensitivity"):
        EconomyConfig(n_agents=10, price_sensitivity=False)  # type: ignore[arg-type]


def test_money_config_rejects_target_below_min():
    with pytest.raises(ValueError, match="capital_target_ratio"):
        MoneyConfig(capital_ratio_min=0.10, capital_target_ratio=0.08)


def test_bank_books_move_validates_indices_and_bank_rejects_bool_n_agents():
    with pytest.raises(ValueError, match="n_agents"):
        Bank(100, True)  # type: ignore[arg-type]
    books = BankBooks([Bank(100, 5), Bank(100, 5)], net=False)
    with pytest.raises(ValueError, match="payer"):
        books.move(-1, 0, 10)
    with pytest.raises(ValueError, match="payee"):
        books.move(0, 99, 10)


def test_weighted_shares_rejects_infinite_weights():
    with pytest.raises(ValueError, match="finite"):
        weighted_shares(10, {0: math.inf, 1: 1.0})


def test_max_principal_closed_form_matches_annuity_instalment():
    for rate_ppb in (0, 1_000_000, 5_000_000, 12_345_678):
        for term in (1, 6, 24):
            for budget in (0, 1, 7, 50, 250):
                p = max_principal(budget, rate_ppb, term)
                assert annuity_instalment(p, rate_ppb, term) <= budget
                assert annuity_instalment(p + 1, rate_ppb, term) > budget
                assert max_principal(budget, rate_ppb, term, cap=10) == min(p, 10)


def test_lender_totals_uses_cash_bank_for_firm_books_capitalist():
    e = survival_economy(0, capital=BOOKS, firm_books=True, posted_wage=True)
    _firm(e, 0, [1], cash=100, money=50)
    e.deposit_bank[0] = 0
    e.cash_bank[0] = 1
    e.second_bank[0] = -1
    e.banks[1].lend_firm(0, 80)
    totals = e._lender_totals()
    assert totals["firm_debt_total"] == 80
    assert totals["main_bank_debt"] == 80
    assert totals["second_bank_debt"] == 0


def test_buffer_days_skips_missing_capital_and_exit_cause_shares_has_outside_option():
    e = Economy(EconomyConfig(n_agents=10), build_graph(2, "complete", np.random.default_rng(0)),
                np.random.default_rng(0), survival=SurvivalConfig(record_survival=True))
    recs = [e.step_month()]
    assert recs[0].capital is None
    res = buffer_days(recs, 0, employer=True)
    assert res["n"] == 0 and math.isnan(res["median"])
    shares = exit_cause_shares([])
    assert "outside_option" in shares and math.isnan(shares["outside_option"])


# ----- Wave 2: behavioral & accounting fixes ----------------------------------------------------


def test_end_books_firm_preserves_monthly_flow_counters():
    e = survival_economy(0, capital=BOOKS, firm_books=True, posted_wage=True,
                         guarantee=True, legal_form=True)
    _firm(e, 0, [], cash=100, money=10)
    _start_books(e)
    e._undrawn[0] = 30
    e._draws[0] = 15
    e._injected[0] = 20
    e._end_firm(0, cause="solvent_loss")
    assert e._undrawn[0] == 0 and e._equity[0] == 0
    assert e._draws[0] == 15 and e._injected[0] == 20


def test_perceived_pds_uses_start_of_window_equity_at_month_12():
    e = survival_economy(0, capital=BOOKS, firm_books=True, posted_wage=True)
    bank = e.banks[0]
    bank.equity = 1000
    bank.equity_window.clear()
    bank.equity_window.append(1000)
    bank.equity_window_start = 1000
    bank.profit_window.clear()
    # 12 months: month 0 has a big loss driving E_0 = 0, then E recovers to 500
    for m in range(12):
        bank.profit_window.append(-100 if m == 0 else 0)
        bank.equity = 0 if m == 0 else 500
        bank.record_equity()
    # At step 1b of month 12, profit_window sums to -100; start-of-window equity is E_init = 1000
    # (not E_0 = 0, which would falsely give perceived_pd = 1.0).
    assert bank.equity_window_start == 1000
    assert e._perceived_pds()[0] == pytest.approx(0.1)


def test_slf_induced_insolvency_updates_equity_window_and_counts_episode():
    e = survival_economy(0, capital=BOOKS, firm_books=True, posted_wage=True)
    bank = e.banks[0]
    bank.equity = 5
    bank.equity_window.append(5)
    bank.advances = 10_000
    bank.slf_milli = 0
    e._rate_in_force = 0.12
    e._standing_facility()
    assert bank.equity < 0
    assert bank.equity_window[-1] == bank.equity
    bank.start_month()
    assert bank.equity_start < 0
    bank.recapitalise(from_treasury=0, created=100)
    assert bank.month.failure_episodes == 1


def test_wage_resets_floors_wage_index_above_zero():
    e = survival_economy(0, capital=BOOKS, firm_books=True, posted_wage=True)
    _firm(e, 0, [1], cash=500, money=500)
    e.money_config = MoneyConfig(
        bank_enabled=True, price_response_enabled=True,
        wage_reset_months=60, wage_slack_beta=5.0, u_star=0.0, wage_floor=False,
    )
    e.month = 60
    e._founded_month[0] = 0
    e._unemployment_last = 0.5
    e.wage_index[0] = 1.0
    e._wage_resets()
    assert e.wage_index[0] >= 1.0 / e.config.average_wage
    assert e._posted(0) >= 1


def test_solo_job_to_job_move_keeps_offered_wage():
    e = survival_economy(0, capital=BOOKS, firm_books=True, posted_wage=True,
                         wage_search=True, working_owner=True)
    _firm(e, 0, [1], cash=500, money=500)
    _firm(e, 2, [], cash=500, money=500)
    e.wage_index[0] = 1.0
    e.wage_index[2] = 2.0  # solo firm offering double
    offered = e._posted(2)
    e._fire(0, 1, "move")
    e._vacancy_hire(2, 1, move=True)
    assert e._posted(2) == offered
