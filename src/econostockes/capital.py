"""Capital (plan A, design steps 0-2): the settings of firm measurement, the exit rule and
installed capital.

`CapitalConfig` holds every switch. With the defaults every switch is off, so the economy is the
one it was before: nothing new is drawn or run. `record_firms` only adds `record.CapitalRecord`
to each month's record and never changes the dynamics. Invalid values raise ValueError naming the
field, NaN included.

Defaults are the tables of "Capital and credit demand for the ABM" (docs/reports/): `capital_bonus`
0.5, `capital_per_worker` 25, `depreciation` 0.0094 a month, `book_life` 106 months,
`investment_band` 0.2, `investment_window` 12, `max_capital_growth` 0.5, `cash_buffer_months` 3,
`fire_sale_haircut` 0.5, `firing_window` 12, `dormancy_max` 6, `exit_patience` 6,
`net_worth_floor` 0; `used_unsold_months` 12 (spec 4b-b). `capital_bonus` is validated in [0, 1],
since the output bonus is one Bernoulli extra unit (plan ruling S12).

`vintage_book` is the linear book value of one vintage of installed capital in integer
milli-coins (ruling N14). The investment rules (task 7; spec 4b-a, j) are pure too:
`capital_target` (K* from the staff window's sum and count, ruling S6), `capital_wanted` (the
band and the growth cap), `expected_unit_return` (the return gate, wear = `depreciation`,
ruling N4) and `allocate_units` (units bought by capital orders at clearing, largest
remainder).
"""

from dataclasses import dataclass

from econostockes.money import (
    _exact_fraction,
    _is_number,
    _is_whole,
    _require_bool,
    _require_choice,
    _require_finite_min,
    _require_range,
    _require_whole,
)

# "books" (survival plan A, layer 2) needs `survival.SurvivalConfig.firm_books`; its dormancy and
# windows apply as under "net_worth", its exit tests are the firm's books (survival task 10).
EXIT_RULES = ("last_worker", "net_worth", "books")
# Why a firm ended (`record.CapitalRecord.exits`): its last worker went (Wright's rule), a co-op
# dissolved, it defaulted, its owner's net worth fell below the floor, it closed voluntarily, or
# it stayed dormant longer than `dormancy_max`.
EXIT_CAUSES = ("last_worker", "dissolved", "default", "bankrupt", "voluntary", "dormant")
# Why a firm ended under `exit_rule="books"` (survival plan A, task 10): a posted wage or a loan
# payment it could not pay (distress), or a solvent closure after losses or dormancy. Kept apart
# from `EXIT_CAUSES` (survival preflight ruling B1); both appear in `CapitalRecord.exits`.
BOOK_EXIT_CAUSES = ("distress_wage", "distress_loan", "solvent_loss", "solvent_dormant")
# Why a firm ended under `learning_exit` (survival plan B, task 4): its owner's expected profit
# fell below its outside option plus the return on the firm's net liquidation value (a solvent
# closure). Kept apart from `BOOK_EXIT_CAUSES` (plan B preflight B2).
LEARNING_EXIT_CAUSES = ("outside_option",)

_BOOLS = ("record_firms", "monthly_production", "smooth_firing", "capital_enabled",
          "return_gate")
_SWITCHES = ("monthly_production", "smooth_firing", "capital_enabled")
_WHOLES = (("firing_window", 1), ("dormancy_max", 0), ("exit_patience", 1),
           ("capital_per_worker", 1), ("book_life", 1), ("investment_window", 1),
           ("cash_buffer_months", 0), ("used_unsold_months", 1))


def _require_unit_interval_open(name: str, value: object) -> None:
    """A number in [0, 1); NaN fails."""
    if not _is_number(value) or not (0 <= value < 1):
        raise ValueError(f"{name} must be in [0, 1), got {value!r}")


