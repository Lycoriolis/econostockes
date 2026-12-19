"""Firm survival (plan A, layers 1-2): the settings of the labour market and the firm books.

`SurvivalConfig` holds every switch. With the defaults every switch is off and `u_star_rule` is
"fixed", so the economy is the one it was before: nothing new is drawn or run.
`record_survival` only adds `record.SurvivalRecord` to each month's record and never changes
the dynamics. Invalid values raise ValueError naming the field, NaN included; so does a switch
whose prerequisite is off (`wage_search` needs `posted_wage`, `vacancy_wages` needs
`wage_search`, `rent_sharing` needs `vacancy_wages`, `u_star_rule="vu"` needs `wage_search`,
`guarantee` needs `firm_books`).

Layer 1 (labour market): `posted_wage` (task 3), `wage_search` with `search_sample` (beta),
`otj_search` (phi) and `reservation_decay` (tasks 4-5), `vacancy_wages` with `raise_step`
(delta) and `cut_patience` (gamma months), `rent_sharing` with `rent_share` (b) (task 6), and
the Taylor rule's u* (`u_star_rule` "fixed", "adaptive" or "vu", over `u_star_months`; task 7).
Layer 2 (firm books, tasks 8-10): `firm_books` with `equity_months` and `buffer_days`, and
`guarantee` (the owner liable at closure). Defaults are spec section 5 and the tables of
"Firm survival for the ABM" (docs/reports/).
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from econostockes.money import (
    _require_bool,
    _require_choice,
    _require_open_range,
    _require_range,
    _require_whole,
)
from econostockes.system import CAPITALIST, PUBLIC, output_units

U_STAR_RULES = ("fixed", "adaptive", "vu")

_BOOLS = ("record_survival", "posted_wage", "wage_search", "vacancy_wages", "rent_sharing",
          "firm_books", "guarantee", "working_owner", "firm_types", "learning_exit",
          "customer_capital", "occupational_founding", "legal_form")
_SWITCHES = ("posted_wage", "wage_search", "vacancy_wages", "rent_sharing", "firm_books",
             "guarantee", "working_owner", "firm_types", "learning_exit", "customer_capital",
             "occupational_founding", "legal_form")
_WHOLES = (("search_sample", 1), ("cut_patience", 1), ("u_star_months", 2),
           ("equity_months", 0), ("buffer_days", 0))
# Each switch and the switch it needs.
_NEEDS = (("wage_search", "posted_wage"), ("vacancy_wages", "wage_search"),
          ("rent_sharing", "vacancy_wages"), ("guarantee", "firm_books"),
          ("working_owner", "firm_books"), ("firm_types", "wage_search"),
          ("learning_exit", "firm_types"), ("learning_exit", "firm_books"),
          ("customer_capital", "firm_types"), ("occupational_founding", "learning_exit"),
          ("occupational_founding", "working_owner"), ("legal_form", "guarantee"),
          ("legal_form", "posted_wage"))


def _require_positive(name: str, value: object, strict: bool = True) -> None:
    """A finite real > 0 (>= 0 unless strict); NaN, inf and bool fail."""
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0 or (strict and value == 0)):
        raise ValueError(f"{name} must be {'positive' if strict else 'non-negative'}, "
                         f"got {value!r}")


def _require_unit_interval_open(name: str, value: object) -> None:
    """A number in [0, 1); NaN fails."""
    _require_range(name, value, 0.0, 1.0)
    if value == 1:
        raise ValueError(f"{name} must be in [0, 1), got {value!r}")


@dataclass(frozen=True)
class SurvivalConfig:
    """Layer 1 (posted wages, search, wage changes, u*) and layer 2 (firm books)."""

    record_survival: bool = False
    # Layer 1: posted wages (task 3)
    posted_wage: bool = False
    # Wage-directed search (tasks 4-5)
    wage_search: bool = False
    search_sample: int = 5  # beta: tickets sampled per seeker
    otj_search: float = 0.1  # phi: monthly chance an employed agent searches
    reservation_decay: float = 0.1  # monthly decay of an unemployed seeker's reservation wage
    # Vacancy raises, rigidity, the reset and rent sharing (task 6)
    vacancy_wages: bool = False
    raise_step: float = 0.019  # delta: largest raise of an unfilled vacancy
    cut_patience: int = 24  # gamma: months of distress before a cut
    rent_sharing: bool = False
    rent_share: float = 0.1  # b
    # The Taylor rule's u* (task 7)
    u_star_rule: str = "fixed"
    u_star_months: int = 120
    # Layer 2: firm books (tasks 8-10)
    firm_books: bool = False
    equity_months: int = 6
    buffer_days: int = 27
    guarantee: bool = False
    # Layer 3 (plan B): the owner works in the firm (task 2)
    working_owner: bool = False
    # Layer 4: firm types and learning exit
    firm_types: bool = False
    type_sd: float = 0.25  # sd of log theta, stationary (>= 0; 0 only without learning)
    type_rho: float = 0.995  # monthly persistence of log theta
    learning_exit: bool = False
    outside_h: float = 0.35  # h: the share of the mean wage an owner's own time is worth less
    # Layer 4b: customer capital
    customer_capital: bool = False
    customer_decay: float = 0.0174  # monthly decay of a firm's customer stock
    appeal_elasticity: float = 0.92
    entrant_appeal: float = 0.41  # a newborn firm's appeal against a stationary old firm
    # Layer 5: occupational founding
    occupational_founding: bool = False
    h_dispersion: float = 0.5  # log sd of the owners' h_i (median outside_h)
    # Owner credit: the owner pays its household debt from the firm (a sole proprietor from
    # all its cash, a company within the two distribution tests, MBCA 6.40). Needs
    # `guarantee` and `posted_wage`: the company's payroll owed is its posted wages.
    legal_form: bool = False

    def __post_init__(self) -> None:
        for name in _BOOLS:
            _require_bool(name, getattr(self, name))
        for name, minimum in _WHOLES:
            _require_whole(name, getattr(self, name), minimum)
        _require_range("otj_search", self.otj_search, 0.0, 1.0)
        _require_unit_interval_open("reservation_decay", self.reservation_decay)
        _require_unit_interval_open("raise_step", self.raise_step)
        _require_range("rent_share", self.rent_share, 0.0, 1.0)
        _require_choice("u_star_rule", self.u_star_rule, U_STAR_RULES)
        # type_sd 0 (all theta = 1: task 8's types_flat control arm) leaves the learning
        # filter a zero prior sd, so it is refused with the learning exit
        _require_positive("type_sd", self.type_sd, strict=False)
        if self.type_sd == 0 and self.learning_exit:
            raise ValueError("type_sd 0 needs learning_exit off (a zero prior sd)")
        _require_range("type_rho", self.type_rho, 0.0, 1.0)
        _require_range("outside_h", self.outside_h, 0.0, 1.0)
        if self.occupational_founding and self.outside_h <= 0.0:
            raise ValueError("outside_h must be > 0 when occupational_founding is enabled")
        _require_open_range("customer_decay", self.customer_decay, 0.0, 1.0)
        _require_positive("appeal_elasticity", self.appeal_elasticity)
        _require_open_range("entrant_appeal", self.entrant_appeal, 0.0, 1.0)
        _require_positive("h_dispersion", self.h_dispersion, strict=False)
        for name, needed in _NEEDS:
            if getattr(self, name) and not getattr(self, needed):
                raise ValueError(f"{name} needs {needed}")
        if self.u_star_rule == "vu" and not self.wage_search:
            raise ValueError("u_star_rule 'vu' needs wage_search")

    @property
    def is_default(self) -> bool:
        """True when every behavioural switch is off and u* is fixed (`record_survival` only
        records)."""
        return not any(getattr(self, name) for name in _SWITCHES) and self.u_star_rule == "fixed"

    @property
    def records(self) -> bool:
        """True when the month records carry a `SurvivalRecord`."""
        return self.record_survival or not self.is_default

    @property
    def draws(self) -> bool:
        """True when the economy spawns `_survival_rng` (search draws; vacancy_wages and
        firm_types require wage_search)."""
        return self.wage_search


# Pure rules (task 2): no draws, no model state.


def posted_wage(index: float, average_wage: float) -> int:
    """The wage a firm posts: its float wage index times the average wage, rounded, at least 1."""
    return max(round(index * average_wage), 1)


def live_vacancies(kind: int, target: int, staff: int, founded_now: bool) -> int:
    """A head's live vacancies: its step 6c target less its staff, at least 0. `kind` is its
    firm type: a public employer's target counts its manager as one of the positions; a
    capitalist firm founded this month (`founded_now`) has none, nor has any other kind."""
    if kind == PUBLIC:
        return max(target - 1 - staff, 0)
    if kind != CAPITALIST or founded_now:
        return 0
    return max(target - staff, 0)


def marginal_units(n: int, capital_units: int, per_worker: int, bonus: float, rho: float) -> float:
    """Expected extra units a month of the n-th worker (n >= 1) adds, capital bonus included."""
    extra = output_units(n, rho, 1) - output_units(n - 1, rho, 1)
    if capital_units > 0:
        cap = capital_units / per_worker
        extra += bonus * (min(n, cap) - min(n - 1, cap))
    return extra


def firm_units(n: int, capital_units: int, per_worker: int, bonus: float, rho: float) -> float:
    """Expected units a month of a firm of n workers: `marginal_units` summed over 1..n."""
    if n <= 0:
        return 0.0
    units = output_units(n, rho, 1)
    if capital_units > 0:
        units += bonus * min(n, capital_units / per_worker)
    return units


def wanted_staff(
    price: float | None,
    node_units: int,
    own_units: int,
    wage: int,
    n_cash: int,
    capital_units: int,
    per_worker: int,
    bonus: float,
    rho: float,
    owner: int = 0,
    rel_price: float = 1.0,
) -> int:
    """min(n_MR, n_cash) (spec amendment R1): scan m = 1..n_cash and stop at the first m whose
    marginal revenue under the node's clearing rule (price = spending / units) is below the
    wage. With S = price x node units (last month's spending) and Q_o = node units - own units
    (the other firms' units), m workers making q_m units (`firm_units`) earn S q_m / (Q_o +
    q_m), so the m-th adds S [q_m / (Q_o + q_m) - q_(m-1) / (Q_o + q_(m-1))]. A node that sold
    nothing last month gives no S: there a unit earns the price. `price` None (the node has
    never cleared) skips the test. `owner` producers who are not hired (1 for a working owner,
    plan B task 2) are inframarginal: m counts hires only and q_m = `firm_units`(m + owner).
    `rel_price` (a_hat, the firm's own price over the node's; plan B task 3) weighs the firm's
    units as a_hat q_m in the split: S [a_hat q_m / (Q_o + a_hat q_m) - ...]; 1 is the rule
    above exactly. For rho > 1 marginal revenue can rise with size, so the first m that does
    not pay is not the last: every m in 0..n_cash is checked (as `affordable_staff` checks
    every n) and the m with the largest profit, revenue less m wages, is returned, ties to the
    larger. For rho <= 1 that is the m where the scan stops."""
    if price is None:
        return max(n_cash, 0)
    spending = price * node_units
    others = max(node_units - own_units, 0)

    def revenue(units: float) -> float:
        units = rel_price * units
        if node_units == 0:
            return price * units
        return spending * units / (others + units) if others + units > 0 else 0.0

    if rho > 1:
        best, top = 0, revenue(firm_units(owner, capital_units, per_worker, bonus, rho))
        for m in range(1, n_cash + 1):
            profit = revenue(firm_units(m + owner, capital_units, per_worker, bonus, rho)) - m * wage
            if profit >= top:
                best, top = m, profit
        return best
    n = 0
    earned = revenue(firm_units(owner, capital_units, per_worker, bonus, rho)) if owner else 0.0
    for m in range(1, n_cash + 1):
        more = revenue(firm_units(m + owner, capital_units, per_worker, bonus, rho))
        if more - earned < wage:
            break
        n, earned = m, more
    return n


def affordable_staff(credit_money: int, paid: int, wage: int, price: float | None,
                     capital_units: int, per_worker: int, bonus: float, rho: float,
                     owner: int = 0, rel_price: float = 1.0) -> int:
    """The one affordability rule (task 4 ruling, spec amendment R4): the largest n with
    credit_money >= D(n) and credit_money - D(n) + R(n) >= n w, D(n) = w max(n - paid, 0) the
    wages of the n kept still due this month (`paid` of them paid already) and R(n) = price x
    `firm_units`(n) the revenue those n will earn by next month's payday (0 with no price).
    0 when credit_money < 0. For rho <= 1 the left side less n w is concave in n, so the n
    that pass are 0..n_max and a bisection finds n_max; otherwise every n is checked. n counts
    hires only: `owner` unpaid producers (1 for a working owner, plan B task 2) add their units,
    R(n) = price x `firm_units`(n + owner). `rel_price` (a_hat, plan B task 3) scales R(n):
    a_hat x price x q(n + owner); 1 is the rule above exactly."""
    if credit_money < 0:
        return 0

    def passes(n: int) -> bool:
        due = wage * max(n - paid, 0)
        revenue = 0.0 if price is None else rel_price * price * firm_units(
            n + owner, capital_units, per_worker, bonus, rho)
        return credit_money - due + revenue >= n * wage

    top = paid + credit_money // wage  # beyond it credit_money < D(n)
    if rho > 1:
        return next(n for n in range(top, -1, -1) if passes(n))
    low, high = 0, top  # passes(low) holds: credit_money >= 0
    while low < high:
        mid = (low + high + 1) // 2
        if passes(mid):
            low = mid
        else:
            high = mid - 1
    return low


def cash_staff(revenue_sum: int, k: int, credit_money: int, wage: int) -> int:
    """Workers the firm's cash covers at the posted wage (`smooth_firing`'s rule, exact)."""
    if k > 0:
        return max((revenue_sum + credit_money * k) // (k * wage), 0)
    return max(credit_money // wage, 0)


def buffer_coins(outlay_sum: int, k: int, payroll: int, days: int) -> int:
    """Cash a firm keeps: `days` of average outlay, at least one payroll."""
    if k == 0:
        return payroll
    return max(days * outlay_sum // (30 * k), payroll)


def owner_draw(cash: int, buffer: int, retention: int, undrawn: int) -> int:
    """What an owner may draw: cash above buffer and retention, up to the undrawn claim."""
    return max(0, min(cash - buffer - retention, undrawn))


def founding_equity(net_money: int, wage: int, months: int) -> int:
    """Equity a new firm gets: the founder's net money, at most `months` of the posted wage."""
    return max(0, min(net_money, months * wage))


