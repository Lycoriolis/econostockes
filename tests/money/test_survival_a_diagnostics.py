"""The survival plan-A diagnostics: each definition on a hand-made case, and quick wrapped runs."""

import json
import math

import numpy as np
import pytest
from econostockes.system import CAPITALIST, NO_FIRM, STATE
from experiments.money import survival_a
from experiments.money import survival_a_diagnostics as sad
from experiments.money.money_smoke import _clean

QUICK = survival_a.QUICK


def test_changed_employer_counts_those_employed_at_the_start_with_another_employer_at_the_end():
    before = np.array([-1, 0, 0, 3, 3, -1])
    after = np.array([0, 0, 3, -1, 3, -1])
    # agent 0 had no job at the start; 1 and 4 stay; 2 changes firm; 3 loses its job
    assert sad.changed_employer(before, after) == 2


def test_separation_shares_are_window_sums_over_employment_at_the_month_start():
    months = {"employed_start": [100, 100, 200, 300], "fired_f1": [50, 5, 10, 15],
              "laid_off_6c": [0, 0, 0, 5], "job_to_job": [9, 1, 2, 3],
              "arrears_quits": [9, 0, 0, 0], "employer_changed": [70, 10, 20, 30]}
    assert sad.separation_shares(months, 1) == {
        "employed_start": 600, "fired_f1": 0.05, "laid_off_6c": pytest.approx(5 / 600),
        "job_to_job": 0.01, "arrears_quits": 0.0, "employer_changed": 0.1}


CALLS = [sad.Call(month=3, owner_money=10, household_debt=40, net_money=-30, paid=0),
         sad.Call(month=5, owner_money=50, household_debt=20, net_money=30, paid=25),
         sad.Call(month=9, owner_money=0, household_debt=0, net_money=0, paid=0)]


def test_guarantee_stats_sum_the_calls_and_count_owners_with_net_money():
    assert sad.guarantee_stats(CALLS) == {
        "calls": 3, "owner_net_positive": 1, "owner_money": 60, "household_debt": 60, "paid": 25}


def test_guarantee_stats_from_a_month_on():
    assert sad.guarantee_stats(CALLS, 5) == {
        "calls": 2, "owner_net_positive": 1, "owner_money": 50, "household_debt": 20, "paid": 25}
    assert sad.guarantee_stats(CALLS, 10) == {
        "calls": 0, "owner_net_positive": 0, "owner_money": 0, "household_debt": 0, "paid": 0}


def test_block_means_split_the_window_into_consecutive_blocks():
    assert sad.block_means([99, 99, 1, 3, 5, 7, 9, 11], 2, blocks=3) == [2.0, 6.0, 10.0]


def test_block_means_give_the_first_blocks_the_months_left_over():
    assert sad.block_means([0, 1, 2, 3, 4, 5, 6], 0, blocks=3) == [1.0, 3.5, 5.5]


def test_block_means_skip_months_without_a_value():
    assert sad.block_means([99, 1.0, math.nan, 4.0, 6.0], 1, blocks=2) == [1.0, 5.0]


def test_posted_wage_of_the_employed_is_the_mean_over_workers_of_capitalist_firms():
    employer = np.array([-1, 0, 0, 3, -1, 5])
    firm_type = np.array([CAPITALIST, NO_FIRM, NO_FIRM, CAPITALIST, NO_FIRM, STATE])
    posted = np.array([40, 0, 0, 70, 0, 99])
    # two workers at head 0 (wage 40), one at head 3 (wage 70); head 5 is a state firm
    assert sad.posted_wage_of_employed(employer, firm_type, posted) == 50.0


def test_posted_wage_of_the_employed_is_nan_with_no_one_employed():
    none = np.array([-1, -1])
    assert math.isnan(sad.posted_wage_of_employed(none, np.array([NO_FIRM, NO_FIRM]),
                                                  np.array([0, 0])))


def test_arms_are_arms_of_the_experiment():
    assert sad.ARMS == ("search", "wages", "wages_taylor", "books", "books_guarantee",
                        "books_only")
    assert set(sad.ARMS) <= set(survival_a.ARMS)