@dataclass(frozen=True)
class CapitalConfig:
    """Step 0 (`record_firms`), step 1 (`monthly_production`, `smooth_firing`, `exit_rule`),
    step 2 (`capital_enabled` and the capital parameters)."""

    # Step 0: firm measurement
    record_firms: bool = False
    # Step 1: the exit rule without capital
    monthly_production: bool = False
    smooth_firing: bool = False
    firing_window: int = 12
    exit_rule: str = "last_worker"
    dormancy_max: int = 6
    exit_patience: int = 6
    net_worth_floor: int = 0
    # Step 2: installed capital
    capital_enabled: bool = False
    capital_bonus: float = 0.5
    capital_per_worker: int = 25
    depreciation: float = 0.0094  # per month
    book_life: int = 106  # months
    investment_band: float = 0.2
    investment_window: int = 12
    max_capital_growth: float | None = 0.5
    return_gate: bool = True
    cash_buffer_months: int = 3
    fire_sale_haircut: float = 0.5
    used_unsold_months: int = 12

    def __post_init__(self) -> None:
        for name in _BOOLS:
            _require_bool(name, getattr(self, name))
        for name, minimum in _WHOLES:
            _require_whole(name, getattr(self, name), minimum)
        if not _is_whole(self.net_worth_floor):
            raise ValueError(
                f"net_worth_floor must be a whole number, got {self.net_worth_floor!r}"
            )
        _require_choice("exit_rule", self.exit_rule, EXIT_RULES)
        _require_range("capital_bonus", self.capital_bonus, 0.0, 1.0)
        _require_unit_interval_open("depreciation", self.depreciation)
        _require_unit_interval_open("investment_band", self.investment_band)
        if self.max_capital_growth is not None:
            _require_finite_min("max_capital_growth", self.max_capital_growth, 0.0, lo_open=True)
        _require_range("fire_sale_haircut", self.fire_sale_haircut, 0.0, 1.0)

    @property
    def is_default(self) -> bool:
        """True when every behavioural switch is off (`record_firms` only records)."""
        return not (any(getattr(self, name) for name in _SWITCHES)
                    or self.exit_rule != "last_worker")

    @property
    def records(self) -> bool:
        """True when the month records carry a `CapitalRecord`."""
        return self.record_firms or not self.is_default



def vintage_book(units: int, unit_cost_milli: int, age: int, book_life: int) -> int:
    """Book value in milli-coins of `units` installed units bought at `unit_cost_milli` each,
    `age` months after installation: units x cost x max(0, 1 - age / book_life), floored and
    computed in integers (ruling N14). An age below 0 counts as 0 (bought this month)."""
    remaining = max(0, book_life - max(age, 0))
    return units * unit_cost_milli * remaining // book_life


def capital_target(staff_sum: int, k: int, per_worker: int) -> int:
    """Target capital K* (spec 4b-j): `per_worker` units per worker of expected staff, the
    staff window's exact mean `staff_sum` / `k`, rounded up in integers (ruling S6); 0 with no
    month in the window (k = 0)."""
    if k <= 0:
        return 0
    return -(-per_worker * int(staff_sum) // int(k))


def capital_wanted(installed: int, pending: int, target: int, band: float,
                   max_growth: float | None) -> int:
    """Units a firm wants to order (spec "Investment", 4b-a): none unless installed + pending
    units fall strictly below (1 - `band`) x `target`; then `target` - installed - pending,
    cut to ceil(`max_growth` x installed) once the firm holds capital (installed > 0; no cap
    when `max_growth` is None). Exact in fractions, so 0.8 x 250 is 200."""
    band_f = _exact_fraction(band)
    have = int(installed) + int(pending)
    if have * band_f.denominator >= (band_f.denominator - band_f.numerator) * int(target):
        return 0
    wanted = int(target) - have
    if installed > 0 and max_growth is not None:
        growth = _exact_fraction(max_growth)
        wanted = min(wanted, -(-growth.numerator * int(installed) // growth.denominator))
    return wanted


def expected_unit_return(bonus: float, per_worker: int, share: float, wear: float) -> float:
    """The monthly expected return of one more unit of capital over its price (spec 4b-a):
    its output bonus `bonus` / `per_worker` units, valued at the last local price less the
    firm's own price impact (1 - `share`, its share of last month's goods sold there), less
    the expected physical wear `wear` (`depreciation`, the expected unit failures, not
    1 / book_life; ruling N4). The price cancels, since a unit costs one price."""
    return bonus * (1.0 - share) / per_worker - wear


def allocate_units(goods: int, spent: int, orders: dict[int, int]) -> dict[int, int]:
    """The units capital orders buy at a market with `goods` units on sale and `spent` coins of
    spending (orders included): floor(goods x sum of orders / spent) in all, each order first
    floor(goods x coins / spent), the rest by largest remainder, exact ties to the lower head
    (ruling N5). Pure; draws nothing."""
    if not orders:
        return {}
    if spent <= 0 or goods <= 0:
        return {head: 0 for head in orders}
    total = goods * sum(orders.values()) // spent
    units = {head: goods * coins // spent for head, coins in orders.items()}
    rest = total - sum(units.values())
    by_remainder = sorted(orders, key=lambda h: (-(goods * orders[h] % spent), h))
    for head in by_remainder[:rest]:
        units[head] += 1
    return units
