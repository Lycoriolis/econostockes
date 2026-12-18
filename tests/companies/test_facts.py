import json
import math
import pathlib
import zipfile
from datetime import date

import numpy as np
import pytest

from econostockes.companies.facts import (
    STOCKS,
    TAGS,
    FactTable,
    annual_facts,
    annual_periods,
    extract_all,
    fiscal_year_label,
    tag_choices,
)

FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text())


def company(cik=9, **tags):
    """A companyfacts dict from tag -> list of USD entries."""
    return {"cik": cik, "entityName": "Inline Co",
            "facts": {"us-gaap": {t: {"label": t, "description": "", "units": {"USD": e}}
                                  for t, e in tags.items()}}}


def dur(start, end, val, filed, form="10-K"):
    return {"start": start, "end": end, "val": val, "accn": f"acc-{filed}", "fy": 0, "fp": "FY",
            "form": form, "filed": filed}


def inst(end, val, filed, form="10-K"):
    return {"end": end, "val": val, "accn": f"acc-{filed}", "fy": 0, "fp": "FY", "form": form,
            "filed": filed}


# ---- the brief's tests ---------------------------------------------------------------------

def test_fiscal_year_label():
    assert fiscal_year_label(date(2022, 12, 31)) == 2022
    assert fiscal_year_label(date(2023, 1, 28)) == 2022     # January end -> previous year
    assert fiscal_year_label(date(2023, 5, 31)) == 2022
    assert fiscal_year_label(date(2023, 6, 30)) == 2023


def test_restatement_does_not_rewrite_first_report():
    f = annual_facts(load_fixture("restated.json"))   # FY2020 assets 100 in 10-K filed 2021, 90 in 10-K filed 2022
    assert f["assets"][2020].value == 100.0
    assert f["assets"][2020].filed == date(2021, 2, 20)
    assert f["cfo"][2020].value == 15.0
    assert f["assets"][2021].value == 120.0


def test_quarterly_and_ytd_durations_are_ignored():
    f = annual_facts(load_fixture("quarterly.json"))   # only 91- and 273-day facts for cff
    assert 2021 not in f["cff"]
    assert f["cff"][2020].value == -2.0


def test_tag_fallback_order_and_flag():
    f = annual_facts(load_fixture("continuing_only.json"))
    assert f["cff"][2019].continuing_fallback is True
    assert f["cff"][2019].value == -6.0
    assert f["cff"][2019].tag == "NetCashProvidedByUsedInFinancingActivitiesContinuingOperations"
    assert f["cff"][2018].continuing_fallback is False      # total wins when reported
    assert f["cff"][2018].value == -5.0
    assert f["cff_cont"][2018].value == -4.0


def test_fiscal_year_collision_keeps_later_period():
    # two annual periods labelled 2018, both first filed in the same 10-K (ruling R7)
    f = annual_facts(load_fixture("fy_change.json"))
    assert f["assets"][2018].end == date(2018, 12, 31)
    assert f["assets"][2018].value == 115.0 and f["assets"][2018].collision
    assert f["cfo"][2018].end == date(2018, 12, 31)
    assert f["cfo"][2018].value == 12.0 and f["cfo"][2018].collision
    assert f["assets"][2017].value == 100.0 and not f["assets"][2017].collision


def test_first_filed_wins_10k_and_10ka():
    f = annual_facts(load_fixture("amended.json"))
    assert f["op_income"][2017].form == "10-K"
    assert f["op_income"][2017].value == 50.0
    assert f["revenue"][2017].form == "10-K/A"
    assert f["revenue"][2017].value == 500.0                 # the earliest 10-K/A
    assert f["revenues_for_oi"][2017].value == 500.0


def test_non_usd_units_are_ignored():
    f = annual_facts(load_fixture("eur_only.json"))
    assert 2017 not in f["revenue"]
    assert 2017 not in f["assets"]
    assert f["op_income"][2017].value == 30.0


def test_earlier_10ka_beats_later_10k_comparative():
    # ruling R6: a 2024 10-K comparative never rewrites the FY2017 value first filed in 2019
    f = annual_facts(company(CostsAndExpenses=[
        dur("2017-01-01", "2017-12-31", 440, "2024-02-28", form="10-K"),
        dur("2017-01-01", "2017-12-31", 450, "2019-05-01", form="10-K/A")]))
    fact = f["costs_and_expenses"][2017]
    assert (fact.value, fact.form, fact.filed) == (450.0, "10-K/A", date(2019, 5, 1))


