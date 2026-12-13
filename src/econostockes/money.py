"""Money, bank credit and price settings, and the pure rules that act on them.

`MoneyConfig` holds every switch of stage 3. With the defaults the bank, the price response and
issuance are off and the economy is the one it was before: nothing new is drawn or run. The
functions below are pure: they take numbers and return numbers, and keep money in whole coins.
Interest is kept in integer milli-coins, rates in monthly parts per 10**9.
"""

import math
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache

import numpy as np

BANK_OWNERS = ("households", "treasury")
RATE_RULES = ("fixed", "taylor")
ISSUANCE_TARGETS = ("everyone", "treasury", "employers")
NEW_FIRM_WAGE_INDEX = ("mean", "one")
BANK_FAILURES = ("recapitalise", "bankrupt")
INVESTOR_WINDOW_MONTHS = 12
INVESTOR_BUFFER_MONTHS = 3
_FRACTION_MAX_DENOMINATOR = 10**9

_PPB = 10**9


@lru_cache(maxsize=256)
def _exact_fraction(rate: float) -> Fraction:
    """A rate as an exact fraction, so that 0.3 * 50 is 15 and not 15.000000000000002."""
    return Fraction(rate).limit_denominator(_FRACTION_MAX_DENOMINATOR)


def _is_number(value: object) -> bool:
    return not isinstance(value, bool) and isinstance(
        value, (int, float, np.integer, np.floating)
    )


def _is_whole(value: object) -> bool:
    return not isinstance(value, (bool, np.bool_)) and isinstance(value, (int, np.integer))


def _require_range(name: str, value: object, lo: float, hi: float, lo_open: bool = False) -> None:
    """`value` must be a number in [lo, hi], or (lo, hi] when `lo_open`; NaN fails."""
    if not _is_number(value):
        raise ValueError(f"{name} must be a number, got {value!r}")
    inside = (lo < value <= hi) if lo_open else (lo <= value <= hi)  # False for NaN
    if not inside:
        bracket = "(" if lo_open else "["
        raise ValueError(f"{name} must be in {bracket}{lo}, {hi}], got {value}")


def _require_open_range(name: str, value: object, lo: float, hi: float) -> None:
    if not _is_number(value) or not (lo < value < hi):
        raise ValueError(f"{name} must be in ({lo}, {hi}), got {value!r}")


def _require_finite_min(name: str, value: object, lo: float, lo_open: bool = False) -> None:
    """A finite number >= lo (> lo when `lo_open`)."""
    if not _is_number(value) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    if value < lo or (lo_open and value == lo):
        raise ValueError(f"{name} must be {'>' if lo_open else '>='} {lo}, got {value}")


def _require_whole(name: str, value: object, minimum: int) -> None:
    if not _is_whole(value):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")


def _require_bool(name: str, value: object) -> None:
    if not isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{name} must be a bool, got {value!r}")


def _require_choice(name: str, value: object, choices: tuple[str, ...]) -> None:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{name} must be one of {choices}, got {value!r}")


