import pytest
from econostockes.system import (SystemConfig, SYSTEMS, CAPITALIST, COOPERATIVE, STATE, NO_FIRM,
                                 output_units)
from econostockes.policy import MIXED_ECONOMY_POLICY

def test_default_is_today():
    s = SystemConfig()
    assert s.is_default and s.firm_type_weights == (1.0, 0.0, 0.0)
    assert not SystemConfig(hire_rule="marginal_revenue").is_default
    assert not SystemConfig(scale_exponent=1.1).is_default
    assert SystemConfig(bailout_prob=0.1).is_default     # acts only on state firms
    assert s.state_reserve_share == 0.05 and s.coop_quit_rate == 0.04
    assert SystemConfig(state_reserve_share=0.0, coop_quit_rate=1.0).is_default
    assert SystemConfig(state_reserve_share=1.0, coop_quit_rate=0.5).all_capitalist

def test_presets():
    assert set(SYSTEMS) == {"capitalism", "cooperative", "state", "mixed"}
    assert SYSTEMS["capitalism"] == SystemConfig()
    assert SYSTEMS["cooperative"].firm_type_weights == (0.0, 1.0, 0.0)
    assert SYSTEMS["state"].firm_type_weights == (0.0, 0.0, 1.0)
    assert SYSTEMS["mixed"].firm_type_weights == (0.9984, 0.0, 0.0016)
    assert MIXED_ECONOMY_POLICY.income_tax_rate == 0.3
    assert MIXED_ECONOMY_POLICY.welfare_target == "unemployed"
    assert (NO_FIRM, CAPITALIST, COOPERATIVE, STATE) == (-1, 0, 1, 2)

def test_output_units():
    assert output_units(0, 1.2, 1.0) == 0
    assert output_units(1, 1.2, 1.0) == pytest.approx(1.0)
    assert output_units(10, 1.0, 0.8) == pytest.approx(8.0)
    assert output_units(4, 1.5, 1.0) == pytest.approx(8.0)

@pytest.mark.parametrize("kwargs,name", [
    (dict(firm_type_weights=(0.5, 0.4, 0.0)), "firm_type_weights"),
    (dict(firm_type_weights=(1.2, -0.2, 0.0)), "firm_type_weights"),
    (dict(firm_type_weights=(float("nan"), 0.5, 0.5)), "firm_type_weights"),
    (dict(state_payout_rate=1.5), "state_payout_rate"),
    (dict(coop_retention_rate=-0.1), "coop_retention_rate"),
    (dict(hire_rule="greedy"), "hire_rule"),
    (dict(coop_admission="vote"), "coop_admission"),
    (dict(state_wage_premium=float("nan")), "state_wage_premium"),
    (dict(excess_employment=2.0), "excess_employment"),
    (dict(bailout_prob=-0.5), "bailout_prob"),
    (dict(coop_exit_patience=0), "coop_exit_patience"),
    (dict(coop_income_floor=1.5), "coop_income_floor"),
    (dict(scale_exponent=3.0), "scale_exponent"),
    (dict(state_productivity=0.0), "state_productivity"),
    (dict(coop_productivity=float("nan")), "coop_productivity"),
    (dict(state_reserve_share=-0.1), "state_reserve_share"),
    (dict(state_reserve_share=1.5), "state_reserve_share"),
    (dict(state_reserve_share=float("nan")), "state_reserve_share"),
    (dict(coop_quit_rate=1.5), "coop_quit_rate"),
    (dict(coop_quit_rate=float("nan")), "coop_quit_rate"),
    (dict(coop_quit_rate="0.1"), "coop_quit_rate"),
])
def test_bad_system_raises(kwargs, name):
    with pytest.raises(ValueError, match=name):
        SystemConfig(**kwargs)