"""Policy settings and the pure functions that compute taxes and welfare shares.

All amounts are whole coins and every tax is rounded down. Nothing here touches an economy.
"""

import functools
from fractions import Fraction
from dataclasses import dataclass

import numpy as np

# Tax kinds, the first index of `MonthRecord.taxes`.
WAGE_TAX = 0
PROFIT_TAX = 1
WEALTH_TAX = 2
ESTATE_TAX = 3
N_TAXES = 4

_RATE_MAX_DENOMINATOR = 10**9
WELFARE_TARGETS = ("all", "unemployed")


def _require_rate(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise ValueError(f"{name} must be a number in [0, 1], got {value!r}")
    if not 0.0 <= value <= 1.0:  # False for NaN
        raise ValueError(f"{name} must be in [0, 1], got {value}")


def _require_whole(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 0:
        raise ValueError(f"{name} must be a non-negative whole number, got {value!r}")


@dataclass(frozen=True)
class PolicyConfig:
    """Policy levers; the defaults switch every one off. Invalid values raise ValueError."""

    income_tax_rate: float = 0.0
    income_tax_high_rate: float | None = None
    income_tax_threshold: int | None = None
    wealth_tax_rate: float = 0.0
    wealth_tax_exemption: int = 0
    welfare_target: str = "all"
    death_rate: float = 0.0
    estate_tax_rate: float = 0.0
    # Public finance (the welfare plan): real institutions in place of the pooled payout.
    public_finance: bool = False
    ui_replacement: float = 0.5
    ui_months: int = 6
    assist_share: float = 0.3
    assist_asset_test: int = 3
    public_wage_share: float = 0.5
    # Amendment 1: the share of the treasury above the reserve the budget releases each month
    budget_release: float = 1 / 36

    def __post_init__(self) -> None:
        _require_rate("income_tax_rate", self.income_tax_rate)
        _require_rate("wealth_tax_rate", self.wealth_tax_rate)
        _require_rate("death_rate", self.death_rate)
        _require_rate("estate_tax_rate", self.estate_tax_rate)
        if self.income_tax_high_rate is not None:
            _require_rate("income_tax_high_rate", self.income_tax_high_rate)
            if self.income_tax_threshold is None:
                raise ValueError(
                    "income_tax_threshold is required when income_tax_high_rate is given"
                )
        if self.income_tax_threshold is not None:
            _require_whole("income_tax_threshold", self.income_tax_threshold)
            if self.income_tax_high_rate is None:
                raise ValueError(
                    "income_tax_high_rate is required when income_tax_threshold is given"
                )
        _require_whole("wealth_tax_exemption", self.wealth_tax_exemption)
        _require_rate("ui_replacement", self.ui_replacement)
        _require_rate("assist_share", self.assist_share)
        _require_rate("public_wage_share", self.public_wage_share)
        _require_rate("budget_release", self.budget_release)
        _require_whole("ui_months", self.ui_months)
        _require_whole("assist_asset_test", self.assist_asset_test)
        if self.welfare_target not in WELFARE_TARGETS:
            raise ValueError(
                f"welfare_target must be one of {WELFARE_TARGETS}, got {self.welfare_target!r}"
            )
        if not isinstance(self.public_finance, bool):
            raise ValueError(f"public_finance must be a bool, got {self.public_finance!r}")
        if self.public_finance and self.welfare_target != "unemployed":
            raise ValueError('public_finance requires welfare_target == "unemployed"')

    @property
    def income_tax_on(self) -> bool:
        """True when either income tax band has a positive rate."""
        return self.income_tax_rate > 0 or (self.income_tax_high_rate or 0) > 0

    @property
    def is_active(self) -> bool:
        return (
            self.income_tax_on
            or self.wealth_tax_rate > 0
            or self.death_rate > 0
            or self.estate_tax_rate > 0
            or self.public_finance
        )


MIXED_ECONOMY_POLICY = PolicyConfig(income_tax_rate=0.3, welfare_target="unemployed")


@functools.lru_cache(maxsize=4096)
def _exact(rate: float) -> Fraction:
    """The rate as an exact fraction, so that 0.29 * 100 is 29 and not 28.999... Remembered
    per rate: a run asks for the same few rates at every tax."""
    return Fraction(rate).limit_denominator(_RATE_MAX_DENOMINATOR)


def income_tax(amount: int, policy: PolicyConfig) -> int:
    """Tax on one income of `amount` coins: flat, or two bands around the threshold."""
    if amount <= 0:
        return 0
    low = _exact(policy.income_tax_rate)
    if policy.income_tax_threshold is None:
        return low.numerator * int(amount) // low.denominator
    t = policy.income_tax_threshold
    high = _exact(policy.income_tax_high_rate)
    # Both bands over the common denominator, then one floor.
    return (
        low.numerator * high.denominator * min(int(amount), t)
        + high.numerator * low.denominator * max(int(amount) - t, 0)
    ) // (low.denominator * high.denominator)


def wealth_tax(money: np.ndarray, policy: PolicyConfig) -> np.ndarray:
    """Per-agent wealth tax: the rate on money above the exemption."""
    rate = _exact(policy.wealth_tax_rate)
    excess = np.maximum(money - policy.wealth_tax_exemption, 0).astype(np.int64)
    # numerator <= 10**9, so the product stays below 2**63 while excess < 9.2e9 coins;
    # money here is far below that (total money is under 2**62 / 2**20).
    if excess.size and int(excess.max()) * rate.numerator >= 2**63:
        raise ValueError("wealth too large for exact wealth tax in int64")
    return excess * rate.numerator // rate.denominator


def estate_tax(money: int, policy: PolicyConfig) -> int:
    """Tax on the money left by a dead agent."""
    rate = _exact(policy.estate_tax_rate)
    return rate.numerator * int(money) // rate.denominator


def welfare_share(treasury: int, n_eligible: int) -> tuple[int, int]:
    """Split the treasury equally: (coins per head, coins left over)."""
    if n_eligible == 0:
        return 0, treasury
    return divmod(treasury, n_eligible)
