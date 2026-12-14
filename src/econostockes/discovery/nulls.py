"""Null surrogates for the Stage 3 gate, and the random-walk forecast baseline (design §6 Stage
3 tests 2 and 3).

Test 2: a fluid term counts only if its statistic beats the 95th percentile of the same
statistic on surrogates (`null_test`). The generators do not depend on the statistic. Each
returns `Surrogate(panel, contenders)` pairs. The caller refits whatever it measures on them,
the same way it fits the data. Every generator refuses holdout quarters.

(a) `phase_surrogates`: detrended block phase-randomised contenders with J held fixed
    (rungs 1-3). The returned panel is the original object, so J is bit-identical.
    - Each named contender is mapped to randomisation space. Positive slots (c, T) are
      logged, so the surrogate stays positive; an all-zero edge (w_ij = 0) is left alone.
    - It is detrended on its block's span (`detrend`: "linear", "constant", "none").
    - Its Fourier coefficients are multiplied by random phases exp(i psi_k), with the zero and
      Nyquist frequencies kept. The trend is added back and the transform undone.
    - A block shares one draw of psi across all its series: the 8 node series or 28 edge
      series of each contender, and all contenders of the block. Each series' periodogram and
      the cross-periodograms within a block are kept exactly (Prichard-Theiler). Coupling to
      the fixed J, and across blocks, is destroyed.
    - Default: one block of all named contenders, so every cross-correlation within X
      survives and only the coupling to J is destroyed (ruling R25).
    - A block whose members start in different quarters is randomised on its common span,
      from the latest first valid quarter of its members. In the surrogate, the earlier rows
      of the longer members are NaN and their `first_valid` moves to the block start. With
      the real contenders (1953Q3; gross_turnover_vol 1954Q1; credit_growth_3y 1956Q1), a
      block holding credit_growth_3y starts in 1956Q1. A fit on such a surrogate then runs
      from 1956Q1, not 1953Q3. So name only the contenders the statistic uses (`names`), or
      compare the statistic on the same sample.
(b) `iaaft_surrogates`: multivariate Prichard-Theiler IAAFT across (J, X) (Schreiber & Schmitz
    2000), for rung 4.
    - `names` is required (the rung-4 contenders). They and the 8 J series are taken on the
      common span of the named contenders (earlier contender rows become NaN as in (a); J
      before it is the original). They are mapped and
      detrended as in (a) and scaled to unit variance. Identical series (an edge contender
      equal on every edge, as 1/spread is with w = 1) are run once.
    - Start: a common-phase randomisation.
    - Iteration: impose each series' Fourier amplitudes with its original phases plus one
      rotation per frequency, the least-squares one, alpha_k = arg sum_m F_m,k conj(F0_m,k).
      Then rank-remap each series to its original values.
    - Stop when the ranks repeat or at `max_iter`.
    - The result keeps each series' value distribution exactly (of its residual when
      detrended), and its spectrum and the linear J-X cross-spectra approximately. It
      destroys nonlinear J-X structure.
    - J is replaced on the span and the slack column recomputed. The panel's rho, S and
      history are the original ones (fits read J and the contenders only).
(c) `sector_shuffle_surrogates`: one random non-identity permutation of the sector labels per
    surrogate, applied to every named contender (node columns; both axes of edge contenders).
    The contender set's `weights` is not permuted.
Extra (plan): `circular_block_surrogates` resamples the rows of J in circular blocks and holds
the contenders. It breaks J-X coupling and keeps the quarterly autocorrelation of J up to the
block length.

Raw and standardised contenders get the same draw (phases, permutation of residual values, or
sector permutation), so `raw` stays the affine image of `standardized`.

Test 3 baseline: `random_walk_forecaster`, the no-change random walk of J with Gaussian
increments. Their covariance is that of the quarterly changes of J on the information panel. It
has the forecaster signature of `forecast.rolling_forecasts`.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import NamedTuple

import numpy as np

from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.forecast import ExogenousForecast, gaussian_draws
from econostockes.discovery.panel import FIT_END, DiscoveryPanel, quarter_index

POSITIVE_SLOTS = ("c", "T")
DETRENDS = ("linear", "constant", "none")
N_SECTORS = 8

__all__ = ["DETRENDS", "NullTest", "POSITIVE_SLOTS", "Surrogate", "circular_block_surrogates",
           "iaaft_surrogates", "null_test", "phase_surrogates", "random_walk_forecaster",
           "sector_shuffle_surrogates"]


class Surrogate(NamedTuple):
    panel: DiscoveryPanel
    contenders: ContenderSet


# --- shared checks and transforms ---------------------------------------------------------------

def _check(panel: DiscoveryPanel, contenders: ContenderSet, n_surrogates: int) -> None:
    last = quarter_index(FIT_END)
    if any(quarter_index(q) > last for q in [*panel.quarters, *contenders.quarters]):
        raise RuntimeError(f"panel holds holdout quarters (after {FIT_END}); surrogates use the "
                           "fit window only")
    if list(contenders.quarters) != list(panel.quarters):
        raise ValueError("contenders and panel are on different quarters")
    if n_surrogates < 1:
        raise ValueError("n_surrogates must be >= 1")


def _names(contenders: ContenderSet, names) -> list[str]:
    names = list(contenders) if names is None else list(names)
    missing = [k for k in names if k not in contenders.standardized]
    if missing or len(set(names)) != len(names):
        raise ValueError(f"unknown or repeated contenders: {missing or names}")
    return names


def _start(contenders: ContenderSet, name: str) -> int:
    return contenders.quarters.index(contenders.first_valid[name])


def _to_channels(x: np.ndarray) -> np.ndarray:
    """(L, n) node series as they are; (L, n, n) edge series as their (L, n (n-1) / 2) upper pairs."""
    if x.ndim == 2:
        return x
    i, j = np.triu_indices(x.shape[1], 1)
    return x[:, i, j]


def _from_channels(x: np.ndarray, ch: np.ndarray) -> np.ndarray:
    if x.ndim == 2:
        return ch
    i, j = np.triu_indices(x.shape[1], 1)
    out = x.copy()
    out[:, i, j] = ch
    out[:, j, i] = ch
    return out


def _trend(y: np.ndarray, detrend: str) -> np.ndarray:
    if detrend == "none":
        return np.zeros_like(y)
    if detrend == "constant":
        return np.broadcast_to(y.mean(axis=0), y.shape).copy()
    X = np.column_stack([np.ones(len(y)), np.arange(len(y), dtype=float)])
    return X @ np.linalg.lstsq(X, y, rcond=None)[0]


class _Prepared(NamedTuple):
    resid: np.ndarray       # (L, m) channels in randomisation space, detrended
    trend: np.ndarray
    active: np.ndarray      # (m,) False for all-zero channels of a positive slot
    positive: bool
    channels: np.ndarray    # the original channels


def _prepare(ch: np.ndarray, positive: bool, detrend: str) -> _Prepared:
    active = np.ones(ch.shape[1], dtype=bool)
    y = ch
    if positive:
        zero = (ch == 0).all(axis=0)
        if not ((ch > 0).all(axis=0) | zero).all():
            raise ValueError("a c or T contender has zero or negative values on its valid span")
        active = ~zero
        y = np.log(np.where(active, ch, 1.0))
    trend = _trend(y, detrend)
    return _Prepared((y - trend) * active, trend, active, positive, ch)


def _restore(prep: _Prepared, resid: np.ndarray) -> np.ndarray:
    y = prep.trend + resid
    if prep.positive:
        y = np.exp(y)
    return np.where(prep.active, y, prep.channels)


class _Group(NamedTuple):
    """Named contenders on their common span [start:], stacked as channels, per store."""

    names: list[str]
    start: int
    preps: dict             # store -> list of _Prepared, one per name

    def resid(self, store: str) -> np.ndarray:
        return np.hstack([p.resid for p in self.preps[store]])

    def arrays(self, contenders: ContenderSet, store: str, resid: np.ndarray) -> dict:
        out, col = {}, 0
        for name, prep in zip(self.names, self.preps[store]):
            m = prep.resid.shape[1]
            x = np.asarray(getattr(contenders, store)[name], dtype=float)
            full = x.copy()
            full[:self.start] = np.nan
            full[self.start:] = _from_channels(x[self.start:], _restore(prep, resid[:, col:col + m]))
            out[name] = full
            col += m
        return out

    def first_valid(self, contenders: ContenderSet) -> dict:
        return dict.fromkeys(self.names, contenders.quarters[self.start])


def _group(contenders: ContenderSet, names: list[str], detrend: str) -> _Group:
    if not names:
        raise ValueError("name at least one contender")
    start = max(_start(contenders, k) for k in names)
    preps = {}
    for store in ("standardized", "raw"):
        preps[store] = [
            _prepare(_to_channels(np.asarray(getattr(contenders, store)[k], dtype=float)[start:]),
                     contenders.slots[k] in POSITIVE_SLOTS, detrend)
            for k in names]
    return _Group(names, start, preps)


def _with(contenders: ContenderSet, standardized: dict, raw: dict,
          first_valid: dict | None = None) -> ContenderSet:
    return replace(contenders, standardized={**contenders.standardized, **standardized},
                   raw={**contenders.raw, **raw},
                   first_valid={**contenders.first_valid, **(first_valid or {})})


def _check_detrend(detrend: str) -> None:
    if detrend not in DETRENDS:
        raise ValueError(f"detrend must be one of {DETRENDS}")


# --- (a) phase surrogates -----------------------------------------------------------------------

def _random_phases(L: int, rng: np.random.Generator) -> np.ndarray:
    psi = rng.uniform(0.0, 2 * np.pi, L // 2 + 1)
    psi[0] = 0.0
    if L % 2 == 0:
        psi[-1] = 0.0
    return np.exp(1j * psi)


def _rotate(R: np.ndarray, phases: np.ndarray) -> np.ndarray:
    return np.fft.irfft(np.fft.rfft(R, axis=0) * phases[:, None], n=len(R), axis=0)


def phase_surrogates(panel: DiscoveryPanel, contenders: ContenderSet, *, n_surrogates: int,
                     rng: np.random.Generator, detrend: str, names: Sequence[str] | None = None,
                     blocks: Sequence[Sequence[str]] | None = None) -> list[Surrogate]:
    """(a) J fixed; the named contenders (default all) phase-randomised in `blocks` (default
    one block of all of them)."""
    _check(panel, contenders, n_surrogates)
    _check_detrend(detrend)
    names = _names(contenders, names)
    blocks = [list(names)] if blocks is None else [list(b) for b in blocks]
    flat = [k for b in blocks for k in b]
    if sorted(flat) != sorted(names):
        raise ValueError("blocks must partition the named contenders")
    groups = [_group(contenders, b, detrend) for b in blocks]
    first_valid = {k: v for g in groups for k, v in g.first_valid(contenders).items()}
    resid = [{s: g.resid(s) for s in ("standardized", "raw")} for g in groups]
    out = []
    for _ in range(n_surrogates):
        std, raw = {}, {}
        for g, r in zip(groups, resid):
            phases = _random_phases(len(r["standardized"]), rng)
            std.update(g.arrays(contenders, "standardized", _rotate(r["standardized"], phases)))
            raw.update(g.arrays(contenders, "raw", _rotate(r["raw"], phases)))
        out.append(Surrogate(panel, _with(contenders, std, raw, first_valid)))
    return out


# --- (b) multivariate IAAFT ---------------------------------------------------------------------

def _remap(s: np.ndarray, order: np.ndarray) -> np.ndarray:
    """Row indices into the original columns that give s's ranks with the original values."""
    ranks = np.argsort(np.argsort(s, axis=0, kind="stable"), axis=0, kind="stable")
    return np.take_along_axis(order, ranks, axis=0)