@pytest.mark.slow
def test_wrapped_run_gives_the_experiments_own_row():
    for arm in ("wages", "books_guarantee"):
        task = (arm, 0, QUICK)
        assert _clean(sad.run_arm(task)["row"]) == _clean(survival_a._run_one(task)["row"]), arm


@pytest.mark.slow
def test_blocks_average_to_the_rows_window_means():
    out = sad.run_arm(("books", 0, QUICK))
    row, blocks = out["row"], out["diagnostics"]["blocks"]
    window = QUICK["months"] - QUICK["discard"]
    lengths = [len(b) for b in np.array_split(np.arange(window), 5)]
    mean = lambda key: np.average(blocks[key], weights=lengths)
    n = QUICK["n_agents"]
    assert mean("workers") == pytest.approx(row["worker_share"] * n)
    assert mean("job_seekers") == pytest.approx(row["searching_unemployment"] * n)
    assert mean("price") == pytest.approx(row["mean_price"])
    assert all(wage > 0 for wage in blocks["posted_wage_employed"])


@pytest.mark.slow
def test_layoffs_are_f1_without_the_books_and_step_6c_with_them():
    plain = sad.run_arm(("wages", 0, QUICK))["diagnostics"]["separations"]
    books = sad.run_arm(("books", 0, QUICK))["diagnostics"]["separations"]
    assert plain["fired_f1"] > 0 and plain["laid_off_6c"] == 0
    assert books["laid_off_6c"] > 0
    for sep in (plain, books):
        assert 0 < sep["employer_changed"] < 1 and sep["employed_start"] > 0


@pytest.mark.slow
def test_guarantee_is_called_only_in_the_guarantee_arm():
    without = sad.run_arm(("books", 0, QUICK))["diagnostics"]["guarantee"]
    assert without["run"]["calls"] == without["window"]["calls"] == 0
    called = sad.run_arm(("books_guarantee", 0, QUICK))["diagnostics"]["guarantee"]
    assert called["run"]["calls"] >= called["window"]["calls"] > 0
    assert called["run"]["paid"] >= 0


@pytest.mark.slow
def test_quick_experiment_writes_json(tmp_path):
    result = sad.run_experiment(tmp_path, quick=True, arms=("wages", "books_guarantee"))
    assert json.loads((tmp_path / "survival_a_diagnostics.json").read_text()) == result
    assert set(result["rows"]) == set(result["diagnostics"]) == {"wages", "books_guarantee"}
    diag = result["diagnostics"]["wages"]
    assert set(diag) == {"separations", "guarantee", "blocks"}
    assert set(diag["blocks"]) == {"workers", "job_seekers", "posted_wage_employed", "price"}
    assert all(len(v) == 5 for v in diag["blocks"].values())
    assert result["checks"] == {"rows_match_survival_a": None}  # no survival_a.json beside it


@pytest.mark.slow
def test_rows_are_checked_against_the_experiments_json(tmp_path):
    survival_a.run_experiment(tmp_path, quick=True, seeds=(0,), arms=("wages",))
    result = sad.run_experiment(tmp_path, quick=True, arms=("wages",))
    assert result["checks"] == {"rows_match_survival_a": True}
    doctored = json.loads((tmp_path / "survival_a.json").read_text())
    doctored["rows"]["wages"][0]["entrants"] += 1
    (tmp_path / "survival_a.json").write_text(json.dumps(doctored))
    again = sad.run_experiment(tmp_path, quick=True, arms=("wages",))
    assert again["checks"] == {"rows_match_survival_a": False}


@pytest.mark.slow
def test_blocks_are_undefined_without_search_and_posted_wages():
    blocks = sad.run_arm(("books_only", 0, QUICK))["diagnostics"]["blocks"]
    assert all(math.isnan(x) for x in blocks["job_seekers"] + blocks["posted_wage_employed"])
    assert all(x > 0 for x in blocks["workers"] + blocks["price"])
