"""The cover calibration (plan A, Task 4): rung 7, one bank, seeds 100-104."""

import numpy as np
import pytest
from experiments.money.bank_calibration import SEEDS, calibrate_cover, cover_for_seed
from experiments.money.credit_causes import QUICK, TOP_RUNG, _build, arm_config


def test_seeds():
    assert SEEDS == (100, 101, 102, 103, 104)


@pytest.mark.slow
def test_calibrate_cover_quick():
    got = calibrate_cover((100,), quick=True)
    assert isinstance(got, int) and got > 0
    econ, money = arm_config(TOP_RUNG)
    e = _build(100, dict(QUICK, months=60), econ, money)
    records = [e.step_month() for _ in range(60)]  # record 59 exists: quick runs are 60 months
    p99 = round(float(np.percentile(records[59].agent_money, 99)))
    assert p99 > 0
    ref, last = records[11].monetary.price_index, records[59].monetary.price_index
    assert got == cover_for_seed(100, quick=True) == round(p99 * ref / last) == 432  # 426 before the audit fixes (977a0c6)


@pytest.mark.slow
def test_calibration_quick():
    from experiments.money.bank_calibration import calibrate_switch_cost, household_rate
    got = calibrate_switch_cost((100,), quick=True)
    assert 0.0 <= got <= 20.0
    assert abs(household_rate(got, 100, quick=True) - 0.04) < 0.01