def _iaaft_indices(R: np.ndarray, rng: np.random.Generator, max_iter: int) -> np.ndarray:
    """(L, M) indices idx with take_along_axis(R, idx) the multivariate IAAFT surrogate.

    Identical columns (an edge contender with the same series on every edge) are run once, so
    each distinct series weighs once in the common phase rotation, and they stay identical.
    """
    sd = R.std(axis=0)
    Rn = R / np.where(sd > 0, sd, 1.0)
    Rn, inverse = np.unique(Rn, axis=1, return_inverse=True)
    return _iaaft_unique(Rn, rng, max_iter)[:, inverse.ravel()]


def _iaaft_unique(Rn: np.ndarray, rng: np.random.Generator, max_iter: int) -> np.ndarray:
    L = len(Rn)
    order = np.argsort(Rn, axis=0, kind="stable")
    F0 = np.fft.rfft(Rn, axis=0)
    amp, phase0 = np.abs(F0), np.angle(F0)
    idx = _remap(_rotate(Rn, _random_phases(L, rng)), order)
    for _ in range(max_iter):
        F = np.fft.rfft(np.take_along_axis(Rn, idx, axis=0), axis=0)
        alpha = np.angle((F * np.conj(F0)).sum(axis=1))
        alpha[0] = 0.0
        if L % 2 == 0:
            alpha[-1] = 0.0
        target = np.fft.irfft(amp * np.exp(1j * (phase0 + alpha[:, None])), n=L, axis=0)
        new = _remap(target, order)
        if np.array_equal(new, idx):
            break
        idx = new
    return idx


