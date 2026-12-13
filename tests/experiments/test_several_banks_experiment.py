"""The several-banks experiment (plan A, Task 13): arms, runner, JSON."""

import dataclasses
import json

import pytest
from experiments.money.bank_calibration import LAYER2
from experiments.money.credit_causes import TOP_RUNG
from experiments.money.credit_causes import arm_config as rung_config
from experiments.money.several_banks import (
    ARMS,
    CALIBRATION_SEEDS,
    arm_config,
    baseline_of,
    run_experiment,
)

from econostockes.banking import CALIBRATED_SWITCH_COST, BankingConfig

TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")


def test_arm_configs():
    econ7, money7 = rung_config(TOP_RUNG)
    payout_off = dataclasses.replace(money7, payout_above_target=False)
    assert money7.payout_above_target
    for arm in ARMS:
        econ, money, _ = arm_config(arm)
        # every arm is rung 7, the payout-off pair with `payout_above_target` off
        assert econ == econ7 and money == (payout_off if arm.endswith("_payout_off") else money7)
    assert arm_config("one_bank_cb_payout_off")[2] == arm_config("one_bank_cb")[2]
    assert arm_config("layer0_payout_off")[2] == arm_config("layer0")[2]
    assert arm_config("one_bank")[2] == BankingConfig() and BankingConfig().is_default
    assert arm_config("one_bank_cb")[2] == BankingConfig(
        treasury_at_cb=True, bail_in_rule="own_creditors", dgs_enabled=True)
    assert arm_config("layer0")[2] == BankingConfig(**TEN, bank_footprints="national",
                                                    dgs_enabled=True)
    assert arm_config("layer1")[2] == BankingConfig(**TEN, bank_footprints="national",
                                                    dgs_enabled=True, clearing_enabled=True)
    layer2 = arm_config("layer2")[2]
    assert layer2 == BankingConfig(**LAYER2) and layer2.switch_cost == CALIBRATED_SWITCH_COST
    for n in (3, 5):
        cfg = arm_config(f"layer2_banks{n}")[2]
        assert cfg == BankingConfig(**(LAYER2 | {"n_banks": n, "n_national_banks": 2}))
    assert baseline_of("one_bank") is None
    assert baseline_of("one_bank_cb") == "one_bank"
    assert baseline_of("layer0") == "one_bank_cb"  # ruling S12: only the number of banks differs
    assert baseline_of("layer1") == "layer0" and baseline_of("layer2") == "layer1"
    assert baseline_of("layer2_banks3") == baseline_of("layer2_banks5") == "layer2"
    assert baseline_of("one_bank_cb_payout_off") == "one_bank"
    assert baseline_of("layer0_payout_off") == "one_bank_cb_payout_off"
    with pytest.raises(ValueError, match="arm"):
        arm_config("helicopter")


def test_results_seeds_are_not_calibration_seeds(tmp_path):
    assert CALIBRATION_SEEDS == (100, 101, 102, 103, 104)
    with pytest.raises(ValueError, match="seeds"):
        run_experiment(tmp_path, quick=True, seeds=(0, 100), arms=("one_bank",))


@pytest.mark.slow
def test_quick_experiment_writes_json(tmp_path):
    # layer0 added to the brief's two arms: its deposit-rate feature is off (fix round 1)
    arms = ("one_bank", "layer0", "layer2", "one_bank_cb_payout_off", "layer0_payout_off")
    result = run_experiment(tmp_path, quick=True, seeds=(0, 1), arms=arms)
    assert json.loads((tmp_path / "several_banks.json").read_text()) == result
    assert result["checks"] and all(v is True for v in result["checks"].values()), result["checks"]
    assert {"None/0", "None/1"} <= set(result["run_seconds"])  # the control on every seed
    for arm in arms:
        for cell in result["summary"][arm].values():
            assert set(cell) == {"mean", "sd", "n"}
    assert "layer2" not in result["steps"]  # its baseline, layer1, did not run
    assert {"one_bank_cb_payout_off", "layer0_payout_off"} <= set(result["steps"])
    assert result["steps"]["layer0_payout_off"]["bank_equity"]["n"] == 2
    banking = result["summary"]["layer2"]
    assert banking["banking.cr5"]["n"] == 2 and 0 < banking["banking.cr5"]["mean"] <= 1
    assert banking["banking.hh_switching_rate"]["n"] == 2
    for seed_row in result["rows"]["layer2"]:
        b = seed_row["banking"]
        assert b["kept_first_bank_share_120m_implied"] == (1 - b["hh_switching_rate"]) ** 10
        assert 0 < b["household_months"] <= 36
        assert b["deposit_rate"] is not None and b["pass_through_beta"] is not None
        for cls in ("young", "old"):  # main-bank pricing on: the class hazards are read
            assert 0 <= b[f"class_hazard_{cls}"] <= 1
            assert 0 <= b[f"class_hazard_{cls}_at_cap_share"] <= 1
    for arm in ("layer0", "layer2", "layer0_payout_off"):
        for seed_row in result["rows"][arm]:  # the fund is on: month-120 fields
            b = seed_row["banking"]
            assert b["covered_deposits_end"] > 0
            assert b["fund_to_covered_end"] == b["dgs_fund"] / b["covered_deposits_end"]
            assert b["deposits_to_covered_end"] >= 1
            assert 0.75 <= b["premium_multiplier_end"] <= 1.5
            assert 0 <= b["premium_multiplier_3_4_share_end"] <= 1
        for cell in result["per_bank"][arm]["premium_multiplier_end"]:
            assert cell["mean"] is not None and 0.75 <= cell["mean"] <= 1.5
    for seed_row in result["rows"]["layer0"]:  # no deposit rates: not measured, not 0
        assert seed_row["banking"]["deposit_rate"] is None
        assert seed_row["banking"]["pass_through_beta"] is None
        assert seed_row["banking"]["class_hazard_young"] is None  # no main-bank pricing
    assert len(result["per_bank"]["layer2"]["firm_loss_share"]) == 10
    assert result["exposure"]["layer2"]["n"] > 0
    # the exposure is the cap's own measure, so no window loan of layer 2 exceeds the cap
    assert result["exposure"]["layer2"]["max"] <= 0.25
    assert result["targets"] and result["calibration"]["switch_cost"] == CALIBRATED_SWITCH_COST
