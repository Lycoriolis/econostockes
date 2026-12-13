"""Per-month fingerprint of the survival `books` arm (plan B pre-flight S6).

Hashes, every month, agent money, the firm each agent works for (`agent_firm`), firm type, firm cash, goods sold and every plan A
`SurvivalRecord` field (NaN-safe: NaN is hashed as a fixed token). Fields added by plan B are
excluded by name, so the fingerprint is the same before and after plan B with its switches off.
"""

import dataclasses
import hashlib
import math

import numpy as np
from econostockes.economy import run
from test_survival_helpers import CAPITAL_ARM, survival_economy

# Plan A's SurvivalRecord fields, in declaration order at 2a7f195.
PLAN_A_FIELDS = (
    "posted_wage", "vacancies", "hires", "draws", "injected", "equity", "buffer", "undrawn",
    "outlays", "reservation", "arrears", "searching_unemployed", "vacancies_total",
    "job_to_job", "arrears_quits", "foundings", "raises", "cuts", "recoveries",
    "firm_cash_gap", "u_star", "vu", "profit", "owner_spending", "investment",
    "nonowner_net_saving", "noncapitalist_revenue",
)
# The `books` arm of experiments/money/survival_a.py: layer 1 + adaptive u* + firm books, on the
# capital arm with exit_rule="books".
BOOKS_SWITCHES = dict(record_survival=True, posted_wage=True, wage_search=True,
                      vacancy_wages=True, u_star_rule="adaptive", firm_books=True)
BOOKS_ARM = dataclasses.replace(CAPITAL_ARM, exit_rule="books")


def _feed(h, a) -> None:
    arr = np.asarray(a)
    if arr.dtype.kind == "f":
        arr = np.where(np.isnan(arr), -1.2345e300, arr)
    h.update(np.ascontiguousarray(arr).tobytes())


def books_fingerprints(months: int = 36, seed: int = 0, **extra) -> list[str]:
    """One sha256 hex digest per month (cumulative), for `survival_economy(seed, ...)`."""
    e = survival_economy(seed, capital=BOOKS_ARM, **{**BOOKS_SWITCHES, **extra})
    h = hashlib.sha256()
    out = []
    for rec in run(e, months):
        for a in (rec.agent_money, rec.agent_firm,
                  rec.firm_type, rec.firm_cash, rec.firm_sold):
            _feed(h, a)
        s = rec.survival
        for name in PLAN_A_FIELDS:
            v = getattr(s, name)
            if isinstance(v, float) and math.isnan(v):
                v = -1.2345e300
            _feed(h, v)
        out.append(h.hexdigest())
    return out


def books_fingerprint(months: int = 36, seed: int = 0, **extra) -> str:
    return books_fingerprints(months, seed, **extra)[-1]