def iaaft_surrogates(panel: DiscoveryPanel, contenders: ContenderSet, *, n_surrogates: int,
                     rng: np.random.Generator, detrend: str, names: Sequence[str],
                     max_iter: int = 1000) -> list[Surrogate]:
    """(b) J and the named contenders (required) as one multivariate IAAFT on their common span."""
    _check(panel, contenders, n_surrogates)
    _check_detrend(detrend)
    if names is None:
        raise ValueError("name the contenders of the rung-4 fit (names is required)")
    names = _names(contenders, names)
    group = _group(contenders, names, detrend)
    s = group.start
    J = np.asarray(panel.J, dtype=float)
    prep_J = _prepare(J[s:, :N_SECTORS], False, detrend)
    R = np.hstack([prep_J.resid, group.resid("standardized")])
    R_raw = group.resid("raw")
    out = []
    for _ in range(n_surrogates):
        idx = _iaaft_indices(R, rng, max_iter)
        new = np.take_along_axis(R, idx, axis=0)
        new_raw = np.take_along_axis(R_raw, idx[:, N_SECTORS:], axis=0)
        J_new = J.copy()
        J_new[s:, :N_SECTORS] = _restore(prep_J, new[:, :N_SECTORS])
        J_new[:, N_SECTORS] = -J_new[:, :N_SECTORS].sum(axis=1)
        std = group.arrays(contenders, "standardized", new[:, N_SECTORS:])
        raw = group.arrays(contenders, "raw", new_raw)
        out.append(Surrogate(replace(panel, J=J_new),
                             _with(contenders, std, raw, group.first_valid(contenders))))
    return out


