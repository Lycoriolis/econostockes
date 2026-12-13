"""Response measures: per-market time series from records, and measures built on them.

All functions are pure. `records` is a list of `MonthRecord` (T months, K markets);
missing or undefined values are `nan`, handled explicitly so numpy never warns.
"""

import numpy as np

from econostockes.record import CAPITALISTS, UNEMPLOYED


def _need_records(records) -> None:
    if len(records) == 0:
        raise ValueError("records must not be empty")


def market_series(records) -> dict[str, np.ndarray]:
    """Per-market series, each of shape (T, K), float."""
    _need_records(records)
    price = np.array([r.price for r in records], dtype=float)
    output = np.array([r.goods_sold for r in records], dtype=float)
    counts = np.array([r.class_counts for r in records], dtype=float)        # (T, K, 3)
    residents = counts.sum(axis=2)
    unemployed = counts[:, :, UNEMPLOYED]
    has_price = ~np.isnan(price)
    spending = np.where(has_price, np.where(has_price, price, 0.0) * output, 0.0)
    share = np.full(residents.shape, np.nan)
    np.divide(unemployed, residents, out=share, where=residents > 0)
    return {"spending": spending, "output": output, "price": price,
            "residents": residents, "unemployed_share": share,
            "firms": counts[:, :, CAPITALISTS]}


def coefficient_of_variation(series: np.ndarray) -> np.ndarray:
    """Population standard deviation over mean down the months (axis 0), ignoring nan."""
    series = np.asarray(series, dtype=float)
    valid = ~np.isnan(series)
    n = valid.sum(axis=0)
    filled = np.where(valid, series, 0.0)
    mean = np.zeros(series.shape[1:])
    np.divide(filled.sum(axis=0), n, out=mean, where=n > 0)
    var = np.zeros(series.shape[1:])
    np.divide((np.where(valid, series - mean, 0.0) ** 2).sum(axis=0), n, out=var, where=n > 0)
    out = np.full(series.shape[1:], np.nan)
    ok = (n >= 2) & (mean != 0)
    np.divide(np.sqrt(var), mean, out=out, where=ok)
    return out


def load(records) -> np.ndarray:
    """Mean spending per resident of each market over total spending per total resident."""
    s = market_series(records)
    spend = s["spending"].mean(axis=0)
    res = s["residents"].mean(axis=0)
    total_res = res.sum()
    if total_res <= 0 or spend.sum() == 0:
        return np.full(spend.shape, np.nan)
    per = np.full(spend.shape, np.nan)
    np.divide(spend, res, out=per, where=res > 0)
    return per / (spend.sum() / total_res)


def _slope(x: np.ndarray, y: np.ndarray) -> float:
    """Least-squares slope of y on x (with intercept) over the finite pairs; nan if undefined."""
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if x.size < 2:
        return float("nan")
    dx = x - x.mean()
    sxx = float(dx @ dx)
    if sxx == 0.0:
        return float("nan")
    return float(dx @ (y - y.mean())) / sxx


def _log(a: np.ndarray) -> np.ndarray:
    """Natural log, nan where the value is missing or not positive."""
    pos = np.isfinite(a) & (a > 0)
    out = np.full(a.shape, np.nan)
    out[pos] = np.log(a[pos])
    return out


def short_run_response(records) -> dict[str, float]:
    """Pooled least-squares slopes of month-to-month log changes."""
    s = market_series(records)
    d_spend, d_out, d_price = (np.diff(_log(s[k]), axis=0) for k in ("spending", "output", "price"))
    return {
        "price_on_spending": _slope(d_spend.ravel(), d_price.ravel()),
        "output_on_spending": _slope(d_spend.ravel(), d_out.ravel()),
        "output_on_spending_next_month": _slope(d_spend[:-1].ravel(), d_out[1:].ravel()),
    }


def cross_market_elasticity(records) -> float:
    """Slope of log mean output on log mean spending across markets with positive means."""
    s = market_series(records)
    spend = s["spending"].mean(axis=0)
    out = s["output"].mean(axis=0)
    ok = (spend > 0) & (out > 0)
    return _slope(np.log(spend[ok]), np.log(out[ok]))


def log_ratio(treated: np.ndarray, control: np.ndarray) -> np.ndarray:
    """log(treated / control) elementwise; nan where either is not positive."""
    t, c = np.broadcast_arrays(np.asarray(treated, dtype=float), np.asarray(control, dtype=float))
    ok = np.isfinite(t) & np.isfinite(c) & (t > 0) & (c > 0)
    out = np.full(t.shape, np.nan)
    out[ok] = np.log(t[ok] / c[ok])
    return out


def half_time(path: np.ndarray, target: float) -> float:
    """First index at which `path` reaches half of `target` (same sign); nan if never."""
    if np.isnan(target) or target == 0:
        return float("nan")
    path = np.asarray(path, dtype=float)
    reached = np.zeros(path.shape, dtype=bool)
    np.greater_equal(path * np.sign(target), abs(target) / 2, out=reached,
                     where=~np.isnan(path))
    hits = np.flatnonzero(reached)
    return float(hits[0]) if hits.size else float("nan")


def elasticity(response: float, push: float) -> float:
    """response / push; nan if push is 0 or nan."""
    if np.isnan(push) or push == 0:
        return float("nan")
    return float(response) / float(push)