def test_same_day_10k_beats_10ka():
    f = annual_facts(company(CostsAndExpenses=[
        dur("2017-01-01", "2017-12-31", 450, "2018-03-01", form="10-K/A"),
        dur("2017-01-01", "2017-12-31", 440, "2018-03-01", form="10-K")]))
    assert (f["costs_and_expenses"][2017].value, f["costs_and_expenses"][2017].form) == (440.0, "10-K")


def test_collision_first_filed_period_wins_for_flows():
    # reviewer's probe (ruling R7): FY2022 CFO 11 from the 2022-08-30 10-K is not rewritten by
    # the recast Dec-2022 period first filed on 2024-02-28
    f = annual_facts(load_fixture("fy_recast.json"))
    assert (f["cfo"][2022].value, f["cfo"][2022].end) == (11.0, date(2022, 6, 30))
    assert f["cfo"][2022].filed == date(2022, 8, 30) and f["cfo"][2022].collision
    assert f["cfo"][2023].value == 13.0 and not f["cfo"][2023].collision


def test_collision_first_filed_period_wins_for_instants():
    f = annual_facts(load_fixture("fy_recast.json"))
    assert (f["assets"][2022].value, f["assets"][2022].end) == (110.0, date(2022, 6, 30))
    assert f["assets"][2021].value == 100.0 and f["assets"][2023].value == 130.0


def test_collision_in_one_filing_keeps_later_period():
    f = annual_facts(company(
        OperatingIncomeLoss=[dur("2017-07-01", "2018-06-30", 1, "2019-03-01"),
                             dur("2018-01-01", "2018-12-31", 2, "2019-03-01")],
        Assets=[inst("2018-06-30", 10, "2019-03-01"), inst("2018-12-31", 20, "2019-03-01")]))
    assert (f["op_income"][2018].value, f["assets"][2018].value) == (2.0, 20.0)
    assert annual_periods(company(
        OperatingIncomeLoss=[dur("2017-07-01", "2018-06-30", 1, "2019-03-01"),
                             dur("2018-01-01", "2018-12-31", 2, "2019-03-01")]))[2018].competing == 2


def test_one_period_per_fiscal_year_across_names():
    # Revenues exists only for the losing Dec-2022 period, so it is missing for 2022,
    # never taken from a different period than cfo and assets
    f = annual_facts(load_fixture("fy_recast.json"))
    assert 2022 not in f["revenue"] and f["revenue"][2023].value == 950.0
    for fx in sorted(FIXTURES.glob("*.json")):
        cj = json.loads(fx.read_text())
        periods, facts = annual_periods(cj), annual_facts(cj)
        for name, per in facts.items():
            for fy, fact in per.items():
                assert fact.end == periods[fy].end, (fx.name, name, fy)
                if name not in STOCKS:
                    assert (date.fromisoformat(next(
                        e["start"] for e in cj["facts"]["us-gaap"][fact.tag]["units"]["USD"]
                        if e.get("start") and e["end"] == fact.end.isoformat()
                        and float(e["val"]) == fact.value)) == periods[fy].start), (fx.name, name)


def test_period_is_identified_by_end_date_start_mismatch_ignored():
    # ruling R9: a 52/53-week filer tags one filing's durations with starts a day apart
    cj = company(
        OperatingIncomeLoss=[dur("2018-12-30", "2019-12-28", 7, "2020-02-20")],
        NetCashProvidedByUsedInOperatingActivities=[
            dur("2018-12-29", "2019-12-28", 9, "2020-02-20")],
        NetCashProvidedByUsedInInvestingActivities=[
            dur("2018-12-30", "2019-12-28", -4, "2020-02-20")],
        Assets=[inst("2019-12-28", 100, "2020-02-20")])
    f, periods = annual_facts(cj), annual_periods(cj)
    assert (f["op_income"][2019].value, f["cfo"][2019].value, f["cfi"][2019].value,
            f["assets"][2019].value) == (7.0, 9.0, -4.0, 100.0)
    assert periods[2019].competing == 1 and not f["cfo"][2019].collision
    assert periods[2019].end == date(2019, 12, 28)
    assert periods[2019].start == date(2018, 12, 29)      # earliest start on a same-filing tie


