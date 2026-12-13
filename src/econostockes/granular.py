"""Noise against size: variance split of log price into spending and goods, concentration,
and the verdict on which side carries it (spec 6.4 and 7)."""

import math

import numpy as np

from econostockes.transport import gap_in_se


def herfindahl(shares_by_market) -> np.ndarray:
    """Sum of squared shares per market; nan for a market with no shares."""
    return np.array([float(np.sum(np.asarray(s, dtype=float) ** 2)) if len(s) else float("nan")
                     for s in shares_by_market])


def variance_split(log_s, log_g) -> dict:
    """`(T, K)` logs of spending and goods. Deviations from each market's own mean over the months
    where both exist; months with a nan in either are skipped. Pooled over markets:
    {"var_s", "var_g", "cov", "var_p", "g_share"}, g_share = var_g / (var_s + var_g)."""
    s = np.asarray(log_s, dtype=float)
    g = np.asarray(log_g, dtype=float)
    ok = np.isfinite(s) & np.isfinite(g)
    n = ok.sum(axis=0)
    safe = np.maximum(n, 1)
    ds = np.where(ok, s - np.where(ok, s, 0).sum(axis=0) / safe, 0.0)
    dg = np.where(ok, g - np.where(ok, g, 0).sum(axis=0) / safe, 0.0)
    total = int(n.sum())
    if total == 0:
        return {k: float("nan") for k in ("var_s", "var_g", "cov", "var_p", "g_share")}
    var_s = float((ds ** 2).sum() / total)
    var_g = float((dg ** 2).sum() / total)
    cov = float((ds * dg).sum() / total)
    denom = var_s + var_g
    return {"var_s": var_s, "var_g": var_g, "cov": cov, "var_p": var_s + var_g - 2 * cov,
            "g_share": var_g / denom if denom > 0 else float("nan")}


def log_slope(sizes, values) -> float:
    """OLS slope of log value on log size."""
    x = np.log(np.asarray(sizes, dtype=float))
    y = np.log(np.asarray(values, dtype=float))
    dx = x - x.mean()
    return float(dx @ (y - y.mean()) / (dx @ dx))


def _explains(candidate, side) -> tuple[bool, float]:
    """Does the candidate's slope agree with its side's within three standard errors (paired)?
    Seeds that agree exactly give a gap of 0 or +-inf."""
    c = np.asarray(candidate, dtype=float)
    s = np.asarray(side, dtype=float)
    g = gap_in_se(c, s, paired=True)
    if math.isnan(g) and c.size == s.size and c.size >= 2 and np.ptp(c - s) == 0:
        d = float((c - s)[0])
        g = 0.0 if d == 0 else math.copysign(math.inf, d)
    return (not math.isnan(g)) and abs(g) <= 3, g


def read_noise_verdict(g_shares, slope_sd_s, slope_sd_g, slope_hs, slope_hg) -> dict:
    """Spec 7, noise against size. `g_shares`: one value per size, the mean over graphs and seeds of
    each run's g_share; slopes per seed. A nan gap or g never explains or carries, so nan pushes
    the verdict toward "neither". Returns {"verdict":
    "firms"|"spenders"|"both"|"neither", "carries": "goods"|"spending"|"neither", "gaps_se":
    {"spenders": H_S vs sd_S, "firms": H_G vs sd_G}}."""
    g = np.asarray(g_shares, dtype=float)
    goods = bool(np.all(g > 2 / 3))
    spending = bool(np.all(g < 1 / 3))
    middle = bool(np.all((g >= 1 / 3) & (g <= 2 / 3)))
    ex_g, gap_g = _explains(slope_hg, slope_sd_g)
    ex_s, gap_s = _explains(slope_hs, slope_sd_s)
    carries = "goods" if goods else "spending" if spending else "neither"
    if goods and ex_g:
        verdict = "firms"
    elif spending and ex_s:
        verdict = "spenders"
    elif middle and ex_g and ex_s:
        verdict = "both"
    else:
        verdict = "neither"
    return {"verdict": verdict, "carries": carries, "gaps_se": {"spenders": gap_s, "firms": gap_g}}
