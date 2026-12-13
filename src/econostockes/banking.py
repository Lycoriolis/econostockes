"""Several banks: the settings of the banking layers (stage 3, plan A).

`BankingConfig` holds every switch. With the defaults there is one bank and every switch is off,
so the economy is the one it was before: nothing new is drawn or run. Invalid values raise
ValueError naming the field, NaN included.

Sources of the defaults: `rate_sensitivity` is Egan et al.'s elasticity in the logit at r = 0.5%,
s = 0.1, 0.56 / (0.005 * 0.9); `risk_penalty` is 0.12 / (0.01 * 0.9); `dgs_premium_rate` is 0.8%
over the DGSD's 10 years (all derived); `deposit_rate_step` is a modelling choice.
"""

from dataclasses import dataclass

from econostockes.money import (
    _require_bool,
    _require_choice,
    _require_finite_min,
    _require_range,
    _require_whole,
)

BANK_FOOTPRINTS = ("national", "mixed")
BAIL_IN_RULES = ("all_holders", "own_creditors")
BAIL_IN_AMOUNTS = ("loss", "recapitalise")
DGS_PREMIUM_BASES = ("risk", "flat")
# The deposit cover in coins per account, in month-12 prices: the rounded mean over seeds 100-104
# of the 99th percentile of agents' money at month 60 of rung 7 with one bank, deflated to
# month 12 (`experiments.money.bank_calibration cover`; the config indexes it each January).
DEPOSIT_COVER_COINS = 462
CALIBRATED_SWITCH_COST = 2.96  # experiments/money/bank_calibration.py switch, seeds 100-104 (4b-a)
REVIEW_TRIGGERS = ("credit_refused", "moved", "resolution", "dividend_cut")

_BOOLS = (
    "treasury_at_cb", "dgs_enabled", "clearing_enabled", "bank_choice_enabled",
    "second_lender", "main_bank_pricing", "deposit_rates",
)


@dataclass(frozen=True)
class BankingConfig:
    """Layer 0 (n_banks ... dgs), layer 1 (clearing, facility), layer 2 (choice, lenders, rates)."""

    # Layer 0
    n_banks: int = 1
    bank_footprints: str = "national"
    n_national_banks: int = 2
    treasury_at_cb: bool = False
    bail_in_rule: str = "all_holders"
    # "recapitalise" here is the private bail-in amount (loss plus the capital target); it needs
    # MoneyConfig.bank_failure="bankrupt" and is not bank_failure's own "recapitalise", the
    # public recapitalisation.
    bail_in_amount: str = "loss"
    dgs_enabled: bool = False
    deposit_cover: int | None = DEPOSIT_COVER_COINS
    dgs_target: float = 0.008
    dgs_premium_rate: float = 0.0008  # per year
    dgs_premium_basis: str = "risk"
    # Layer 1
    clearing_enabled: bool = False
    slf_spread: float = 0.0025
    slf_haircut_loans: float = 0.3
    # Layer 2
    bank_choice_enabled: bool = False
    hh_review_hazard: float = 0.024
    firm_review_hazard: float = 0.024
    review_triggers: tuple[str, ...] = REVIEW_TRIGGERS
    bank_search_set: int = 3
    switch_cost: float | None = CALIBRATED_SWITCH_COST
    rate_sensitivity: float = 124.0
    risk_penalty: float = 13.3
    second_lender: bool = False
    large_exposure_cap: float | None = None
    main_bank_pricing: bool = False
    deposit_rates: bool = False
    deposit_rate_init: float = 0.25
    deposit_rate_step: float = 0.0005  # per year

    def __post_init__(self) -> None:
        for name in _BOOLS:
            _require_bool(name, getattr(self, name))
        _require_whole("n_banks", self.n_banks, 1)
        _require_whole("n_national_banks", self.n_national_banks, 0)
        _require_choice("bank_footprints", self.bank_footprints, BANK_FOOTPRINTS)
        _require_choice("bail_in_rule", self.bail_in_rule, BAIL_IN_RULES)
        _require_choice("bail_in_amount", self.bail_in_amount, BAIL_IN_AMOUNTS)
        _require_choice("dgs_premium_basis", self.dgs_premium_basis, DGS_PREMIUM_BASES)
        if self.deposit_cover is not None:
            _require_whole("deposit_cover", self.deposit_cover, 0)
        _require_range("dgs_target", self.dgs_target, 0.0, 1.0, lo_open=True)
        for name in ("dgs_premium_rate", "slf_spread", "slf_haircut_loans", "hh_review_hazard",
                     "firm_review_hazard", "deposit_rate_init"):
            _require_range(name, getattr(self, name), 0.0, 1.0)
        triggers = self.review_triggers
        if (not isinstance(triggers, tuple)
                or not all(isinstance(t, str) and t in REVIEW_TRIGGERS for t in triggers)):
            raise ValueError(
                f"review_triggers must be a tuple drawn from {REVIEW_TRIGGERS}, got {triggers!r}"
            )
        _require_whole("bank_search_set", self.bank_search_set, 1)
        if self.switch_cost is not None:
            _require_finite_min("switch_cost", self.switch_cost, 0.0)
        for name in ("rate_sensitivity", "risk_penalty", "deposit_rate_step"):
            _require_finite_min(name, getattr(self, name), 0.0)
        if self.large_exposure_cap is not None:
            _require_range("large_exposure_cap", self.large_exposure_cap, 0.0, 1.0, lo_open=True)
        # Cross-field rules
        if self.n_banks > 1:
            if not self.treasury_at_cb:
                raise ValueError("n_banks > 1 needs treasury_at_cb")
            if self.bail_in_rule != "own_creditors":
                raise ValueError("n_banks > 1 needs bail_in_rule='own_creditors'")
        if self.bank_footprints == "mixed" and self.n_national_banks > self.n_banks:
            raise ValueError(
                f"n_national_banks ({self.n_national_banks}) must be <= n_banks ({self.n_banks})"
            )
        if self.bank_choice_enabled and self.switch_cost is None:
            raise ValueError("bank_choice_enabled needs switch_cost")
        if self.dgs_enabled and self.deposit_cover is None:
            raise ValueError("dgs_enabled needs deposit_cover")

    @property
    def is_default(self) -> bool:
        """True when there is one bank and every switch is off."""
        return not (
            self.n_banks > 1
            or any(getattr(self, name) for name in _BOOLS)
            or self.bail_in_rule != "all_holders"
            or self.bail_in_amount != "loss"
            or self.bank_footprints != "national"
            or self.large_exposure_cap is not None
        )