@dataclass(frozen=True)
class MoneyConfig:
    """The bank, the price response, wage resets, the policy rate and issuance.

    Invalid values raise ValueError naming the field. "Off" means `bank_enabled` False,
    `price_response_enabled` False, `issuance_rate` 0 and `issuance_path` None; the other
    fields are then inert.
    """

    bank_enabled: bool = False
    price_response_enabled: bool = False
    firm_credit_enabled: bool = True
    hh_credit_enabled: bool = True
    capital_ratio_min: float = 0.08
    capital_fragility: float = 1.0
    bank_equity_init: float = 0.03
    bank_payout: float = 0.6
    bank_owner: str = "households"
    firm_credit_cap: float = 1.5
    firm_loan_term: int = 1
    firm_amortisation_months: int = 12
    firm_pd_target: float = 0.004
    firm_risk_aversion: float = 3.92
    firm_spread: float = 0.02
    firm_risk_premium: bool = True
    legal_cost: float = 0.10
    hh_borrow_trigger: float = 1.0
    hh_borrow_target: float = 2.0
    hh_debt_cap: float = 3.0
    hh_dsti_cap: float = 0.40
    hh_loan_term: int = 24
    hh_spread: float = 0.10
    hh_chargeoff_months: int = 3
    hh_credit_ban: int = 60
    price_index_months: int = 3
    wage_reset_months: int = 12
    wage_indexation: float = 0.6
    wage_catchup: float = 0.4
    wage_slack_beta: float = 0.3
    u_star: float = 0.25
    wage_floor: bool = True
    new_firm_wage_index: str = "mean"
    index_thresholds: bool = True
    policy_rate_rule: str = "taylor"
    policy_rate: float = 0.02
    inflation_target: float = 0.02
    taylor_gamma_pi: float = 1.1
    taylor_gamma_u: float = 1.1
    rate_smoothing: float = 0.9
    issuance_rate: float = 0.0
    issuance_target: str = "everyone"
    issuance_path: tuple[int, ...] | None = None
    hh_reserve_instalments: bool = False
    smooth_underwriting: bool = False
    hh_smoothing_trigger: bool = False
    self_employed_underwriting: bool = False
    cash_interest_income: bool = False
    payout_above_target: bool = False
    bank_failure: str = "recapitalise"
    underwriting_months: int = 12
    capital_target_ratio: float = 0.18
    invest_share: float = 0.2

    def __post_init__(self) -> None:
        for name in ("bank_enabled", "price_response_enabled", "firm_credit_enabled",
                     "hh_credit_enabled", "firm_risk_premium", "wage_floor", "index_thresholds",
                     "hh_reserve_instalments", "smooth_underwriting", "hh_smoothing_trigger",
                     "cash_interest_income", "payout_above_target",
                     "self_employed_underwriting"):
            _require_bool(name, getattr(self, name))
        if self.self_employed_underwriting and not (
                self.hh_credit_enabled
                and (self.smooth_underwriting or self.hh_smoothing_trigger)):
            raise ValueError("self_employed_underwriting needs hh_credit_enabled and one of "
                             "smooth_underwriting, hh_smoothing_trigger")
        _require_range("capital_ratio_min", self.capital_ratio_min, 0.0, 1.0, lo_open=True)
        _require_finite_min("capital_fragility", self.capital_fragility, 0.0)
        for name in ("bank_equity_init", "bank_payout", "firm_spread", "legal_cost",
                     "hh_dsti_cap", "hh_spread", "wage_indexation", "wage_catchup", "u_star",
                     "policy_rate", "inflation_target", "rate_smoothing", "issuance_rate"):
            _require_range(name, getattr(self, name), 0.0, 1.0)
        _require_choice("bank_owner", self.bank_owner, BANK_OWNERS)
        _require_finite_min("firm_credit_cap", self.firm_credit_cap, 0.0, lo_open=True)
        _require_whole("firm_loan_term", self.firm_loan_term, 1)
        _require_whole("firm_amortisation_months", self.firm_amortisation_months, 1)
        _require_open_range("firm_pd_target", self.firm_pd_target, 0.0, 0.5)
        for name in ("firm_risk_aversion", "hh_borrow_trigger", "hh_borrow_target",
                     "hh_debt_cap", "wage_slack_beta", "taylor_gamma_pi", "taylor_gamma_u"):
            _require_finite_min(name, getattr(self, name), 0.0)
        _require_whole("hh_loan_term", self.hh_loan_term, 1)
        _require_whole("hh_chargeoff_months", self.hh_chargeoff_months, 1)
        _require_whole("hh_credit_ban", self.hh_credit_ban, 0)
        _require_whole("price_index_months", self.price_index_months, 1)
        _require_whole("wage_reset_months", self.wage_reset_months, 1)
        _require_choice("new_firm_wage_index", self.new_firm_wage_index, NEW_FIRM_WAGE_INDEX)
        _require_choice("policy_rate_rule", self.policy_rate_rule, RATE_RULES)
        _require_choice("issuance_target", self.issuance_target, ISSUANCE_TARGETS)
        _require_choice("bank_failure", self.bank_failure, BANK_FAILURES)
        _require_whole("underwriting_months", self.underwriting_months, 1)
        _require_range("capital_target_ratio", self.capital_target_ratio, 0.0, 1.0, lo_open=True)
        if self.capital_target_ratio < self.capital_ratio_min:
            raise ValueError(
                f"capital_target_ratio ({self.capital_target_ratio}) must be >= "
                f"capital_ratio_min ({self.capital_ratio_min})"
            )
        _require_range("invest_share", self.invest_share, 0.0, 1.0)
        if self.bank_failure == "bankrupt" and self.bank_owner == "treasury":
            raise ValueError("bank_failure 'bankrupt' needs bank_owner 'households'")
        if self.issuance_path is not None:
            path = self.issuance_path
            if not isinstance(path, tuple) or not all(_is_whole(x) for x in path):
                raise ValueError(f"issuance_path must be a tuple of whole numbers, got {path!r}")
            object.__setattr__(self, "issuance_path", tuple(int(x) for x in path))
            if self.issuance_rate > 0:
                raise ValueError("issuance_path and issuance_rate > 0 cannot both be set")

    @property
    def is_default(self) -> bool:
        """True when the bank, the price response and issuance are all off."""
        return not (
            self.bank_enabled
            or self.price_response_enabled
            or self.issuance_rate > 0
            or self.issuance_path is not None
        )

    @property
    def credit_on(self) -> bool:
        return self.bank_enabled and (self.firm_credit_enabled or self.hh_credit_enabled)


def monthly_rate_ppb(annual: float) -> int:
    """Monthly rate in parts per 10**9: annual / 12."""
    return round(annual * _PPB / 12)


