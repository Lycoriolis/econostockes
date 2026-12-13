"""Economic system settings: which kinds of firm exist and how each kind behaves.

A firm is its head (an agent with staff) and the head's staff. Every firm has a type:
capitalist (Wright's firm), a worker cooperative or state-owned. When an agent founds a firm,
its type is drawn from `SystemConfig.firm_type_weights`. The defaults are today's economy: every
firm is capitalist and nothing else changes, so a default system draws no extra random number.
"""

import math
from dataclasses import dataclass

import numpy as np

# Firm types, the values of `Economy.firm_type` and `MonthRecord.firm_type`.
NO_FIRM = -1
CAPITALIST = 0
COOPERATIVE = 1
STATE = 2
# The public employer (public finance task 3): one per node under `policy.public_finance`, an
# agent head paid from the treasury. Never founded by agents, so it is outside
# `firm_type_weights` and `_founding_type` never returns it.
PUBLIC = 3

HIRE_RULES = ("cash", "marginal_revenue")
COOP_ADMISSIONS = ("open", "ward")
_WEIGHT_TOLERANCE = 1e-9


def _is_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(
        value, (int, float, np.integer, np.floating)
    )


def _require_range(name: str, value: object, lo: float, hi: float, lo_open: bool = False) -> None:
    """`value` must be a number in [lo, hi], or (lo, hi] when `lo_open`; NaN fails."""
    if not _is_number(value):
        raise ValueError(f"{name} must be a number, got {value!r}")
    inside = (lo < value <= hi) if lo_open else (lo <= value <= hi)  # False for NaN
    if not inside:
        bracket = "(" if lo_open else "["
        raise ValueError(f"{name} must be in {bracket}{lo}, {hi}], got {value}")


@dataclass(frozen=True)
class SystemConfig:
    """The firm types in an economy and their rules. Invalid values raise ValueError.

    `firm_type_weights` are the chances that a new firm is capitalist, cooperative or state.
    The other fields act only on cooperatives and state firms, except `hire_rule` and
    `scale_exponent`, which act on every firm.
    """

    firm_type_weights: tuple[float, float, float] = (1.0, 0.0, 0.0)
    state_payout_rate: float = 0.8
    coop_retention_rate: float = 0.2
    hire_rule: str = "cash"
    coop_admission: str = "open"
    state_wage_premium: float = 0.10
    excess_employment: float = 0.2
    bailout_prob: float = 0.95
    coop_exit_patience: int = 6
    coop_income_floor: float = 0.5
    scale_exponent: float = 1.0
    state_productivity: float = 0.8
    coop_productivity: float = 1.0
    state_reserve_share: float = 0.05
    coop_quit_rate: float = 0.04

    def __post_init__(self) -> None:
        weights = self.firm_type_weights
        try:
            weights = tuple(weights)
        except TypeError:
            raise ValueError(f"firm_type_weights must be three numbers, got {weights!r}") from None
        if len(weights) != 3 or not all(_is_number(w) for w in weights):
            raise ValueError(f"firm_type_weights must be three numbers, got {weights!r}")
        if not all(math.isfinite(w) and w >= 0 for w in weights):
            raise ValueError(
                f"firm_type_weights must be finite and non-negative, got {weights!r}"
            )
        if abs(sum(weights) - 1.0) > _WEIGHT_TOLERANCE:
            raise ValueError(f"firm_type_weights must sum to 1, got {weights!r}")
        object.__setattr__(self, "firm_type_weights", tuple(float(w) for w in weights))
        _require_range("state_payout_rate", self.state_payout_rate, 0.0, 1.0)
        _require_range("coop_retention_rate", self.coop_retention_rate, 0.0, 1.0)
        if self.hire_rule not in HIRE_RULES:
            raise ValueError(f"hire_rule must be one of {HIRE_RULES}, got {self.hire_rule!r}")
        if self.coop_admission not in COOP_ADMISSIONS:
            raise ValueError(
                f"coop_admission must be one of {COOP_ADMISSIONS}, got {self.coop_admission!r}"
            )
        _require_range("state_wage_premium", self.state_wage_premium, 0.0, 1.0)
        _require_range("excess_employment", self.excess_employment, 0.0, 1.0)
        _require_range("bailout_prob", self.bailout_prob, 0.0, 1.0)
        patience = self.coop_exit_patience
        if (isinstance(patience, bool) or not isinstance(patience, (int, np.integer))
                or patience < 1):
            raise ValueError(f"coop_exit_patience must be a whole number >= 1, got {patience!r}")
        _require_range("coop_income_floor", self.coop_income_floor, 0.0, 1.0)
        _require_range("scale_exponent", self.scale_exponent, 0.5, 2.0)
        _require_range("state_productivity", self.state_productivity, 0.0, 2.0, lo_open=True)
        _require_range("coop_productivity", self.coop_productivity, 0.0, 2.0, lo_open=True)
        _require_range("state_reserve_share", self.state_reserve_share, 0.0, 1.0)
        _require_range("coop_quit_rate", self.coop_quit_rate, 0.0, 1.0)

    @property
    def all_capitalist(self) -> bool:
        """True when every new firm is capitalist (no founding draw is needed)."""
        return self.firm_type_weights == (1.0, 0.0, 0.0)

    @property
    def is_default(self) -> bool:
        """True when the system is today's economy: capitalist firms, cash hiring, linear output."""
        return self.all_capitalist and self.hire_rule == "cash" and self.scale_exponent == 1.0


SYSTEMS: dict[str, SystemConfig] = {
    "capitalism": SystemConfig(),
    "cooperative": SystemConfig(firm_type_weights=(0.0, 1.0, 0.0)),
    "state": SystemConfig(firm_type_weights=(0.0, 0.0, 1.0)),
    # State weight calibrated by experiments/economy/calibrate_mixed.py, results/calibrate_mixed.json
    # (2026-11-17; target 5% of employment, seeds 0-4, 2000 agents, 20 years, 5 discarded): the
    # stored run's closest evaluation, weight 0.001581, gave 4.81% +- 1.80% (sd over seeds). The
    # weight is rounded to 4 decimals; a re-run at 0.0016 gave 3.82% +- 1.53%. The share is
    # noisy in the weight (individual runs shift by about 1 point for tiny changes).
    "mixed": SystemConfig(firm_type_weights=(0.9984, 0.0, 0.0016)),
}


def output_units(n: int, scale_exponent: float, productivity: float) -> float:
    """Output of a firm of `n` producers: productivity * n ** scale_exponent, 0 when n is 0."""
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    if n == 0:
        return 0.0
    return productivity * n**scale_exponent
