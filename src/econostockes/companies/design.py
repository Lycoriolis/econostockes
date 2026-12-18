"""Stage 19 design constants (spec 4.4-4.6, 6.2, 7.2), fixed before any fit.

Holdout split (spec 7.2): a company is held out when
`int(sha256(f"{SALT}:{cik}").hexdigest(), 16) % 100 < HOLDOUT_SHARE`.
"""
from __future__ import annotations

import hashlib

DESIGN_VERSION = "stage19-1"
SALT = "econostockes-stage19-2026-12-18"
HOLDOUT_SHARE = 20                      # percent of companies held out
FIRST_TARGET_YEAR = 2012
FIT_YEARS = range(2012, 2023)           # fiscal years 2012-2022
HOLDOUT_YEARS = range(2023, 2026)       # fiscal years 2023-2025
MIN_ASSETS = 10_000_000                 # K_{t-1} in USD
EXCLUDED_SIC = ((6000, 6999), (4900, 4949))   # financials, utilities (inclusive ranges)
WINSOR = (0.01, 0.99)
SEEDS = {"cv": 19001, "perm": 19002, "gen": 19003}
N_FOLDS = 10
N_PERM = 1000
EFFECT_PER_SD = 0.01                    # c_min = EFFECT_PER_SD / sd(P)


def is_holdout_company(cik: int) -> bool:
    h = hashlib.sha256(f"{SALT}:{int(cik)}".encode()).hexdigest()
    return int(h, 16) % 100 < HOLDOUT_SHARE


def is_excluded_sic(sic: int) -> bool:
    return any(lo <= sic <= hi for lo, hi in EXCLUDED_SIC)
