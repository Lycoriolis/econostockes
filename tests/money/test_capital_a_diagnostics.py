"""The capital plan-A diagnostics: each definition on a hand-made case, and quick wrapped runs."""

import dataclasses
import json
import math

import numpy as np
import pytest
from econostockes.system import CAPITALIST, NO_FIRM, STATE
from experiments.money import capital_a
from experiments.money import capital_a_diagnostics as cad
from experiments.money.money_smoke import _clean

SPELLS = [(1, 120, 120, "last_worker"), (2, 121, 125, "bankrupt"), (3, 130, None, None),
          (4, 140, 140, "bankrupt")]


def panel(born, staff, revenue=None, wages=None, money=None):
    """A month-end panel from per-agent lists (one list of months per agent); a head has a
    capitalist firm in the months where `born` is not -1."""
    born = np.array(born).T
    zeros = np.zeros_like(born)
    arr = lambda rows: zeros if rows is None else np.array(rows).T
    return cad.Panel(born, np.array(staff).T, np.where(born >= 0, CAPITALIST, NO_FIRM),
                     arr(revenue), arr(wages), arr(money))


# Six months, window from month 2. Agent 0 is dormant in months 1-2 and rehires; agent 1 goes
# dormant in month 3 and stays so; agent 2 is dormant before the window only; agent 3 is dormant
# in months 2-3, closes and founds a new firm in month 4; agent 4 is dormant in months 2-3 and
# closes; agent 5 founds in month 2, closes and founds again in month 3.
FIRMS = panel(
    born=[[0, 0, 0, 0, 0, 0], [-1, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 4, 4],
          [0, 0, 0, 0, -1, -1], [-1, -1, 2, 3, 3, 3]],
    staff=[[1, 0, 0, 2, 2, 2], [0, 1, 1, 0, 0, 0], [0, 0, 1, 1, 1, 1], [1, 1, 0, 0, 1, 1],
           [1, 1, 0, 0, 0, 0], [0, 0, 1, 1, 1, 1]])


def test_founding_month_ends_counts_firms_ended_in_the_month_they_were_born():
    assert cad.founding_month_ends(SPELLS) == {
        "entrants": 4, "n": 2, "by_cause": {"last_worker": 1, "bankrupt": 1}}


def test_exits_by_age_counts_ended_firms_up_to_that_age():
    assert cad.exits_by_age(SPELLS, 3) == {"exits": 3, "n": 2}
    assert cad.exits_by_age(SPELLS, 4) == {"exits": 3, "n": 3}


def test_dormant_spells_reach_the_window_and_end_in_a_rehire_by_the_same_firm_only():
    assert cad.dormant_spells(FIRMS, 2) == {"spells": 4, "rehired": 1}


def test_dormant_spells_cover_capitalist_firms_only():
    state = FIRMS.firm_type.copy()
    state[:, 0] = STATE
    assert cad.dormant_spells(FIRMS._replace(firm_type=state), 2) == {"spells": 3, "rehired": 0}


def test_staffed_transitions_count_a_firm_that_loses_its_staff_or_is_replaced():
    assert cad.staffed_transitions(FIRMS, 2) == {"staffed": 10, "lost": 2}


def test_one_worker_months_of_window_born_firms_without_the_founding_month():
    p = panel(born=[[-1, 1, 1, 1, 1], [0, 0, 0, 0, 0]], staff=[[0, 1, 1, 2, 1], [1, 1, 1, 1, 1]],
              revenue=[[0, 10, 30, 99, 50], [9, 9, 9, 9, 9]],
              wages=[[0, 5, 20, 99, 70], [1, 1, 1, 1, 1]])
    out = cad.one_worker(p, 1)
    assert out["n"] == 2 and out["profit_mean"] == -5.0
    assert out["profit_sd"] == pytest.approx(math.sqrt(450))
    assert out["revenue_sd"] == pytest.approx(math.sqrt(200))
    assert out["wages_sd"] == pytest.approx(math.sqrt(1250))