def test_start_mismatch_keeps_first_reported_duration_per_tag():
    # two qualifying durations of one tag ending on the same date: the first filed wins
    f = annual_facts(company(OperatingIncomeLoss=[
        dur("2018-12-29", "2019-12-28", 8, "2021-02-20"),
        dur("2018-12-30", "2019-12-28", 7, "2020-02-20")]))
    assert f["op_income"][2019].value == 7.0


# ---- further rules -------------------------------------------------------------------------

def test_tags_match_spec():
    assert set(TAGS) == {"assets", "cfi", "cfo", "cff", "cfi_cont", "cfo_cont", "cff_cont", "fx",
                         "dcash", "op_income", "revenues_for_oi", "costs_and_expenses",
                         "ltd_noncurrent", "debt_current", "ltd", "short_term_borrowings", "cash",
                         "revenue"}
    assert TAGS["assets"] == ("Assets",)
    assert TAGS["fx"] == (
        "EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "EffectOfExchangeRateOnCashAndCashEquivalents")
    assert TAGS["dcash"] == (
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecrease"
        "IncludingExchangeRateEffect",
        "CashAndCashEquivalentsPeriodIncreaseDecrease")
    assert TAGS["revenue"] == ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                               "RevenueFromContractWithCustomerIncludingAssessedTax",
                               "SalesRevenueNet", "SalesRevenueGoodsNet")
    assert TAGS["revenues_for_oi"] == ("Revenues",)
    assert tag_choices("cfi") == ("NetCashProvidedByUsedInInvestingActivities",
                                  "NetCashProvidedByUsedInInvestingActivitiesContinuingOperations")


@pytest.mark.parametrize("end,kept", [("2019-12-01", False), ("2019-12-02", True),
                                      ("2020-01-31", True), ("2020-02-01", False)])
def test_annual_span_is_335_to_395_days(end, kept):
    # 2019-01-01 + 334 days = 2019-12-01; + 395 days = 2020-01-31
    f = annual_facts(company(OperatingIncomeLoss=[dur("2019-01-01", end, 1.0, "2020-03-01")]))
    assert bool(f["op_income"]) is kept


def test_fallback_is_per_fiscal_year_in_spec_order():
    f = annual_facts(company(
        Revenues=[dur("2020-01-01", "2020-12-31", 10, "2021-03-01")],
        RevenueFromContractWithCustomerExcludingAssessedTax=[
            dur("2019-01-01", "2019-12-31", 20, "2020-03-01"),
            dur("2020-01-01", "2020-12-31", 21, "2021-03-01")],
        SalesRevenueNet=[dur("2019-01-01", "2019-12-31", 30, "2020-03-01"),
                         dur("2016-01-01", "2016-12-31", 31, "2017-03-01")],
        SalesRevenueGoodsNet=[dur("2016-01-01", "2016-12-31", 40, "2017-03-01")],
    ))
    rev = f["revenue"]
    assert (rev[2020].value, rev[2020].tag) == (10.0, "Revenues")
    assert (rev[2019].value, rev[2019].tag) == (20.0, TAGS["revenue"][1])
    assert (rev[2016].value, rev[2016].tag) == (31.0, "SalesRevenueNet")
    assert all(not v.continuing_fallback for v in rev.values())


def test_instants_need_an_annual_period_end():
    # restated.json has a 10-K instant at 2019-12-31 but no annual duration ending then
    f = annual_facts(load_fixture("restated.json"))
    assert 2019 not in f["assets"]
    g = annual_facts(company(Assets=[inst("2019-12-31", 5, "2020-03-01")]))
    assert g["assets"] == {}


def test_only_10k_forms_count():
    f = annual_facts(company(
        OperatingIncomeLoss=[dur("2019-01-01", "2019-12-31", 1, "2020-03-01", form="10-Q"),
                             dur("2018-01-01", "2018-12-31", 2, "2019-03-01", form="10-KT"),
                             dur("2017-01-01", "2017-12-31", 3, "2018-03-01", form="8-K")]))
    assert f["op_income"] == {}


def test_fy_and_fp_fields_are_ignored():
    entry = dur("2020-01-01", "2020-12-31", 7, "2021-03-01")
    entry.update(fy=2021, fp="Q3")
    f = annual_facts(company(OperatingIncomeLoss=[entry]))
    assert f["op_income"][2020].value == 7.0


def test_every_logical_name_is_present():
    f = annual_facts({"cik": 1, "facts": {}})
    assert set(f) == set(TAGS) and all(v == {} for v in f.values())


