"""Stage 19: annual XBRL facts as first reported, from SEC companyfacts.zip (spec 4.2-4.3).

Rules (spec 4.2, plan Task 2):
- A fact's period comes from its own start/end dates; the `fy`/`fp` fields describe the filing
  and are ignored.
- Flows: a us-gaap fact in unit USD from a 10-K or 10-K/A whose start-end span is 335-395 days.
- Stocks: a USD instant from a 10-K or 10-K/A, dated at the end of the company's annual period.
- As first reported: per (tag, period) the earliest-filed 10-K or 10-K/A, so no later filing
  ever rewrites an earlier year (ruling R6). On equal filing dates the 10-K is preferred, then
  the smaller accession.
- Fiscal year = calendar year of the period end; ends in January-May belong to the previous
  year.
- One annual period per (company, fiscal year), chosen once from the qualifying durations of
  all flow tags in TAGS (ruling R7): the period first filed earliest wins; when the competing
  periods were first filed on the same date, the period ending later wins. Every logical name
  takes its value from that period only (flows: a qualifying duration ending on its end date;
  stocks: the instant at its end), so one fiscal year never mixes period ends. Instants at
  other dates are not used.
- A period is identified by its end date (ruling R9): a flow tag matches any qualifying
  duration (335-395 days) ending on that date, whatever its start, because 52/53-week filers
  tag starts inconsistently (a day apart between tags of one filing).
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
    collision: bool = False      # another annual period of the company had the same label


@dataclasses.dataclass(frozen=True)
class AnnualPeriod:
    start: dt.date               # start of the period's first-reported flow fact (ruling R9)
    end: dt.date
    first_filed: dt.date         # earliest qualifying filing of any flow tag for this period
    competing: int               # number of qualifying annual periods with this label (>= 1)


def tag_choices(name: str) -> tuple[str, ...]:
    """Tags of a logical name in fallback order, as indexed by FactTable.tag_used."""
    return TAGS[name] + (TAGS[CONTINUING[name]] if name in CONTINUING else ())


def fiscal_year_label(end: dt.date) -> int:
    return end.year - 1 if end.month <= 5 else end.year


def _usd_entries(company_json: dict, tag: str) -> list[dict]:
    node = ((company_json.get("facts") or {}).get("us-gaap") or {}).get(tag) or {}
    return (node.get("units") or {}).get(UNIT) or []


def _first_reports(entries: list[dict], *, duration: bool) -> dict:
    """end date -> (rank, entry) for qualifying entries, keeping the first-reported one.

    Durations of 335-395 days and instants are both keyed by their end date; a duration's
    start is ignored (ruling R9). Rank orders earliest filed first, then 10-K before 10-K/A,
    then smallest accession (ruling R6).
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
        elif "start" in e:
            continue
        key = end
        rank = (dt.date.fromisoformat(e["filed"]), form != "10-K", str(e.get("accn", "")))
        if key not in best or rank < best[key][0]:
            best[key] = (rank, e)
    return best


def _choose_periods(flow_best: dict[str, dict]) -> dict[int, AnnualPeriod]:
    """Fiscal year -> the winning annual period (rulings R7, R9).

    Candidate periods are the end dates of qualifying flow durations. Rank: earliest first
    filing, then the later end, then the smaller first accession. The period's start is the
    start of its first-reported flow fact (the earliest start among equally ranked facts).
    """
    first: dict = {}
    for best in flow_best.values():
        for end, (rank, e) in best.items():
            cand = (rank, dt.date.fromisoformat(e["start"]))
            if end not in first or cand < first[end]:
                first[end] = cand
    groups: dict[int, list] = {}
    for end, (rank, start) in first.items():
        groups.setdefault(fiscal_year_label(end), []).append((start, end, rank))
    out = {}
    for fy, cands in sorted(groups.items()):
        start, end, rank = min(cands, key=lambda c: (c[2][0], -c[1].toordinal(), c[2][2]))
        out[fy] = AnnualPeriod(start=start, end=end, first_filed=rank[0], competing=len(cands))
    return out