def accrue_interest(principal: int, rate_ppb: int, milli: int) -> tuple[int, int]:
    """One month of interest: (whole coins charged, milli-coins left over)."""
    return divmod(milli + principal * rate_ppb // 1_000_000, 1000)


@lru_cache(maxsize=256)
def _annuity_factor(rate_ppb: int, term: int) -> Fraction:
    """Exact annuity factor r / (1 - (1 + r)^-term) for positive `rate_ppb`."""
    r = Fraction(rate_ppb, _PPB)
    return r / (1 - (1 + r) ** -term)


def annuity_instalment(principal: int, rate_ppb: int, term: int) -> int:
    """Smallest whole instalment that repays `principal` in `term` months (rounded up)."""
    if principal <= 0:
        return 0
    if rate_ppb == 0:
        return -(-principal // term)
    return math.ceil(principal * _annuity_factor(rate_ppb, term))


def max_principal(budget: int, rate_ppb: int, term: int, cap: int | None = None) -> int:
    """Largest whole principal whose instalment is at most `budget`; with `cap` (>= 0), the
    least of that and `cap` (exact closed-form inverse of `annuity_instalment`)."""
    if budget <= 0 or (cap is not None and cap <= 0):
        return 0
    if rate_ppb == 0:
        best = budget * term
    else:
        f = _annuity_factor(rate_ppb, term)
        best = (budget * f.denominator) // f.numerator
    return min(best, cap) if cap is not None else best


def default_probability(cash_flow: float, debt_service: float, risk_aversion: float) -> float:
    """Caiani's chance of default: 1 / (1 + exp((cash_flow - risk_aversion * ds) / ds))."""
    if debt_service <= 0:
        return 0.0
    x = (cash_flow - risk_aversion * debt_service) / debt_service
    if x > 700.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(x))


def line_limit(cash_flow: int, sales: int, rate_ppb: int, config: MoneyConfig) -> int:
    """Credit line: the sales cap, or the largest line that passes the cash-flow test."""
    if cash_flow <= 0 or sales <= 0:
        return 0
    cap = math.floor(config.firm_credit_cap * sales)
    p = config.firm_pd_target
    scale = config.firm_risk_aversion + math.log((1 - p) / p)
    service = 1 / config.firm_amortisation_months + rate_ppb / _PPB
    return max(min(cap, math.floor(cash_flow / (scale * service))), 0)


def risk_premium(pd: float) -> float:
    """Annual premium for a chance of default `pd`, with no collateral: 12 pd / (1 - pd)."""
    return 12 * pd / (1 - pd)


def lending_room(equity: int, loans: int, bad_share: float, config: MoneyConfig) -> int:
    """How much more the bank may lend under its capital floor and fragility cap."""
    if equity <= 0:
        return 0
    limit = math.floor(
        equity / (config.capital_ratio_min * (1 + config.capital_fragility * bad_share))
    )
    return max(limit - loans, 0)


def taylor_rate(last: float, inflation: float, unemployment: float, config: MoneyConfig) -> float:
    """Smoothed Taylor rule with a floor of zero."""
    target = (
        config.policy_rate
        + config.taylor_gamma_pi * (inflation - config.inflation_target)
        - config.taylor_gamma_u * (unemployment - config.u_star)
    )
    rho = config.rate_smoothing
    return max(0.0, rho * last + (1 - rho) * target)


def wage_reset_growth(
    inflation_since_reset: float, shortfall: float, unemployment: float, config: MoneyConfig
) -> float:
    """Growth of a wage at its reset: indexation, catch-up, less slack."""
    slack = config.wage_slack_beta * (unemployment - config.u_star)
    return (
        config.wage_indexation * inflation_since_reset
        + config.wage_catchup * max(shortfall, 0.0)
        - slack * config.wage_reset_months / 12
    )


def investors_buy(profit_12: int, equity_start: int, inflation_12: float) -> bool:
    """Spec 4.7: households buy new bank shares only if the bank's return on equity over the
    last 12 months, `profit_12 / equity_start`, beats holding money, `-inflation_12`. Multiplied
    out, so there is no division: at `equity_start <= 0` any positive profit beats it. False
    when the inflation is not known (NaN)."""
    if math.isnan(inflation_12):
        return False
    if equity_start <= 0:
        return profit_12 > 0
    return profit_12 > -inflation_12 * equity_start


def price_level(price: np.ndarray, goods_sold: np.ndarray) -> float:
    """Spending-weighted mean of node prices, sum p^2 g / sum p g; NaN with no priced node.

    It equals coins per unit sold (`coins_per_unit`, sum p g / sum g) times one plus the squared
    relative spread of node prices weighted by units (their variance over the squared mean), so
    it rises when prices spread although no unit costs more. It is the model's index by ruling
    (the money plan; ruling T4). The outside review of 2026-12-09 (finding 3.2) argued for coins
    per unit; the experiments report it beside the mean price as `mean_unit_price`."""
    priced = ~np.isnan(price)
    spending = price[priced] * goods_sold[priced]
    total = float(spending.sum())
    if not priced.any() or total <= 0:
        return float("nan")
    return float((price[priced] * spending).sum() / total)


def coins_per_unit(price: np.ndarray, goods_sold: np.ndarray) -> float:
    """Coins paid per unit sold, sum p g / sum g over the priced nodes: the mean price weighted
    by units. NaN with no priced node or no unit sold."""
    priced = ~np.isnan(price)
    units = float(goods_sold[priced].sum())
    if not priced.any() or units <= 0:
        return float("nan")
    return float((price[priced] * goods_sold[priced]).sum() / units)