def test_one_worker_spread_needs_two_firm_months():
    p = panel(born=[[-1, 1, 1]], staff=[[0, 1, 1]], revenue=[[0, 4, 9]], wages=[[0, 1, 2]])
    out = cad.one_worker(p, 1)
    assert out["n"] == 1 and out["profit_mean"] == 7.0 and math.isnan(out["profit_sd"])


def test_first_month_end_counts_firms_alive_then_and_those_without_staff():
    spells = [(0, 1, None, None), (1, 2, 2, "bankrupt"), (2, 3, 5, "voluntary")]
    p = panel(born=[[-1, 1, 1, 1, 1, 1], [-1] * 6, [-1, -1, -1, 3, 3, -1]],
              staff=[[0, 1, 1, 1, 1, 1], [0] * 6, [0, 0, 0, 0, 1, 0]])
    assert cad.first_month_end(spells, p) == {"firms": 3, "alive": 2, "no_staff": 1}


def test_ledger_by_age_runs_from_the_founding_month_to_the_closing_month():
    spells = [(0, 1, 2, "bankrupt"), (1, 2, None, None)]
    p = panel(born=[[-1, 1, 1, -1, -1], [-1, -1, 2, 2, 2]], staff=[[0] * 5, [0] * 5],
              revenue=[[0, 10, 4, 0, 0], [0, 0, 20, 8, 3]],
              wages=[[0, 6, 9, 0, 0], [0, 0, 5, 8, 9]],
              money=[[50, 54, 49, 49, 49], [70, 70, 85, 85, 79]])
    ledger = cad.ledger_by_age(spells, p, range(4))
    assert ledger[:3] == [
        {"age": 0, "firm_months": 2, "profit": 9.5, "owner_money": 69.5},
        {"age": 1, "firm_months": 2, "profit": -2.5, "owner_money": 67.0},
        {"age": 2, "firm_months": 1, "profit": -6.0, "owner_money": 79.0}]
    assert ledger[3]["firm_months"] == 0 and math.isnan(ledger[3]["profit"])


CLOSURES = [
    cad.Closure(month=12, head=1, born=10, cause="bankrupt", staff=0, firm_owed=0, money=4,
                household_debt=30, household_loan=True, net_worth=-26, two_avg_wage=100),
    cad.Closure(month=15, head=2, born=10, cause="bankrupt", staff=2, firm_owed=40, money=10,
                household_debt=0, household_loan=False, net_worth=-30, two_avg_wage=100),
    cad.Closure(month=16, head=3, born=11, cause="voluntary", staff=0, firm_owed=0, money=60,
                household_debt=10, household_loan=True, net_worth=50, two_avg_wage=120),
    cad.Closure(month=11, head=4, born=11, cause="bankrupt", staff=1, firm_owed=0, money=0,
                household_debt=20, household_loan=True, net_worth=-20, two_avg_wage=80),
    cad.Closure(month=13, head=5, born=5, cause="dormant", staff=0, firm_owed=0, money=9,
                household_debt=0, household_loan=False, net_worth=9, two_avg_wage=100),
    cad.Closure(month=15, head=0, born=10, cause="voluntary", staff=1, firm_owed=0, money=30,
                household_debt=0, household_loan=False, net_worth=30, two_avg_wage=100),
]


def test_closure_stats_cover_window_born_firms_by_cause():
    out = cad.closure_stats(CLOSURES, 10)
    assert {k: out[k] for k in ("n", "before_age_5", "at_age_5", "at_age_0")} == {
        "n": 5, "before_age_5": 2, "at_age_5": 3, "at_age_0": 1}
    assert set(out["by_cause"]) == {"bankrupt", "voluntary"}
    b = out["by_cause"]["bankrupt"]
    assert b == {"n": 3, "owing_a_bank": 1, "no_staff": 1, "median_money_wages": 0.08,
                 "household_loan": 2, "mean_household_debt": pytest.approx(50 / 3),
                 "median_net_worth": -26.0, "at_age_5": 1}
    v = out["by_cause"]["voluntary"]
    assert v == {"n": 2, "owing_a_bank": 0, "no_staff": 1, "median_money_wages": 0.8,
                 "household_loan": 1, "mean_household_debt": 5.0, "median_net_worth": 40.0,
                 "at_age_5": 2}