# ---- extract_all and FactTable ---------------------------------------------------------------

def build_zip(path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fx in sorted(FIXTURES.glob("*.json")):
            cj = json.loads(fx.read_text())
            zf.writestr(f"CIK{cj['cik']:010d}.json", json.dumps(cj))
    return path


def row(table, cik, fy):
    idx = np.flatnonzero((table.cik == cik) & (table.fy == fy))
    assert idx.size == 1
    return int(idx[0])


def test_extract_all_builds_table(tmp_path):
    t = extract_all(build_zip(tmp_path / "companyfacts.zip"))
    assert t.cik.dtype == np.int64 and t.fy.dtype == np.int32
    assert sorted(set(t.cik.tolist())) == [1001, 1002, 1003, 1004, 1005, 1006, 1007]
    r = row(t, 1001, 2020)
    assert t.values["assets"][r] == 100.0
    assert math.isnan(t.values["cff"][r]) and t.tag_used["cff"][r] == -1
    assert t.tag_used["assets"][r] == 0
    assert not np.any((t.cik == 1001) & (t.fy == 2019))       # no usable fact in 2019
    r = row(t, 1003, 2019)
    assert t.values["cff"][r] == -6.0 and t.tag_used["cff"][r] == 1
    assert t.continuing_fallback("cff")[r]
    assert not t.continuing_fallback("cff")[row(t, 1003, 2018)]
    assert t.collisions[row(t, 1004, 2018)] == 1              # one losing period
    assert t.collisions[row(t, 1004, 2019)] == 0
    assert t.period_end.dtype == np.dtype("datetime64[D]")
    r = row(t, 1007, 2022)
    assert t.period_start[r] == np.datetime64("2021-07-01")
    assert t.period_end[r] == np.datetime64("2022-06-30")
    assert (t.values["cfo"][r], t.values["assets"][r]) == (11.0, 110.0)
    assert math.isnan(t.values["revenue"][r]) and t.collisions[r] == 1
    assert np.all(np.diff(t.cik * 10_000 + t.fy) > 0)         # sorted, one row per company-year


def test_extract_all_ciks_filter(tmp_path):
    t = extract_all(build_zip(tmp_path / "cf.zip"), ciks={1003, 1005})
    assert set(t.cik.tolist()) == {1003, 1005}


def test_extract_all_never_writes_to_disk(tmp_path, monkeypatch):
    zpath = build_zip(tmp_path / "cf.zip")

    def refuse(*a, **k):
        raise AssertionError("zip members must not be extracted to disk")

    monkeypatch.setattr(zipfile.ZipFile, "extract", refuse)
    monkeypatch.setattr(zipfile.ZipFile, "extractall", refuse)
    opened = []
    real_open = zipfile.ZipFile.open

    def spy_open(self, name, *a, **k):
        opened.append(name.filename if isinstance(name, zipfile.ZipInfo) else name)
        return real_open(self, name, *a, **k)

    monkeypatch.setattr(zipfile.ZipFile, "open", spy_open)
    before = sorted(p.name for p in tmp_path.rglob("*"))
    t = extract_all(zpath)
    assert sorted(p.name for p in tmp_path.rglob("*")) == before
    assert len(opened) == len(list(FIXTURES.glob("*.json"))) and len(t.cik) > 0  # one per member


def test_fact_table_round_trip(tmp_path):
    t = extract_all(build_zip(tmp_path / "cf.zip"))
    t.save(tmp_path / "facts.npz")
    u = FactTable.load(tmp_path / "facts.npz")
    np.testing.assert_array_equal(t.cik, u.cik)
    np.testing.assert_array_equal(t.fy, u.fy)
    np.testing.assert_array_equal(t.collisions, u.collisions)
    np.testing.assert_array_equal(t.period_start, u.period_start)
    np.testing.assert_array_equal(t.period_end, u.period_end)
    assert set(u.values) == set(TAGS) == set(u.tag_used)
    for name in TAGS:
        np.testing.assert_array_equal(t.values[name], u.values[name])
        np.testing.assert_array_equal(t.tag_used[name], u.tag_used[name])


def test_empty_zip_gives_empty_table(tmp_path):
    with zipfile.ZipFile(tmp_path / "empty.zip", "w"):
        pass
    t = extract_all(tmp_path / "empty.zip")
    assert len(t) == 0 and t.values["assets"].shape == (0,)
