import json
import math
from types import SimpleNamespace

import numpy as np
import pytest
from experiments.money.credit_causes import (
    LADDER,
    LADDER_ARMS,
    SWEEP,
    WRIGHT_ARMS,
    arm_config,
    baseline_of,
    run_experiment,
)

from econostockes.inflation import capitalist_median_life, zero_wage_run_share, zero_wage_share
from econostockes.money import MoneyConfig
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.system import CAPITALIST, NO_FIRM

ECONOMY_SWITCHES = {"monthly_payroll", "owner_keeps_payroll"}
DEFAULT = MoneyConfig()


def _switches(arm):
    econ, money = arm_config(arm)
    on = {k for k, v in econ.items() if v}
    on |= {s for s in LADDER if s not in ECONOMY_SWITCHES and getattr(money, s)}
    return on, money


def test_arm_configs():
    on, money = _switches("rung0")
    assert on == set() and money.bank_failure == "bankrupt"
    assert money.bank_enabled and money.firm_credit_enabled and money.hh_credit_enabled
    on, money = _switches("rung3")
    assert arm_config("rung3")[0] == {"monthly_payroll": True}
    assert on == {"monthly_payroll", "hh_reserve_instalments", "smooth_underwriting"}
    assert _switches("alone_cash_interest_income")[0] == {"cash_interest_income"}
    assert _switches("rung7")[0] == set(LADDER)
    for arm in WRIGHT_ARMS:
        assert arm_config(arm)[1].is_default
    assert arm_config("both_wright")[0] == {"monthly_payroll": True, "owner_keeps_payroll": True}
    assert arm_config("dial_recapitalise_0")[1].bank_failure == "recapitalise"
    assert arm_config("dial_recapitalise_7")[1].bank_failure == "recapitalise"
    assert _switches("dial_recapitalise_7")[0] == set(LADDER)
    assert {f"alone_{s}" for s in LADDER} <= set(LADDER_ARMS)
    econ, money = arm_config("sweep_underwriting_months_3")
    assert money.underwriting_months == 3 and _switches("sweep_underwriting_months_3")[0] == set(LADDER)
    assert set(SWEEP) == {"underwriting_months", "bank_equity_init", "invest_share"}
    assert 0.0 in SWEEP["invest_share"]
    assert arm_config("sweep_invest_share_0.0")[1].invest_share == 0.0
    on, money = _switches("no_investors_2")
    assert on == set(LADDER[:2]) and money.invest_share == 0.0
    assert money.bank_failure == "bankrupt" and "no_investors_2" in LADDER_ARMS
    assert baseline_of("no_investors_2") == "rung2"
    with pytest.raises(ValueError, match="arm"):
        arm_config("helicopter")


def _records(wages, n_records, capitalist_months=None):
    """Agent 0 heads a capitalist firm; agents 1.. are its workers with these wage incomes."""
    n = len(wages) + 1
    out = []
    for t in range(n_records):
        cls = np.full(n, WORKERS)
        cls[0] = CAPITALISTS
        firm = np.zeros(n, dtype=int)
        ftype = np.full(n, NO_FIRM)
        ftype[0] = CAPITALIST
        income = np.array([0] + [w[t] for w in wages])
        out.append(SimpleNamespace(agent_class=cls, agent_firm=firm, firm_type=ftype,
                                   agent_wage_income=income))
    return out


def test_wage_measures_on_synthetic_records():
    records = _records([[0, 0, 0, 5], [5, 5, 5, 5]], 4)
    assert zero_wage_share(records) == pytest.approx(2 / 6)
    assert zero_wage_run_share(records) == pytest.approx(1 / 6)
    # a head that is capitalist in records 1-2 of 5
    life = []
    for t in range(5):
        cls = np.array([UNEMPLOYED])
        ftype = np.array([CAPITALIST if t in (1, 2) else NO_FIRM])
        life.append(SimpleNamespace(agent_class=cls, agent_firm=np.array([-1]),
                                    firm_type=ftype, agent_wage_income=np.array([0])))
    assert capitalist_median_life(life) == 2
    # a spell cut by the first or the last record is left out
    assert math.isnan(capitalist_median_life(_records([[1, 1, 1]], 3)))


@pytest.mark.slow
def test_quick_experiment_writes_json(tmp_path):
    arms = ("wright_base", "monthly_payroll", "rung0", "rung1", "alone_hh_reserve_instalments")
    result = run_experiment(tmp_path, quick=True, seeds=(0, 1), arms=arms)
    assert json.loads((tmp_path / "credit_causes.json").read_text()) == result
    assert result["checks"] == {"identity_exact": True, "wright_base_matches_no_money": True}
    for arm in ("rung1", "monthly_payroll"):
        # cells carry "n" (finite seeds) besides mean and sd
        assert {"mean", "sd", "n"} <= set(result["steps"][arm]["unemployment"])
        assert result["steps"][arm]["unemployment"]["n"] == 2
    for arm in ("rung0", "rung1", "alone_hh_reserve_instalments"):
        for row in result["rows"][arm]:
            assert {"firms_with_loan_share", "firm_default_rate", "households_with_debt_share",
                    "median_dsr", "share_dsr_above_40", "hh_chargeoff_rate",
                    "hh_write_offs_to_loan_stock", "hh_write_offs_to_window_lending",
                    "firm_defaults_per_loan_month", "hh_median_principal", "hh_median_debt",
                    "hh_median_debt_to_income"} <= set(row["credit"])
            assert row["invested"] >= 0 and row["bail_in"] >= 0
            assert "hh_chargeoffs_per_debtor_month" not in row["credit"]
    assert {"mean", "sd", "n"} <= set(result["summary"]["rung0"]["unemployment"])
    assert result["seeds"] == [0, 1] and "wall_time_s" in result and result["targets"]