def test_voluntary_at_age_reads_the_founding_month_and_the_last_two_months():
    revenue = np.zeros((17, 6), dtype=int)
    wages = np.zeros((17, 6), dtype=int)
    wages[11, 3], revenue[11, 3], revenue[15, 3], revenue[16, 3] = 100, 60, 20, 10
    wages[10, 0], revenue[10, 0], revenue[14, 0], revenue[15, 0] = 120, 50, 30, 0
    blank = np.zeros((17, 6), dtype=int)
    p = cad.Panel(blank, blank, blank, revenue, wages, blank)
    assert cad.voluntary_at_age(CLOSURES, p, 10, 5) == {
        "n": 2, "founding_wages": 110.0, "founding_revenue": 55.0, "revenue_before": 25.0,
        "revenue_at": 5.0}


def test_founder_stats_are_net_money_in_mean_wages_at_window_foundings():
    foundings = [cad.Founding(month=9, net_money=500, two_avg_wage=100),
                 cad.Founding(month=10, net_money=100, two_avg_wage=100),
                 cad.Founding(month=11, net_money=60, two_avg_wage=120),
                 cad.Founding(month=12, net_money=250, two_avg_wage=100)]
    assert cad.founder_stats(foundings, 10) == {
        "n": 3, "median_net_wages": 2.0, "below_2_wages": 1, "median_net_coins": 100.0}


def test_default_stats_split_the_write_offs_by_whether_the_firm_had_ended():
    defaults = [cad.Default(month=9, ended=True, revenue=0, wages=50),
                cad.Default(month=10, ended=True, revenue=0, wages=100),
                cad.Default(month=10, ended=True, revenue=7, wages=200),
                cad.Default(month=11, ended=False, revenue=30, wages=60)]
    assert cad.default_stats(defaults, 10) == {
        "write_offs": 3, "by_ended_firms": 2, "ended_zero_revenue": 1, "mean_wages_paid": 120.0,
        "mean_wages_paid_ended": 150.0}


def test_wanting_stats_compare_the_order_with_the_owners_money_reserve_and_budget():
    orders = [cad.Order(month=9, units=5, price=10.0, money=0, reserve=0, budget=0, installed=0),
              cad.Order(month=10, units=4, price=10.0, money=100, reserve=150, budget=0,
                        installed=0),
              cad.Order(month=11, units=10, price=12.5, money=50, reserve=30, budget=20,
                        installed=3),
              cad.Order(month=12, units=2, price=10.0, money=0, reserve=0, budget=0, installed=0),
              cad.Order(month=12, units=1, price=9.5, money=400, reserve=100, budget=300,
                        installed=0)]
    assert cad.wanting_stats(orders, 10) == {
        "n": 4, "median_units": 3.0, "median_cost": 30.0, "median_money": 75.0,
        "median_reserve": 65.0, "money_below_reserve": 1, "budget_zero": 2,
        "budget_below_price": 2, "budget_covers_order": 1, "median_cost_over_money": 0.4,
        "none_installed": 3}


def test_default_after_exit_looks_at_the_same_heads_previous_exit():
    exits = [(1, 5, "bankrupt"), (1, 6, "default"), (2, 7, "default"), (1, 9, "default")]
    assert cad.default_after_exit(exits) == {"default_exits": 3, "within_a_month": 1}


def test_window_stats_are_sums_over_sums_and_monthly_means():
    months = {"wage_bill": [0, 0, 10, 20, 30, 40], "revenue": [0, 0, 20, 20, 40, 20],
              "workers": [0, 0, 5, 5, 10, 5], "two_avg_wage": [0, 0, 100, 110, 120, 130],
              "price": [0, 0, 2.0, 4.0, 6.0, 8.0], "goods_sold": [0, 0, 8, 8, 12, 12],
              "units": [0, 0, 8, 8, 12, 12], "hire_units": [0, 0, 2, 2, 3, 3],
              "firm_defaults": [5, 5, 1, 0, 2, 0]}
    assert cad.window_stats(months, 2, edge=2) == {
        "wage_share": 1.0, "wage_share_last": pytest.approx(70 / 60), "wage_per_worker": 4.0,
        "mean_wage": 57.5, "mean_wage_first": 52.5, "mean_wage_last": 62.5, "mean_price": 5.0,
        "units_month": 10.0, "hire_units_month": 2.5, "workers_month_end": 6.25,
        "goods_sold_month": 10.0, "defaulting_firms": 3}