def reset_growth(inflation: float, rent_growth: float, indexation: float,
                 rent_share: float) -> float:
    """Growth of the wage index at the reset; a NaN input counts as 0, never negative."""
    inflation, rent_growth = (0.0 if math.isnan(x) else x for x in (inflation, rent_growth))
    return max(indexation * inflation + rent_share * rent_growth, 0.0)


def _mean_sd(values: Sequence[float]) -> tuple[float, float]:
    mean = sum(values) / len(values)
    return mean, math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))


def taylor_unemployment(rule: str, u_hist: Sequence[float], theta_hist: Sequence[float],
                        u_star: float) -> float:
    """The unemployment argument for `money.taylor_rate` under an adaptive or V/U u*."""
    if rule not in ("adaptive", "vu"):
        raise ValueError(f"unknown u_star rule {rule!r}")
    if len(u_hist) < 2:
        return u_star
    u_mean, u_sd = _mean_sd(u_hist)
    if rule == "adaptive":
        return u_star + (u_hist[-1] - u_mean)
    if rule == "vu":
        if len(theta_hist) < 2:
            return u_star
        t_mean, t_sd = _mean_sd(theta_hist)
        if t_sd == 0:
            return u_star
        return u_star - (u_sd / t_sd) * (theta_hist[-1] - t_mean)
    raise ValueError(f"unknown u_star rule {rule!r}")
