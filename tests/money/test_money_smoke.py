import json

import pytest
from experiments.money.money_smoke import ARMS, PATH_ARMS, arm_config, identity_exact, run_smoke


def test_arm_configs():
    assert arm_config("off").is_default
    assert arm_config("no_bank").price_response_enabled and not arm_config("no_bank").bank_enabled
    assert arm_config("path_treasury", both_path=(5, -5)).issuance_path == (5, -5)
    assert arm_config("pulse", pulse_month=2, m0=1000).issuance_path == (0, 0, 100)
    with pytest.raises(ValueError, match="arm"):
        arm_config("helicopter")


def test_identity_exact_needs_a_measured_gap():
    assert not identity_exact({"off": {"max_abs_identity_gap": None}})
    assert not identity_exact({})
    assert identity_exact({"off": {"max_abs_identity_gap": None},
                           "both": {"max_abs_identity_gap": 0}})
    assert not identity_exact({"a": {"max_abs_identity_gap": 0},
                               "b": {"max_abs_identity_gap": 1}})


@pytest.mark.slow
def test_quick_smoke_writes_every_arm(tmp_path):
    result = run_smoke(tmp_path, quick=True, seed=0)
    assert json.loads((tmp_path / "money_smoke.json").read_text()) == result
    assert set(result["arms"]) == set(ARMS)
    assert set(result["checks"]) == {"identity_exact", "off_matches_no_money"}
    assert result["checks"]["identity_exact"] and result["checks"]["off_matches_no_money"]
    gaps = result["replay_money_gap"]  # reported, not asserted
    assert set(gaps) == set(PATH_ARMS) and all(isinstance(g, float) for g in gaps.values())
    both = result["arms"]["both"]["final_money"]
    for arm, gap in gaps.items():
        assert gap == result["arms"][arm]["final_money"] / both - 1
    for row in result["arms"].values():
        assert {"unemployment", "annual_inflation", "credit", "max_abs_identity_gap"} <= set(row)