def test_variants_are_settings_of_the_arms_configs():
    assert set(cad.VARIANTS) == {"exit_no_wage_slack", "exit_fixed_rate", "capital_no_buffer",
                                 "capital_no_gate", "capital_no_growth_cap"}
    for name, (arm, money_kw, capital_kw) in cad.VARIANTS.items():
        _, money, _, capital = capital_a.arm_config(arm)
        changed = (dataclasses.replace(money, **money_kw),
                   dataclasses.replace(capital, **capital_kw))
        assert changed != (money, capital), name
    assert set(cad.ARMS) <= set(capital_a.ARMS)


@pytest.mark.slow
def test_wrapped_run_gives_the_experiments_own_row():
    for arm in ("base", "capital"):
        task = (arm, 0, capital_a.QUICK)
        assert _clean(cad.run_arm(task)["row"]) == _clean(capital_a._run_one(task)["row"]), arm


@pytest.mark.slow
def test_wrappers_agree_with_the_experiments_own_counts():
    out = cad.run_arm(("capital", 0, capital_a.QUICK))
    row, diag = out["row"], out["diagnostics"]
    assert diag["founding_month_ends"]["entrants"] == row["entrants"]
    assert diag["founders"]["n"] == row["entrants"]
    assert diag["window"]["goods_sold_month"] == pytest.approx(row["goods_sold_month"])
    assert diag["closures"]["n"] > 0 and diag["defaults"]["write_offs"] > 0


@pytest.mark.slow
def test_wanting_firm_months_are_the_gates_ordering_ones():
    # at the quick size the gate passes in `capital_last_worker`, never in `capital`
    out = cad.run_arm(("capital_last_worker", 0, capital_a.QUICK))
    gate = out["row"]["gate"]
    assert out["diagnostics"]["wanting"]["n"] == round(
        gate["ordering_share"] * gate["evaluated"]) > 0


@pytest.mark.slow
def test_variant_without_a_change_is_the_arm_and_with_one_is_not():
    plain = _clean(capital_a._run_one(("capital", 0, capital_a.QUICK))["row"])
    same = cad.run_variant(("capital", {}, {}, 0, capital_a.QUICK))
    assert _clean(same["row"]) == plain
    other = cad.run_variant(("capital", {}, {"cash_buffer_months": 0}, 0, capital_a.QUICK))
    assert _clean(other["row"]) != plain


@pytest.mark.slow
def test_quick_experiment_writes_json(tmp_path):
    result = cad.run_experiment(tmp_path, quick=True, arms=("base", "capital"),
                                variants=("capital_no_buffer",))
    assert json.loads((tmp_path / "capital_a_diagnostics.json").read_text()) == result
    assert set(result["rows"]) == set(result["diagnostics"]) == {"base", "capital"}
    assert set(result["variants"]) == {"capital_no_buffer"}
    assert result["variants"]["capital_no_buffer"]["capital"] == {"cash_buffer_months": 0}
    assert result["head_debt"]["default_exits"] >= result["head_debt"]["within_a_month"] >= 0
    assert result["checks"] == {"rows_match_capital_a": None}  # no capital_a.json beside it


@pytest.mark.slow
def test_rows_are_checked_against_the_experiments_json(tmp_path):
    capital_a.run_experiment(tmp_path, quick=True, seeds=(0,), arms=("base", "capital"))
    result = cad.run_experiment(tmp_path, quick=True, arms=("base", "capital"), variants=())
    assert result["checks"] == {"rows_match_capital_a": True}
    doctored = json.loads((tmp_path / "capital_a.json").read_text())
    doctored["rows"]["capital"][0]["entrants"] += 1
    (tmp_path / "capital_a.json").write_text(json.dumps(doctored))
    again = cad.run_experiment(tmp_path, quick=True, arms=("base", "capital"), variants=())
    assert again["checks"] == {"rows_match_capital_a": False}
