"""Measures of firms, computed from month records: size, exit, concentration, labour's share.

All functions are pure and read only `MonthRecord` fields. A firm is identified by its head: the
agent whose `firm_type` is one of `FIRM_TYPES` (capitalist, co-operative, state). A public
employer (`PUBLIC`, under `public_finance`) makes no goods and is not a firm here; public
employment is measured by `survival_measures.public_shares`. A one-person co-op (its head alone,
after the staff have quit) is a firm, and the record shows it, since `agent_firm` of any head is
the head itself.
"""

import math
from collections.abc import Sequence

import numpy as np

from .record import MonthRecord
from .system import CAPITALIST, COOPERATIVE, STATE

FIRM_TYPES = (CAPITALIST, COOPERATIVE, STATE)
_TYPE_NAMES = ((CAPITALIST, "capitalist"), (COOPERATIVE, "cooperative"), (STATE, "state"))


def _heads(record: MonthRecord) -> np.ndarray:
    return np.flatnonzero(np.isin(record.firm_type, FIRM_TYPES))


def _people_per_head(record: MonthRecord) -> np.ndarray:
    """For every agent index, the number of agents whose `agent_firm` is that agent (head
    included). Zero for agents that head no firm."""
    members = record.agent_firm[record.agent_firm >= 0]
    return np.bincount(members, minlength=len(record.agent_firm))


def _working_people(record: MonthRecord, heads: np.ndarray) -> np.ndarray:
    """People working in each firm of `heads`, its producers. With a survival part in the
    record, the model's own count (`SurvivalRecord.producers`: staff, plus the head where the
    head works, a working owner included). Without one (the base model), staff plus the head
    unless the firm is capitalist (a capitalist owner does not produce; co-op members, and
    state managers, do), counted from `agent_firm`."""
    if record.survival is not None:
        return record.survival.producers[heads]
    people = _people_per_head(record)[heads]
    return people - (record.firm_type[heads] == CAPITALIST)


def firm_producers(record: MonthRecord) -> tuple[np.ndarray, np.ndarray]:
    """(heads, producers of each head's firm), in head index order, firms without a producer
    included (`firm_sizes` leaves them out)."""
    heads = _heads(record)
    return heads, _working_people(record, heads)


def firm_sizes(record: MonthRecord) -> np.ndarray:
    """One size per firm with a producer, in head index order: the people working in the firm.

    That is the staff for a capitalist firm (plus the owner under `working_owner`), and the
    staff plus the head for a cooperative (the head is a member) and for a state firm (the head
    is a producing manager). A firm with no producer (a capitalist firm with no staff whose
    owner does not work in it) has no size.
    """
    sizes = firm_producers(record)[1]
    return sizes[sizes > 0]


def firm_exit_hazard(records: Sequence[MonthRecord]) -> float:
    """Firms present in a month and absent the next, over firm-months, pooled over consecutive
    pairs of `records`. A firm is present when its head has one of `FIRM_TYPES` (a public
    employer is not a firm); a head that founds a new firm after losing its old one within a
    month is not seen as an exit. `nan` if no firm is present in any month but the last."""
    if len(records) < 2:
        raise ValueError("records must contain at least two months")
    exits = firm_months = 0
    for before, after in zip(records[:-1], records[1:]):
        present = np.isin(before.firm_type, FIRM_TYPES)
        gone = present & ~np.isin(after.firm_type, FIRM_TYPES)
        exits += int(gone.sum())
        firm_months += int(present.sum())
    return exits / firm_months if firm_months else math.nan


def local_hhi(record: MonthRecord) -> np.ndarray:
    """Herfindahl index per market, `10_000 * sum of squared shares`, shape `(K,)`.

    Sellers are the agents with `firm_sold > 0`, including those whose firm ended before the
    record (their goods were sold all the same). A seller's sales are attributed to its home in
    the record: an agent holding goods cannot migrate and deaths keep the home, so that is the
    home at clearing. `nan` where nothing was sold."""
    k = len(record.price)
    sellers = np.flatnonzero(record.firm_sold > 0)
    home = record.agent_home[sellers]
    units = record.firm_sold[sellers].astype(float)
    sold = np.bincount(home, weights=units, minlength=k)
    squares = np.bincount(home, weights=units ** 2.0, minlength=k)
    out = np.full(k, np.nan)
    live = sold > 0
    out[live] = 10_000.0 * squares[live] / sold[live] ** 2
    return out


def labour_income_share(records: Sequence[MonthRecord]) -> float:
    """Wages plus cooperative member income over the value of goods sold, summed over `records`.

    The value of goods sold is the sum over markets of price times goods sold. It is used instead
    of `MonthRecord.revenue` because that field leaves out the revenue of cooperatives and state
    firms (it goes to firm cash), so with such firms the ratio to `revenue` would overstate
    labour's share; with only capitalist firms the two agree. Markets with no sale (price `nan`)
    add nothing. `nan` if nothing was sold."""
    if len(records) == 0:
        raise ValueError("records must not be empty")
    labour = value = 0.0
    for r in records:
        labour += int(r.wage_bill) + int(r.agent_member_income.sum())
        value += float(np.nansum(r.price * r.goods_sold))
    return labour / value if value > 0 else math.nan


def size_tail_exponent(sizes: np.ndarray, tail_fraction: float = 0.1) -> float:
    """Hill estimate of the exponent alpha in P(S > s) ~ s^(-alpha) for firm `sizes`, from the
    largest `ceil(tail_fraction * n)` sizes against the next one as threshold.

    The estimate is rough for integer sizes with many ties. Raises `ValueError` when every tail
    value equals the threshold (no spread above it)."""
    s = np.asarray(sizes, dtype=float)
    if s.ndim != 1 or s.size == 0 or not np.all(np.isfinite(s)) or np.any(s <= 0):
        raise ValueError("sizes must be a non-empty 1-D array of positive finite values")
    if not 0.0 < tail_fraction < 1.0:
        raise ValueError(f"tail_fraction must be in (0, 1), got {tail_fraction}")
    k = math.ceil(tail_fraction * s.size)
    if k >= s.size:
        raise ValueError("tail_fraction leaves no size as tail threshold (sizes too few)")
    ordered = np.sort(s)[::-1]
    log_excess = float(np.sum(np.log(ordered[:k] / ordered[k])))
    if log_excess <= 0:
        raise ValueError("sizes have no spread above the tail threshold")
    return k / log_excess


def type_shares(record: MonthRecord) -> dict[str, float]:
    """Share of employed people (staff and heads who work) in each firm type, keyed
    "capitalist", "cooperative", "state". A capitalist owner is counted only where it works
    (`working_owner`), a co-op member or state manager is. A public employer is not a firm
    here: public employment is `survival_measures.public_shares`'s `public_employment_share`.
    All `nan` when nobody is employed."""
    heads = _heads(record)
    people = _working_people(record, heads)
    counts = {name: int(people[record.firm_type[heads] == t].sum()) for t, name in _TYPE_NAMES}
    total = sum(counts.values())
    return {name: (c / total if total else math.nan) for name, c in counts.items()}
