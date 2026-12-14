"""Universal lagged contenders for the discovered fluid fields (design §5, slot table).

Every contender at target quarter t uses data of quarter t-1 or earlier only, for all eight
sectors; a value that the data cannot supply is NaN, never zero-padded or back-filled. Each
name belongs to exactly one slot:

| name                 | slot   | definition at target t                                | first valid |
|----------------------|--------|-------------------------------------------------------|-------------|
| gross_saving_gdp     | phi    | FU^{6000105}_{t-1} / Y_{t-1}                          | 1953Q3      |
| net_fin_worth_gdp    | phi    | rho_{t-1} (the kappa rho feedback, sign free)         | 1953Q3      |
| leverage_ratio       | phi    | FL^L_{t-1} / FL^A_{t-1}                               | 1953Q3      |
| val_return_4q_lag    | phi    | sum over s = t-4..t-1 of r_s                          | 1953Q3      |
| inv_spread           | c      | w_ij / spread_{t-1}                                   | 1953Q3      |
| pair_mass            | c      | w_ij sqrt(m_i m_j), m = (FL^A + FL^L)_{t-1} / Y_{t-1} | 1953Q3      |
| gravity              | c      | w_ij sqrt(m_i m_j) / spread_{t-1}                     | 1953Q3      |
| gross_turnover_vol   | T      | std over s = t-5..t-1 of (|FU^A_s| + |FU^L_s|) / Y_s  | 1954Q1      |
| val_return_4q_vol    | T      | std over s = t-5..t-1 of r_s                          | 1953Q3      |
| credit_growth_3y     | strain | (FL^L/Y)_{t-1} - (FL^L/Y)_{t-13}                      | 1956Q1      |

`r_s = S_s / (FL^A_s / Y_s)` is the valuation return of quarter s on end-of-quarter assets;
Y cancels, so it is computed as [Delta(FL^A - FL^L) - (FU^A - FU^L)]_s / FL^A_s and exists
from 1952Q1. Standard deviations use ddof=1 over the 5 quarters. The two late starts come from
the data (Y_t first exists in 1952Q4, see panel.py): gross_turnover_vol needs Y_{t-5}, and
credit_growth_3y needs Y_{t-13}. Edge contenders are (T, 8, 8) with weights `w` (default 1
off the diagonal, 0 on it; static FWTW weights may be passed later); node contenders are (T, 8).

Standardisation is fitted on the fit window (to 2014Q4) only, pooled over sectors (off-diagonal
pairs for edges) and quarters from each contender's first valid quarter: phi and strain
contenders are centred and scaled, (x - mean) / std; c and T contenders, which must stay
non-negative, are only scaled, x / std.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from econostockes.discovery.panel import FIT_END, DiscoveryPanel, quarter_index

SLOTS = ("phi", "c", "T", "strain")
CONTENDER_SLOTS = {
    "gross_saving_gdp": "phi", "net_fin_worth_gdp": "phi", "leverage_ratio": "phi",
    "val_return_4q_lag": "phi", "inv_spread": "c", "pair_mass": "c", "gravity": "c",
    "gross_turnover_vol": "T", "val_return_4q_vol": "T", "credit_growth_3y": "strain",
}
CENTRED_SLOTS = ("phi", "strain")


@dataclass(frozen=True)
class FitStandardization:
    """Per-contender mean and standard deviation, fitted on the fit window only."""

    means: dict[str, float]
    stds: dict[str, float]


@dataclass(frozen=True, eq=False)
class ContenderSet(Mapping):
    """Standardised contenders by name (`cs[name]`), plus `raw`, `slots` and `first_valid`.

    `weights` is the (8, 8) w_ij the edge contenders carry (None: 1 off the diagonal).
    """

    quarters: list[str]
    standardized: dict[str, np.ndarray]
    raw: dict[str, np.ndarray]
    slots: dict[str, str]
    first_valid: dict[str, str]
    stats: FitStandardization
    weights: np.ndarray | None = None

    def __getitem__(self, name: str) -> np.ndarray:
        return self.standardized[name]

    def __iter__(self):
        return iter(self.standardized)

    def __len__(self) -> int:
        return len(self.standardized)

    def common_valid_range(self, names) -> tuple[str, str]:
        """First and last target quarter on which every named contender exists."""
        first = max((self.first_valid[n] for n in names), key=quarter_index)
        return first, self.quarters[-1]


def _lag(x: np.ndarray, k: int) -> np.ndarray:
    """x shifted k quarters later along axis 0: row h holds x[h - k], NaN before."""
    out = np.full_like(x, np.nan)
    out[k:] = x[:-k]
    return out


def _uniform_weights(n: int) -> np.ndarray:
    return np.ones((n, n)) - np.eye(n)


def _check_weights(w: np.ndarray, n: int) -> np.ndarray:
    w = np.asarray(w, dtype=float)
    if w.shape != (n, n) or not np.isfinite(w).all():
        raise ValueError(f"weights must be a finite ({n}, {n}) matrix")
    if not np.array_equal(w, w.T) or (w < 0).any() or (np.diag(w) != 0).any():
        raise ValueError("weights must be symmetric, non-negative and zero on the diagonal")
    return w


def _history_features(panel: DiscoveryPanel, w: np.ndarray) -> dict[str, np.ndarray]:
    """Every contender on the history quarters; row h uses rows h-1 and earlier only."""
    fa, fl = panel.fl_assets, panel.fl_liabilities
    y = panel.Y_history[:, None]
    net = fa - fl
    ret = np.full_like(net, np.nan)
    ret[1:] = (net[1:] - net[:-1] - (panel.fu_assets - panel.fu_liabilities)[1:]) / fa[1:]
    turnover = (np.abs(panel.fu_assets) + np.abs(panel.fu_liabilities)) / y
    mass = _lag((fa + fl) / y, 1)
    inv_spread = 1.0 / _lag(panel.spread_history, 1)
    pair_mass = np.sqrt(mass[:, :, None] * mass[:, None, :]) * w
    return {
        "gross_saving_gdp": _lag(panel.gross_saving / y, 1),
        "net_fin_worth_gdp": _lag(net / y, 1),
        "leverage_ratio": _lag(fl / fa, 1),
        "val_return_4q_lag": sum(_lag(ret, k) for k in range(1, 5)),
        "inv_spread": inv_spread[:, None, None] * w,
        "pair_mass": pair_mass,
        "gravity": pair_mass * inv_spread[:, None, None],
        "gross_turnover_vol": np.stack([_lag(turnover, k) for k in range(1, 6)]).std(axis=0, ddof=1),
        "val_return_4q_vol": np.stack([_lag(ret, k) for k in range(1, 6)]).std(axis=0, ddof=1),
        "credit_growth_3y": _lag(fl / y, 1) - _lag(fl / y, 13),
    }


def _first_valid_row(name: str, x: np.ndarray) -> int:
    ok = np.isfinite(x.reshape(len(x), -1)).all(axis=1)
    if not ok.any():
        raise RuntimeError(f"contender {name} has no complete quarter")
    first = int(np.argmax(ok))
    if not ok[first:].all():
        raise RuntimeError(f"contender {name} has a gap after its first valid quarter")
    return first


def _pooled(x: np.ndarray, slot: str) -> np.ndarray:
    if slot == "c":
        x = x[:, ~np.eye(x.shape[1], dtype=bool)]
    return x[np.isfinite(x)]


def build_contender_tensors(panel: DiscoveryPanel, fit_stats: FitStandardization | None = None,
                            weights: np.ndarray | None = None) -> ContenderSet:
    """Lagged contenders on `panel.quarters`, standardised with `fit_stats` or fitted here.

    Fitting the standardisation (`fit_stats is None`) refuses a panel with holdout quarters.
    """
    fit_end = quarter_index(FIT_END)
    if fit_stats is None and any(quarter_index(q) > fit_end for q in panel.quarters):
        raise RuntimeError("panel holds holdout quarters: pass fit_stats frozen on the fit window")
    n = len(panel.sectors)
    w = _uniform_weights(n) if weights is None else _check_weights(weights, n)

    off = panel.history_quarters.index(panel.quarters[0])
    rows = slice(off, off + len(panel.quarters))
    raw = {name: x[rows] for name, x in _history_features(panel, w).items()}
    first_valid = {name: panel.quarters[_first_valid_row(name, x)] for name, x in raw.items()}

    if fit_stats is None:
        means, stds = {}, {}
        for name, x in raw.items():
            pooled = _pooled(x, CONTENDER_SLOTS[name])
            means[name], stds[name] = float(pooled.mean()), float(pooled.std())
        fit_stats = FitStandardization(means=means, stds=stds)
    standardized = {}
    for name, x in raw.items():
        if CONTENDER_SLOTS[name] in CENTRED_SLOTS:
            standardized[name] = (x - fit_stats.means[name]) / fit_stats.stds[name]
        else:
            standardized[name] = x / fit_stats.stds[name]
    return ContenderSet(quarters=list(panel.quarters), standardized=standardized, raw=raw,
                        slots=dict(CONTENDER_SLOTS), first_valid=first_valid, stats=fit_stats,
                        weights=w)
