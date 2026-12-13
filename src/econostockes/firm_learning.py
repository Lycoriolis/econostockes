"""Firm types, learning and customer capital (survival plan B): pure rules, no draws and no
model state.

`type_step` is one month of a firm's log productivity (a stationary AR(1)); `kalman_step`,
`drift_var` and `outside_option` are the owner's learning and exit rules; `walk_in_months`,
`appeal` and `weighted_shares` are customer capital: a firm's appeal at its node and the split
of a node's spending by appeal-weighted units.
"""

import math


def type_step(log_theta: float, rho: float, sd: float, shock: float) -> float:
    """One month of log theta: rho * x + sd * sqrt(1 - rho^2) * shock (stationary sd `sd`)."""
    return rho * log_theta + sd * math.sqrt(1.0 - rho * rho) * shock


def kalman_step(mean: float, var: float, obs: float, obs_var: float,
                drift_var: float) -> tuple[float, float]:
    """Predict (var + drift_var), then update on `obs` with variance `obs_var`."""
    var = var + drift_var
    gain = var / (var + obs_var)
    return mean + gain * (obs - mean), (1.0 - gain) * var


def drift_var(prior_sd: float, rho: float) -> float:
    """The monthly drift variance of an AR(1) with stationary sd `prior_sd`."""
    return (1.0 - rho * rho) * prior_sd * prior_sd


def outside_option(h: float, mean_wage: float, searching_u: float) -> float:
    """What the owner's time earns outside: (1 - h) * mean wage * (1 - searching unemployment)."""
    return (1.0 - h) * mean_wage * (1.0 - searching_u)


def walk_in_months(decay: float, elasticity: float, entrant: float) -> float:
    """b with (b / (K + b))^elasticity = entrant, K = (1 - decay) / decay."""
    k = (1.0 - decay) / decay
    r = entrant ** (1.0 / elasticity)
    return r * k / (1.0 - r)


def appeal(theta: float, z: float, z_mean: float, g_mean: float, b: float,
           elasticity: float) -> float:
    """theta * ((z + b * g_mean) / (z_mean + b * g_mean))^elasticity; theta when g_mean is 0."""
    if g_mean == 0:
        return theta
    return theta * ((z + b * g_mean) / (z_mean + b * g_mean)) ** elasticity


def weighted_shares(spent: int, weights: dict[int, float]) -> dict[int, int]:
    """Split `spent` coins by weight, largest remainder: floors of the shares (exact rational arithmetic), then the
    leftover coins one each to the largest remainders (ties: the larger weight, then the lower
    key; no draw). Sums to `spent`. An empty dict gives {} (spent must be 0); all-zero weights
    raise ValueError."""
    if spent < 0:
        raise ValueError(f"spent must be non-negative, got {spent}")
    if any(w < 0 or not math.isfinite(w) for w in weights.values()):
        raise ValueError("weights must be finite and non-negative")
    if not weights:
        if spent:
            raise ValueError("nothing to split spent among")
        return {}
    # Exact rational arithmetic (a float is a rational), so float error cannot overshoot: every
    # weight as a whole number over one common denominator, which then cancels. A share is
    # spent x weight / total; its floor and its remainder over the total come from one divmod.
    ratios = {k: w.as_integer_ratio() for k, w in weights.items()}
    common = math.lcm(*(d for _, d in ratios.values()))
    whole = {k: n * (common // d) for k, (n, d) in ratios.items()}
    total = sum(whole.values())
    if total <= 0:
        raise ValueError("weights are all zero")
    shares, remainder = {}, {}
    for k, w in whole.items():
        shares[k], remainder[k] = divmod(spent * w, total)
    leftover = spent - sum(shares.values())
    assert 0 <= leftover < len(weights)
    order = sorted(weights, key=lambda k: (-remainder[k], -weights[k], k))
    for k in order[:leftover]:
        shares[k] += 1
    return shares