# --- (c) sector shuffles; circular block bootstrap ---------------------------------------------

def sector_shuffle_surrogates(panel: DiscoveryPanel, contenders: ContenderSet, *,
                              n_surrogates: int, rng: np.random.Generator,
                              names: Sequence[str] | None = None) -> list[Surrogate]:
    """(c) J fixed; one non-identity sector permutation per surrogate for all named contenders."""
    _check(panel, contenders, n_surrogates)
    names = _names(contenders, names)
    n = len(panel.sectors)
    out = []
    for _ in range(n_surrogates):
        perm = rng.permutation(n)
        while (perm == np.arange(n)).all():
            perm = rng.permutation(n)

        def shuffled(x):
            x = np.asarray(x)[:, perm]
            return x[:, :, perm] if x.ndim == 3 else x

        std = {k: shuffled(contenders.standardized[k]) for k in names}
        raw = {k: shuffled(contenders.raw[k]) for k in names}
        out.append(Surrogate(panel, _with(contenders, std, raw)))
    return out


def circular_block_surrogates(panel: DiscoveryPanel, contenders: ContenderSet, *,
                              n_surrogates: int, block_len: int,
                              rng: np.random.Generator) -> list[Surrogate]:
    """Contenders fixed; the rows of J resampled in circular blocks of `block_len` quarters."""
    _check(panel, contenders, n_surrogates)
    T = len(panel.quarters)
    if not 1 <= block_len <= T:
        raise ValueError("block_len must be between 1 and the number of quarters")
    J = np.asarray(panel.J, dtype=float)
    out = []
    for _ in range(n_surrogates):
        starts = rng.integers(0, T, size=-(-T // block_len))
        rows = ((starts[:, None] + np.arange(block_len)) % T).ravel()[:T]
        J_new = J.copy()
        J_new[:, :N_SECTORS] = J[rows, :N_SECTORS]
        J_new[:, N_SECTORS] = -J_new[:, :N_SECTORS].sum(axis=1)
        out.append(Surrogate(replace(panel, J=J_new), contenders))
    return out


# --- the decision against the null --------------------------------------------------------------

@dataclass(frozen=True)
class NullTest:
    """observed beats the null when it exceeds the `quantile` of the null statistics.

    p_value = (1 + #{null >= observed}) / (n + 1), the rank p-value.
    """

    observed: float
    threshold: float
    quantile: float
    p_value: float
    n: int
    beats: bool


def null_test(observed: float, null_statistics, *, quantile: float) -> NullTest:
    null = np.asarray(null_statistics, dtype=float).ravel()
    if not 0 < quantile < 1:
        raise ValueError("quantile must be in (0, 1)")
    if len(null) == 0 or not np.isfinite(null).all() or not np.isfinite(observed):
        raise ValueError("need finite observed and null statistics")
    threshold = float(np.quantile(null, quantile))
    return NullTest(observed=float(observed), threshold=threshold, quantile=float(quantile),
                    p_value=float((1 + (null >= observed).sum()) / (len(null) + 1)),
                    n=len(null), beats=bool(observed > threshold))


# --- the random-walk forecast baseline ----------------------------------------------------------

def random_walk_forecaster(info: DiscoveryPanel, exog: ExogenousForecast,
                           rng: np.random.Generator) -> np.ndarray:
    """(n_paths, H, 8): J_t0 plus Gaussian increments with the covariance of Delta J on `info`."""
    J = np.asarray(info.J[:, :N_SECTORS], dtype=float)
    if len(J) < 3:
        raise ValueError("need at least 3 quarters for the increment covariance")
    cov = np.cov(np.diff(J, axis=0), rowvar=False)
    steps = gaussian_draws(cov, (exog.n_paths, exog.horizon), rng)
    return J[-1] + np.cumsum(steps, axis=1)
