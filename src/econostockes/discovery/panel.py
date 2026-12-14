"""The Z.1 discovery panel: the eight sector balance sheets as a network fluid (design §5, §7).

Units: Z.1 `FU` flows are quarterly amounts (FA/FU = 4.0) and `FL` are end-of-quarter levels.
Every quantity is divided by `Y_t`, nominal GDP summed over the last four quarters
(`FU086902005`). With A = item 4090005 (financial assets) and L = 4190005 (liabilities):

- density   rho_i,t = (FL^A - FL^L)_i,t / Y_t
- inflow    J_i,t   = -(FU^A - FU^L)_i,t / Y_t, financial account (not capital-account net
            lending), and a slack node J_9,t = -sum_i J_i,t that takes no part in the fluid law
- source    S_i,t   = [Delta(FL^A - FL^L) - (FU^A - FU^L)]_i,t / Y_t (new credit not included)
- dilution  g_t     = (Y_t - Y_t-1) / Y_t,
so that rho_t - rho_t-1 = -J_t + S_t - g_t rho_t-1 exactly; the loader checks it closes to rounding.

Coverage (inventory 2026-12-14): Z.1 is quarterly from 1952Q1. Earlier rows of the `.Q` files
are annual; for flows the 1951Q4 row is the 1951 annual total, so flows are read from 1952Q1
only, while the 1951Q4 level (end of 1951) is kept. `Y_t` is built from four genuine quarters
and first exists in 1952Q4. BAA10Y starts in 1953Q2. The first target quarter is 1953Q3 (the
spread is used lagged) and the fit window 1953Q3-2014Q4 holds 246 quarters.

Holdout lock: 2015Q1-2026Q3 is refused unless `allow_holdout=True`; values after `max_quarter`
are dropped before anything is computed (FRED days after it are not even averaged).
"""

from dataclasses import dataclass

import numpy as np

from econostockes.discovery.z1io import ROOT as RAW
from econostockes.discovery.z1io import SECTORS, load_fred, load_z1

FIT_START = "1953Q3"
FIT_END = "2014Q4"
ERAS = (("1953Q3", "1973Q4"), ("1974Q1", "1994Q4"), ("1995Q1", "2014Q4"))
HISTORY_START = "1951Q4"        # first end-of-quarter level; flows start one quarter later
FIRST_QUARTERLY_FLOW = "1952Q1"
ASSETS, LIABILITIES, GROSS_SAVING, GDP = "4090005", "4190005", "6000105", "FU086902005"
OTHER_FINANCIAL = ("79", "70")  # other financial = domestic financial (79) minus banks (70)
CONTINUITY_TOLERANCE = 1e-12

__all__ = ["DiscoveryPanel", "ERAS", "FIT_END", "FIT_START", "RAW", "load_discovery_panel",
           "quarter_index", "quarter_label"]


def quarter_index(label: str) -> int:
    """"1953Q3" -> year * 4 + quarter - 1."""
    year, q = label.split("Q")
    return int(year) * 4 + int(q) - 1


def quarter_label(index: int) -> str:
    return f"{index // 4}Q{index % 4 + 1}"


@dataclass(frozen=True, eq=False)
class DiscoveryPanel:
    """Target quarters `quarters` (T) and the raw history (H quarters from 1951Q4) behind them.

    Per target quarter: `rho`, `rho_prev` (rho at t-1), `S`, `continuity_residual` (T, 8);
    `J` (T, 9) with the slack node in column 8; `g`, `Y` and `spread` (Baa minus 10-year level,
    percent) (T,). History, aligned on `history_quarters` and ending with `quarters[-1]`:
    `fl_assets`, `fl_liabilities`, `fu_assets`, `fu_liabilities`, `gross_saving` (H, 8) in
    millions of dollars, `gdp_history` (quarterly GDP), `Y_history`, `spread_history` (H,); NaN
    where the data has no genuine quarterly value.
    """

    quarters: list[str]
    sectors: list[str]
    rho: np.ndarray
    rho_prev: np.ndarray
    J: np.ndarray
    S: np.ndarray
    g: np.ndarray
    Y: np.ndarray
    spread: np.ndarray
    continuity_residual: np.ndarray
    history_quarters: list[str]
    fl_assets: np.ndarray
    fl_liabilities: np.ndarray
    fu_assets: np.ndarray
    fu_liabilities: np.ndarray
    gross_saving: np.ndarray
    gdp_history: np.ndarray
    Y_history: np.ndarray
    spread_history: np.ndarray


