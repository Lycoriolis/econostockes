"""Synthetic company panels for the Stage 19 model and inference tests (numpy only)."""
from __future__ import annotations

import numpy as np
import pytest

from econostockes.companies.panel import CompanyPanel

YEARS = tuple(range(2012, 2023))


def synthetic_panel(n_firms=400, *, years=YEARS, c=0.05, rho=0.4, gamma=0.3, beta=0.0,
                    theta=0.0, e_scale=0.05, year_sd=0.03, firm_sd=0.02, gap_share=0.0,
                    p_noise=False, seed=0) -> CompanyPanel:
    """A CompanyPanel with I = a_t + rho I_prev + gamma S_prev + g(c exp(-theta sigma) P) + e.

    g is the Forchheimer inverse with beta (the identity at beta = 0). The error has a
    company component (firm_sd) so that clustering matters. gap_share: share of companies
    whose coverage starts at a random later year (unequal year coverage). p_noise: P in the
    outcome is an independent draw, so the regressor P_prev carries no information.
    """
    rng = np.random.default_rng(seed)
    years = np.asarray(years)
    start = np.where(rng.random(n_firms) < gap_share,
                     rng.integers(0, len(years) - 2, n_firms), 0)
    cik = np.concatenate([np.full(len(years) - s, 1000 + i) for i, s in enumerate(start)])
    fy = np.concatenate([years[s:] for s in start])
    n = len(cik)
    firm_idx = cik - 1000
    a = dict(zip(years.tolist(), rng.normal(0.08, year_sd, len(years)).tolist()))
    p_firm = rng.normal(0, 0.06, n_firms)[firm_idx]
    p_prev = p_firm + rng.normal(0, 0.06, n)
    s_prev = 0.08 + 0.5 * p_prev + rng.normal(0, 0.04, n)
    i_prev = 0.08 + rng.normal(0, 0.05, n)
    sigma = np.abs(rng.normal(0.03, 0.02, n))
    p_used = rng.normal(0, 0.08, n) if p_noise else p_prev
    y = c * np.exp(-theta * sigma) * p_used
    if beta > 0:
        y = np.sign(y) * 2 * np.abs(y) / (1 + np.sqrt(1 + 4 * beta * np.abs(y)))
    e = rng.normal(0, firm_sd, n_firms)[firm_idx] + rng.normal(0, e_scale, n)
    outcome = np.array([a[t] for t in fy.tolist()]) + rho * i_prev + gamma * s_prev + y + e
    z = np.zeros(n)
    cols = {
        "cik": cik.astype(np.int64), "fy": fy.astype(np.int64),
        "sic": np.full(n, 3571, dtype=np.int32), "K_prev": np.full(n, 1e8),
        "I": outcome, "S": s_prev + rng.normal(0, 0.02, n), "J": rng.normal(0, 0.05, n),
        "R": p_prev + 0.1, "R_prev": p_prev + 0.1, "P_prev": p_prev, "I_prev": i_prev,
        "S_prev": s_prev, "sigma_prev": sigma, "log_K_prev": rng.normal(19, 1.5, n),
        "leverage_prev": rng.uniform(0, 0.6, n), "cash_prev": rng.uniform(0, 0.3, n),
        "sales_growth_prev": rng.normal(0.05, 0.15, n), "dK": rng.normal(0.05, 0.1, n),
        "identity_residual": z, "identity_ok": np.ones(n, dtype=bool),
        "continuing_fallback": np.zeros(n, dtype=bool), "is_fit": fy <= 2022,
        "holdout_set": np.where(fy <= 2022, "", "B").astype("<U1"),
        "common": np.ones(n, dtype=bool), "collisions": np.zeros(n, dtype=np.int64),
    }
    return CompanyPanel(**cols, tag_used={}, cut_points={}, median_R={}, exclusions={},
                        allow_holdout=True)


@pytest.fixture
def make_panel():
    return synthetic_panel