def _annual(company_json: dict) -> tuple[dict[str, dict[int, Fact]], dict[int, AnnualPeriod]]:
    flow_best = {t: _first_reports(_usd_entries(company_json, t), duration=True)
                 for t in FLOW_TAGS}
    stock_best = {t: _first_reports(_usd_entries(company_json, t), duration=False)
                  for t in STOCK_TAGS}
    periods = _choose_periods(flow_best)
    out: dict[str, dict[int, Fact]] = {}
    for name in TAGS:
        merged: dict[int, Fact] = {}
        for fy, p in periods.items():
            for i, tag in enumerate(tag_choices(name)):
                hit = (stock_best if name in STOCKS else flow_best)[tag].get(p.end)
                if hit is not None:
                    rank, e = hit
                    merged[fy] = Fact(value=float(e["val"]), tag=tag, end=p.end, filed=rank[0],
                                      form=e["form"], continuing_fallback=i >= len(TAGS[name]),
                                      collision=p.competing > 1)
                    break
        out[name] = merged
    return out, periods


def annual_facts(company_json: dict) -> dict[str, dict[int, Fact]]:
    """Per logical name in TAGS, fiscal year -> the as-first-reported annual Fact."""
    return _annual(company_json)[0]


def annual_periods(company_json: dict) -> dict[int, AnnualPeriod]:
    """Fiscal year -> the company's annual period for that label (ruling R7)."""
    return _annual(company_json)[1]


@dataclasses.dataclass(frozen=True)
class FactTable:
    """One row per (cik, fiscal year) with an annual period (ruling R7).

    period_start, period_end: datetime64[D], the row's annual period (the start is that of its
    first-reported flow fact, ruling R9); every value in the row belongs to it.
    values[name]: float64, NaN when missing. tag_used[name]: int8 index into
    tag_choices(name), -1 when missing. collisions: per row, how many other qualifying annual
    periods had the same fiscal-year label and lost (0 in the usual case).
    """
    cik: np.ndarray
    fy: np.ndarray
    period_start: np.ndarray
    period_end: np.ndarray
    values: dict[str, np.ndarray]
    tag_used: dict[str, np.ndarray]
    collisions: np.ndarray

    def __len__(self) -> int:
        return len(self.cik)

    def continuing_fallback(self, name: str) -> np.ndarray:
        return self.tag_used[name] >= len(TAGS[name])

    def save(self, path) -> None:
        arrays = {"cik": self.cik, "fy": self.fy, "period_start": self.period_start,
                  "period_end": self.period_end, "collisions": self.collisions}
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
            return cls(cik=z["cik"], fy=z["fy"], period_start=z["period_start"],
                       period_end=z["period_end"], collisions=z["collisions"],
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
    spans: list[tuple[dt.date, dt.date]] = []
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
            facts, periods = _annual(company)
            del company
            for fy, p in periods.items():
                got = [facts[n].get(fy) for n in names]
                rows.append((cik, fy))
                spans.append((p.start, p.end))
                vals.append([np.nan if f is None else f.value for f in got])
                used.append([-1 if f is None else tag_choices(n).index(f.tag)
                             for n, f in zip(names, got)])
                coll.append(p.competing - 1)
    order = sorted(range(len(rows)), key=rows.__getitem__)
    cik_fy = np.array([rows[i] for i in order], dtype=np.int64).reshape(-1, 2)
    v = np.array([vals[i] for i in order], dtype=np.float64).reshape(-1, len(names))
    u = np.array([used[i] for i in order], dtype=np.int8).reshape(-1, len(names))
    if len(np.unique(cik_fy, axis=0)) != len(cik_fy):
        raise ValueError("a CIK appears in more than one zip member")
    return FactTable(cik=cik_fy[:, 0].copy(), fy=cik_fy[:, 1].astype(np.int32),
                     period_start=np.array([spans[i][0] for i in order], dtype="datetime64[D]"),
                     period_end=np.array([spans[i][1] for i in order], dtype="datetime64[D]"),
                     values={n: v[:, j].copy() for j, n in enumerate(names)},
                     tag_used={n: u[:, j].copy() for j, n in enumerate(names)},
                     collisions=np.array([coll[i] for i in order], dtype=np.int16))
