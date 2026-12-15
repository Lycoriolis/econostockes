"""Rates of the Stage 0 sweeps with their counts and exact binomial 95 % intervals.

Clopper-Pearson (exact) intervals: lo = Beta(0.025; k, n - k + 1), hi = Beta(0.975; k + 1, n - k).
Under the common random numbers of `stage0_design` (the same world draws in every SNR / tau
cell of a sweep), each cell's interval is valid on its own, but the cells are not independent.
"""

from scipy import stats


def binomial_ci95(k: int, n: int) -> dict:
    k, n = int(k), int(n)
    if n == 0:
        return {"k": 0, "n": 0, "lo": None, "hi": None}
    lo = 0.0 if k == 0 else float(stats.beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(0.975, k + 1, n - k))
    return {"k": k, "n": n, "lo": lo, "hi": hi}


def rate_ci95(flags) -> dict:
    """The interval of the share of true values among `flags`."""
    flags = [bool(f) for f in flags]
    return binomial_ci95(sum(flags), len(flags))
