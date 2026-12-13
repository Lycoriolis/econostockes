"""Public finance: the pure rules (benefit levels, the annual budget and its release of the
treasury balance, the pro rata split and the public headcount). All amounts are whole coins,
every division rounds down, and nothing here touches an economy.
"""

from collections.abc import Sequence

import numpy as np

from .policy import _exact

BUDGET_MONTHS = 12


def ui_benefit(last_wage: int, replacement: float) -> int:
    """Monthly unemployment insurance: floor(replacement x the last wage). The base is the
    gross contracted wage; the benefit itself is taxed as income like a wage (ruling N2)."""
    r = _exact(replacement)
    return r.numerator * int(last_wage) // r.denominator


def assistance(mean_net_wage: float, share: float) -> int:
    """Monthly means-tested assistance: floor(share x the mean net posted wage); 0 when the
    wage is NaN. Untaxed."""
    if mean_net_wage != mean_net_wage:
        return 0
    s = _exact(share)
    w = _exact(float(mean_net_wage))
    return int(s * w)  # Fraction -> int truncates; both are non-negative


def annual_budget(intakes: Sequence[int]) -> int:
    """Floor of the mean of the last 12 monthly tax intakes (fewer early on); 0 when empty."""
    last = [int(x) for x in intakes][-BUDGET_MONTHS:]
    return sum(last) // len(last) if last else 0


def budget_release(balance: int, rate: float) -> int:
    """The monthly release of the treasury balance into the budget (spec Amendment 1):
    floor(max(balance, 0) x rate), where `balance` is the treasury above the reserve."""
    r = _exact(rate)
    return r.numerator * max(int(balance), 0) // r.denominator


def pro_rata(dues: np.ndarray, available: int) -> np.ndarray:
    """What each due is paid out of `available` coins: all in full when they fit, otherwise
    floor(due x available / sum of dues) each. Floors only, so the leftover coins (fewer than
    the number of dues) stay with the payer: no index-ordered remainder."""
    d = np.asarray(dues, dtype=np.int64)
    total = int(d.sum())
    avail = max(int(available), 0)
    if total <= avail:  # also all dues 0 with nothing available: no division by zero
        return d.copy()
    return np.array([int(x) * avail // total for x in d], dtype=np.int64)


def public_headcount(payroll_budget: int, wage: int) -> int:
    """Public employees a payroll budget affords at `wage`: floor; 0 when the wage is below 1."""
    if wage < 1:
        return 0
    return max(int(payroll_budget), 0) // int(wage)