def _series(z1: dict, code: str, start: int, history: range) -> np.ndarray:
    """One series on the history quarters, NaN before `start` and wherever it is missing."""
    try:
        values = z1[code + ".Q"]
    except KeyError:
        raise RuntimeError(f"Z.1 series {code} is missing") from None
    return np.array([values.get(k, np.nan) if k >= start else np.nan for k in history])


def _sector_series(z1: dict, prefix: str, item: str, start: int, history: range) -> np.ndarray:
    """(H, 8) for one item over the eight sectors; other financial is 79 minus 70."""
    columns = []
    for code in SECTORS.values():
        if code is None:
            whole, banks = OTHER_FINANCIAL
            columns.append(_series(z1, prefix + whole + item, start, history)
                           - _series(z1, prefix + banks + item, start, history))
        else:
            columns.append(_series(z1, prefix + code + item, start, history))
    return np.column_stack(columns)


def load_discovery_panel(max_quarter: str = FIT_END, allow_holdout: bool = False) -> DiscoveryPanel:
    """Target quarters 1953Q3..`max_quarter`; raises RuntimeError past 2014Q4 unless unlocked."""
    last = quarter_index(max_quarter)
    if last > quarter_index(FIT_END) and not allow_holdout:
        raise RuntimeError(f"{max_quarter} is in the holdout (after {FIT_END}); "
                           "pass allow_holdout=True only for the final evaluation")
    first_target = quarter_index(FIT_START)
    if last < first_target:
        raise ValueError(f"max_quarter {max_quarter} is before the first target quarter {FIT_START}")

    history = range(quarter_index(HISTORY_START), last + 1)
    levels_from, flows_from = history.start, quarter_index(FIRST_QUARTERLY_FLOW)
    z1 = load_z1()
    fl_assets = _sector_series(z1, "FL", ASSETS, levels_from, history)
    fl_liabilities = _sector_series(z1, "FL", LIABILITIES, levels_from, history)
    fu_assets = _sector_series(z1, "FU", ASSETS, flows_from, history)
    fu_liabilities = _sector_series(z1, "FU", LIABILITIES, flows_from, history)
    gross_saving = _sector_series(z1, "FU", GROSS_SAVING, flows_from, history)
    gdp = _series(z1, GDP, flows_from, history)
    y_history = np.full(len(history), np.nan)
    y_history[3:] = gdp[3:] + gdp[2:-1] + gdp[1:-2] + gdp[:-3]
    spread_q = load_fred("BAA10Y", last_quarter=last)
    spread_history = np.array([spread_q.get(k, np.nan) for k in history])

    rows = slice(first_target - history.start, None)
    prev = slice(first_target - history.start - 1, -1)
    net = fl_assets - fl_liabilities
    flows = fu_assets - fu_liabilities
    y, y_prev = y_history[rows], y_history[prev]
    rho = net[rows] / y[:, None]
    rho_prev = net[prev] / y_prev[:, None]
    inflow = -flows[rows] / y[:, None]
    J = np.column_stack([inflow, -inflow.sum(axis=1)])
    S = (net[rows] - net[prev] - flows[rows]) / y[:, None]
    g = (y - y_prev) / y
    residual = (rho - rho_prev) - (-inflow + S - g[:, None] * rho_prev)

    quarters = [quarter_label(k) for k in range(first_target, last + 1)]
    fields = dict(rho=rho, rho_prev=rho_prev, J=J, S=S, g=g, Y=y, spread=spread_history[rows],
                  continuity_residual=residual)
    for name, arr in fields.items():
        bad = ~np.isfinite(arr).reshape(len(quarters), -1).all(axis=1)
        if bad.any():
            raise RuntimeError(f"{name} is missing in {quarters[int(np.argmax(bad))]}")
    worst = np.abs(residual).max()
    if worst > CONTINUITY_TOLERANCE:
        raise RuntimeError(f"continuity identity off by {worst:.3g}")
    return DiscoveryPanel(
        quarters=quarters, sectors=list(SECTORS), **fields,
        history_quarters=[quarter_label(k) for k in history],
        fl_assets=fl_assets, fl_liabilities=fl_liabilities, fu_assets=fu_assets,
        fu_liabilities=fu_liabilities, gross_saving=gross_saving, gdp_history=gdp,
        Y_history=y_history, spread_history=spread_history)
