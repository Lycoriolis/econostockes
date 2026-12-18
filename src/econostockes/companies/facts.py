"""Stage 19: annual XBRL facts as first reported, from SEC companyfacts.zip (spec 4.2-4.3).

Rules (spec 4.2, plan Task 2):
- A fact's period comes from its own start/end dates; the `fy`/`fp` fields describe the filing
  and are ignored.
- Flows: a us-gaap fact in unit USD from a 10-K or 10-K/A whose start-end span is 335-395 days.
- Stocks: a USD instant from a 10-K or 10-K/A whose date equals the end of a qualifying annual
  duration of the same company (from any flow tag in TAGS). A company with no qualifying
  duration ending on a date has no usable instants at that date.
- As first reported: per (tag, period) the earliest-filed 10-K or 10-K/A, so no later filing
  ever rewrites an earlier year (ruling R6). On equal filing dates the 10-K is preferred, then
  the smaller accession.
- Fiscal year = calendar year of the period end; ends in January-May belong to the previous
  year. When two periods of one tag get the same label (a fiscal-year-end change), the period
  ending later is kept and the fact is marked as a collision.
- Within a logical name the first tag in fallback order that has the fiscal year wins. The
  total cash-flow names (cfi, cfo, cff) fall back last to their continuing-operations tag,
  and such facts carry continuing_fallback=True.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import json
import pathlib
import re
import zipfile

import numpy as np

TAGS: dict[str, tuple[str, ...]] = {
    "assets": ("Assets",),
    "cfi": ("NetCashProvidedByUsedInInvestingActivities",),
    "cfo": ("NetCashProvidedByUsedInOperatingActivities",),
    "cff": ("NetCashProvidedByUsedInFinancingActivities",),
    "cfi_cont": ("NetCashProvidedByUsedInInvestingActivitiesContinuingOperations",),
    "cfo_cont": ("NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",),
    "cff_cont": ("NetCashProvidedByUsedInFinancingActivitiesContinuingOperations",),
    "fx": ("EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
           "EffectOfExchangeRateOnCashAndCashEquivalents"),
    "dcash": ("CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecrease"
              "IncludingExchangeRateEffect",
              "CashAndCashEquivalentsPeriodIncreaseDecrease"),
    "op_income": ("OperatingIncomeLoss",),
    "revenues_for_oi": ("Revenues",),
    "costs_and_expenses": ("CostsAndExpenses",),
    "ltd_noncurrent": ("LongTermDebtNoncurrent",),
    "debt_current": ("DebtCurrent",),
    "ltd": ("LongTermDebt",),
    "short_term_borrowings": ("ShortTermBorrowings",),
    "cash": ("CashAndCashEquivalentsAtCarryingValue",),
    "revenue": ("Revenues",
                "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax",
                "SalesRevenueNet",
                "SalesRevenueGoodsNet"),
}
STOCKS = frozenset({"assets", "ltd_noncurrent", "debt_current", "ltd", "short_term_borrowings",
                    "cash"})
CONTINUING = {"cfi": "cfi_cont", "cfo": "cfo_cont", "cff": "cff_cont"}
FORMS = ("10-K", "10-K/A")
MIN_DAYS, MAX_DAYS = 335, 395
UNIT = "USD"
ALL_TAGS = frozenset(t for tags in TAGS.values() for t in tags)
FLOW_TAGS = frozenset(t for n, tags in TAGS.items() if n not in STOCKS for t in tags)
STOCK_TAGS = frozenset(t for n, tags in TAGS.items() if n in STOCKS for t in tags)
_MEMBER = re.compile(r"CIK(\d+)\.json$")


@dataclasses.dataclass(frozen=True)
class Fact:
    value: float
    tag: str
    end: dt.date
    filed: dt.date
    form: str
    continuing_fallback: bool
    collision: bool = False      # another annual period of this tag had the same fiscal year


def tag_choices(name: str) -> tuple[str, ...]:
    """Tags of a logical name in fallback order, as indexed by FactTable.tag_used."""
    return TAGS[name] + (TAGS[CONTINUING[name]] if name in CONTINUING else ())


def fiscal_year_label(end: dt.date) -> int:
    return end.year - 1 if end.month <= 5 else end.year


def _usd_entries(company_json: dict, tag: str) -> list[dict]:
    node = ((company_json.get("facts") or {}).get("us-gaap") or {}).get(tag) or {}
    return (node.get("units") or {}).get(UNIT) or []


def _first_reports(entries: list[dict], *, duration: bool) -> dict:
    """period key -> (rank, entry) for qualifying entries, keeping the first-reported one.

    Key is (start, end) for durations and end for instants. Rank orders earliest filed first,
    then 10-K before 10-K/A, then smallest accession (ruling R6).
    """
    best: dict = {}
    for e in entries:
        form = e.get("form")
        val = e.get("val")
        if form not in FORMS or isinstance(val, bool) or not isinstance(val, (int, float)):
            continue
        end = dt.date.fromisoformat(e["end"])
        if duration:
            if "start" not in e:
                continue
            start = dt.date.fromisoformat(e["start"])
            if not MIN_DAYS <= (end - start).days <= MAX_DAYS:
                continue
            key = (start, end)
        else:
            if "start" in e:
                continue
            key = end
        rank = (dt.date.fromisoformat(e["filed"]), form != "10-K", str(e.get("accn", "")))
        if key not in best or rank < best[key][0]:
            best[key] = (rank, e)
    return best


def _by_fiscal_year(best: dict, tag: str, *, duration: bool, allowed_ends=None
                    ) -> dict[int, Fact]:
    """Per fiscal year, the period ending latest (ties: the first-reported); collisions marked."""
    groups: dict[int, list] = {}
    for key, (rank, e) in best.items():
        end = key[1] if duration else key
        if allowed_ends is not None and end not in allowed_ends:
            continue
        groups.setdefault(fiscal_year_label(end), []).append((end, rank, e))
    out = {}
    for fy, cands in groups.items():
        end, rank, e = min(cands, key=lambda c: (-c[0].toordinal(), c[1]))
        out[fy] = Fact(value=float(e["val"]), tag=tag, end=end, filed=rank[0], form=e["form"],
                       continuing_fallback=False, collision=len(cands) > 1)
    return out


def annual_facts(company_json: dict) -> dict[str, dict[int, Fact]]:
    """Per logical name in TAGS, fiscal year -> the as-first-reported annual Fact."""
    per_tag: dict[str, dict[int, Fact]] = {}
    annual_ends: set[dt.date] = set()
    for tag in FLOW_TAGS:
        best = _first_reports(_usd_entries(company_json, tag), duration=True)
        annual_ends.update(end for _, end in best)
        per_tag[tag] = _by_fiscal_year(best, tag, duration=True)
    for tag in STOCK_TAGS:
        best = _first_reports(_usd_entries(company_json, tag), duration=False)
        per_tag[tag] = _by_fiscal_year(best, tag, duration=False, allowed_ends=annual_ends)

    out: dict[str, dict[int, Fact]] = {}
    for name in TAGS:
        merged: dict[int, Fact] = {}
        for i, tag in enumerate(tag_choices(name)):
            fallback = i >= len(TAGS[name])
            for fy, fact in per_tag[tag].items():
                if fy not in merged:
                    merged[fy] = dataclasses.replace(fact, continuing_fallback=fallback)
        out[name] = dict(sorted(merged.items()))
    return out


@dataclasses.dataclass(frozen=True)
class FactTable:
    """One row per (cik, fiscal year) with at least one annual fact.

    values[name]: float64, NaN when missing. tag_used[name]: int8 index into tag_choices(name),
    -1 when missing. collisions: per row, how many logical names took their value from a fiscal
    year that had more than one annual period (the later one kept).
    """
    cik: np.ndarray
    fy: np.ndarray
    values: dict[str, np.ndarray]
    tag_used: dict[str, np.ndarray]
    collisions: np.ndarray

    def __len__(self) -> int:
        return len(self.cik)

    def continuing_fallback(self, name: str) -> np.ndarray:
        return self.tag_used[name] >= len(TAGS[name])

    def save(self, path) -> None:
        arrays = {"cik": self.cik, "fy": self.fy, "collisions": self.collisions}
        for name in TAGS:
            arrays[f"value__{name}"] = self.values[name]
            arrays[f"tag_used__{name}"] = self.tag_used[name]
            arrays[f"tags__{name}"] = np.array(tag_choices(name))
        np.savez_compressed(path, **arrays)

    @classmethod
    def load(cls, path) -> FactTable:
        with np.load(path, allow_pickle=False) as z:
            for name in TAGS:
                if tuple(z[f"tags__{name}"].tolist()) != tag_choices(name):
                    raise ValueError(f"{path}: tags of {name!r} differ from facts.TAGS")
            return cls(cik=z["cik"], fy=z["fy"], collisions=z["collisions"],
                       values={n: z[f"value__{n}"] for n in TAGS},
                       tag_used={n: z[f"tag_used__{n}"] for n in TAGS})


def _keep_tags(company_json: dict) -> dict:
    """Drop everything but the us-gaap tags in TAGS."""
    gaap = (company_json.get("facts") or {}).get("us-gaap") or {}
    return {"cik": company_json.get("cik"),
            "facts": {"us-gaap": {t: v for t, v in gaap.items() if t in ALL_TAGS}}}


def extract_all(zip_path, *, ciks: set[int] | None = None) -> FactTable:
    """Read companyfacts.zip one member at a time (never extracted to disk) into a FactTable."""
    names = list(TAGS)
    rows: list[tuple[int, int]] = []
    vals: list[list[float]] = []
    used: list[list[int]] = []
    coll: list[int] = []
    with zipfile.ZipFile(pathlib.Path(zip_path)) as zf:
        for info in zf.infolist():
            if info.is_dir() or not info.filename.endswith(".json"):
                continue
            m = _MEMBER.search(info.filename)
            if m and ciks is not None and int(m.group(1)) not in ciks:
                continue
            with zf.open(info) as fh:
                company = _keep_tags(json.load(fh))
            if company["cik"] is None and m is None:
                raise ValueError(f"{info.filename}: no CIK in the member name or its JSON")
            cik = int(company["cik"]) if company["cik"] is not None else int(m.group(1))
            if ciks is not None and cik not in ciks:
                continue
            facts = annual_facts(company)
            del company
            for fy in sorted({fy for per in facts.values() for fy in per}):
                got = [facts[n].get(fy) for n in names]
                rows.append((cik, fy))
                vals.append([np.nan if f is None else f.value for f in got])
                used.append([-1 if f is None else tag_choices(n).index(f.tag)
                             for n, f in zip(names, got)])
                coll.append(sum(f is not None and f.collision for f in got))
    order = sorted(range(len(rows)), key=rows.__getitem__)
    cik_fy = np.array([rows[i] for i in order], dtype=np.int64).reshape(-1, 2)
    v = np.array([vals[i] for i in order], dtype=np.float64).reshape(-1, len(names))
    u = np.array([used[i] for i in order], dtype=np.int8).reshape(-1, len(names))
    if len(np.unique(cik_fy, axis=0)) != len(cik_fy):
        raise ValueError("a CIK appears in more than one zip member")
    return FactTable(cik=cik_fy[:, 0].copy(), fy=cik_fy[:, 1].astype(np.int32),
                     values={n: v[:, j].copy() for j, n in enumerate(names)},
                     tag_used={n: u[:, j].copy() for j, n in enumerate(names)},
                     collisions=np.array([coll[i] for i in order], dtype=np.int16))
