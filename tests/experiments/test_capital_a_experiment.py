"""The capital plan-A experiment: arm configurations and a quick end-to-end run."""

import dataclasses
import json

import pytest
from econostockes.capital import CapitalConfig
from experiments.money import capital_a
from experiments.money import several_banks


def test_arm_configs():
    econ0, money0, banking0 = several_banks.arm_config("layer2_banks5")
    for arm in capital_a.ARMS:
        econ, money, banking, capital = capital_a.arm_config(arm)
        assert (econ, money, banking) == (econ0, money0, banking0), arm
        assert capital.record_firms, arm
    cfg = lambda arm: capital_a.arm_config(arm)[3]
    assert cfg("base") == CapitalConfig(record_firms=True)
    assert cfg("steady") == CapitalConfig(record_firms=True, monthly_production=True)
    exit_ = CapitalConfig(record_firms=True, smooth_firing=True, exit_rule="net_worth")
    assert cfg("exit") == exit_
    assert cfg("exit_steady") == dataclasses.replace(exit_, monthly_production=True)
    cap = dataclasses.replace(exit_, capital_enabled=True)
    assert cfg("capital") == cap
    assert cfg("capital_steady") == dataclasses.replace(cap, monthly_production=True)
    assert cfg("capital_last_worker") == CapitalConfig(record_firms=True, capital_enabled=True)
    sweeps = {"dormancy_max": (0, 24), "exit_patience": (3, 12), "capital_bonus": (0.25, 1.0),
              "depreciation": (0.005, 0.018), "fire_sale_haircut": (0.3, 0.8)}
    for field, values in sweeps.items():
        for v in values:
            arm = f"capital_{field}_{v}"
            assert cfg(arm) == dataclasses.replace(cap, **{field: v}), arm
            assert capital_a.baseline_of(arm) == "capital"
    assert len(capital_a.ARMS) == 7 + 10
    want = {"base": None, "steady": "base", "exit": "base", "exit_steady": "exit",
            "capital": "exit", "capital_steady": "capital", "capital_last_worker": "base"}
    for arm, of in want.items():
        assert capital_a.baseline_of(arm) == of
    with pytest.raises(ValueError, match="nope"):
        capital_a.arm_config("nope")
    with pytest.raises(ValueError, match="nope"):
        capital_a.baseline_of("nope")


@pytest.mark.slow
def test_quick_experiment_writes_json(tmp_path):
    result = capital_a.run_experiment(tmp_path, quick=True, seeds=(0, 1),
                                      arms=("base", "capital"))
    assert json.loads((tmp_path / "capital_a.json").read_text()) == result
    assert result["checks"] and all(v is True for v in result["checks"].values())
    assert set(result["summary"]) == {"base", "capital"}
    assert result["summary"]["capital"]["survival_12m"]["n"] == 2
    assert result["baselines"]["capital"] == "exit" and "capital" not in result["steps"]
    assert result["targets"]
