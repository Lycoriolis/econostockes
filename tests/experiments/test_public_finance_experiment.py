"""Public finance, task 6: the public-finance measures (`survival_measures.public_shares` and
the measures that must see public employees, preflight S8, N15, N16) on hand-built records, and
the `experiments/money/public_finance.py` experiment (preflight S9)."""

import json
import math
import time
from types import SimpleNamespace

import numpy as np
import pytest
from econostockes import survival_measures as sm
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.record import WORKERS
from econostockes.system import PUBLIC
from experiments.money import public_finance as pf
from experiments.money import survival_b
from test_survival_measures import N, _owners, record

K = 2


def pub(**kw):
    """A `PublicRecord`-shaped namespace: every field 0 unless given (per node (K,))."""
    base = dict(ui_paid=0, assistance_paid=0, public_wages=0, purchases_paid=0,
                purchases_set_aside=0, shortfall=0, budget=0, ui_recipients=0,
                assist_recipients=0, public_employees=0,
                ui_months_left=np.zeros(N, dtype=np.int64),
                public_staff_by_node=np.zeros(K, dtype=np.int64),
                purchases_by_node=np.zeros(K, dtype=np.int64), intake=0, public_vacancies=0,
                public_vacancies_by_node=np.zeros(K, dtype=np.int64),
                public_wages_by_node=np.zeros(K, dtype=np.int64), public_hires=0,
                purchases_refunded=0, transfers=0, nonowner_taxes=0, ui_base_paid=0,
                ui_tax=0, ui_base_net_paid=0, budget_release_paid=0,
                ui_by_node=np.zeros(K, dtype=np.int64),
                assistance_by_node=np.zeros(K, dtype=np.int64))
    for k in ("purchases_by_node",):
        if k in kw:
            kw[k] = np.asarray(kw[k], dtype=np.int64)
    base.update(kw)
    return SimpleNamespace(**base)


def with_public(rec, public, heads=None, treasury=0, total_money=0, **survival):
    """`rec` with `public` attached, `heads` {public head: [its staff]} typed PUBLIC (the head
    and its staff class WORKERS, `agent_firm` the head, as `MonthRecord` builds it), the
    treasury, total money and extra survival fields."""
    rec.public = public
    rec.treasury = treasury
    rec.total_money = total_money
    for h, staff in (heads or {}).items():
        rec.firm_type[h] = PUBLIC
        for a in (h, *staff):
            rec.agent_firm[a] = h
            rec.agent_class[a] = WORKERS
    pool = dict(owner_spending=0, investment=0, government_spending=0, nonowner_net_saving=0)
    for k, v in {**pool, **survival}.items():
        setattr(rec.survival, k, v)
    return rec


def test_ui_base_paid_over_recipients_only():
    """S8: the replacement-rate bases sum over this month's UI recipients only; a rehired
    agent's stale `_ui_base` is never read."""
    from test_public_finance_benefits import isolate, make_firm, net, no_public, pf_economy

    e = pf_economy()
    isolate(e)
    no_public(e)
    make_firm(e, 0, [1, 2, 3])
    e._fire(0, 1, "layoff")
    e._fire(0, 2, "layoff")
    e._hire(0, 2)  # rehired: its base 50 is stale, no UI left
    assert e._ui_base[2] == 50 and e._ui_left[2] == 0
    e.treasury = 10**6
    e._public_finance_step()
    r = e._public_record()
    assert (r.ui_paid, r.ui_recipients, r.ui_base_paid) == (25, 1, 50)
    assert r.ui_tax == 25 - net(25) and r.ui_base_net_paid == net(50)


def test_public_employees_match_workers_of_public_heads():
    """`PublicRecord.public_employees` (from the public employers' staff lists) equals the
    agents of class WORKERS whose employer is a PUBLIC head plus the PUBLIC heads (who are
    WORKERS themselves), each month; so `public_employment_share` and `_employees` count the
    same public staff."""
    from test_public_finance_benefits import pf_economy

    e = pf_economy(0, n_agents=200, n_nodes=3)
    staffed = 0
    for _ in range(24):
        r = e.step_month()
        public = r.firm_type == PUBLIC
        emp = e.employer
        of_public = (r.agent_class == WORKERS) & (emp >= 0) & public[np.maximum(emp, 0)]
        assert (r.agent_class[public] == WORKERS).all()
        n = int(np.count_nonzero(of_public)) + int(np.count_nonzero(public))
        assert r.public.public_employees == n
        assert int(r.public.public_staff_by_node.sum()) == n
        on_record = (r.agent_firm >= 0) & public[np.maximum(r.agent_firm, 0)]
        assert int(np.count_nonzero(on_record & (r.agent_class == WORKERS))) == n
        staffed += int(np.count_nonzero(of_public))
    assert staffed > 0


# ----- public_shares: one synthetic test per measure ----------------------------------------


def test_public_shares_gdp_denominator():
    # GDP = final spending at markets with goods (`revenue`) + public wages (preflight S8)
    a = with_public(record(0, revenue=900), pub(ui_paid=10, assistance_paid=20,
                                                public_wages=100, purchases_by_node=[30, 20]))
    b = with_public(record(1, revenue=1900), pub(ui_paid=40, assistance_paid=0,
                                                 public_wages=100, purchases_by_node=[0, 0]))
    skipped = with_public(record(2, revenue=1), pub(ui_paid=10**6))
    s = sm.public_shares([skipped, a, b], 1)
    assert s["ui_gdp"] == pytest.approx((10 / 1000 + 40 / 2000) / 2)
    assert s["assistance_gdp"] == pytest.approx((20 / 1000 + 0) / 2)
    assert s["public_wages_gdp"] == pytest.approx((0.1 + 0.05) / 2)
    assert s["purchases_gdp"] == pytest.approx((50 / 1000 + 0) / 2)
    assert s["months"] == 2


def test_public_employment_share():
    # 3 capitalist staff (firm 0), public head 50 with staff 51, 52: 3 / 6 (managers counted)
    rec = with_public(record(0, {0: [10, 11, 12]}), pub(public_employees=3),
                      heads={50: [51, 52]})
    assert sm.public_shares([rec], 0)["public_employment_share"] == pytest.approx(0.5)


def test_replacement_rates_over_recipients():
    rec = with_public(record(0, revenue=100), pub(ui_paid=25, ui_recipients=1,
                                                  ui_base_paid=50, ui_tax=5,
                                                  ui_base_net_paid=35))
    none = with_public(record(1, revenue=100), pub())  # no recipient: left out
    s = sm.public_shares([rec, none], 0)
    assert s["replacement_gross"] == pytest.approx(0.5)
    assert s["replacement_net"] == pytest.approx(20 / 35)


def test_shortfall_treasury_vacancies_refunds():
    recs = [with_public(record(0), pub(shortfall=7, budget=100, public_vacancies=4,
                                       public_hires=2, purchases_paid=80,
                                       purchases_refunded=20), treasury=300),
            with_public(record(1), pub(shortfall=0, budget=0, public_vacancies=0,
                                       public_hires=0, purchases_paid=20), treasury=50)]
    s = sm.public_shares(recs, 0)
    assert s["shortfall_months"] == 1 and s["shortfall_share"] == pytest.approx(0.5)
    assert s["treasury_over_budget"] == pytest.approx(3.0)  # month 1: budget 0, left out
    assert s["public_vacancies"] == pytest.approx(2.0)
    assert s["public_hires"] == pytest.approx(1.0)
    assert s["purchases_refund_share"] == pytest.approx(20 / 100)
    assert math.isnan(s["treasury_share_of_money"])  # no total money given: left out


def test_treasury_share_of_money():
    """The final review's hoard measure: the treasury over total money, mean and max."""
    recs = [with_public(record(0), pub(), treasury=300, total_money=1000),
            with_public(record(1), pub(), treasury=100, total_money=1000),
            with_public(record(2), pub(), treasury=0, total_money=0)]  # left out
    s = sm.public_shares(recs, 0)
    assert s["treasury_share_of_money"] == pytest.approx(0.2)
    assert s["treasury_share_of_money_max"] == pytest.approx(0.3)


def test_narrative_pool_lines():
    # S_n = nonowner_net_saving + PW + T - X; profit = O + I + G + (PW + T - X) - S_n - noncap
    rec = with_public(record(0, profit=70, noncap=5),
                      pub(public_wages=100, transfers=30, nonowner_taxes=40,
                          purchases_by_node=[10, 0]),
                      owner_spending=50, investment=5, government_spending=10,
                      nonowner_net_saving=-10)
    s = sm.public_shares([rec], 0)
    assert s["narrative_saving"] == pytest.approx(80)
    assert s["narrative_public_net"] == pytest.approx(90)
    assert "narrative_gap" not in s  # it restates the pool identity (finding 3.10)


def test_public_shares_nan_without_public():
    s = sm.public_shares([record(0, revenue=10)], 0)
    assert s["months"] == 0 and math.isnan(s["ui_gdp"]) and math.isnan(s["replacement_net"])
    assert s["shortfall_months"] == 0


# ----- measures that see public employees (S8, N15, N16) ------------------------------------


def test_labour_force_u_counts_public_staff():
    # seekers 10; capitalist staff 20; public head 60 with 9 staff: 10 / (10 + 20 + 10)
    rec = with_public(record(0, {0: list(range(10, 30))}, seekers=10), pub(),
                      heads={60: list(range(61, 70))})
    assert sm.labour_force_u([rec], 0) == pytest.approx(0.25)


def test_job_to_job_counts_public_staff():
    rec = with_public(record(0, {0: [10, 11, 12]}, job_to_job=3), pub(), heads={60: [61, 62]})
    assert sm.job_to_job_rate([rec], 0) == pytest.approx(3 / 6)


def test_welfare_split_by_public_record():
    # N16: UI per UI recipient and assistance per recipient, each against the net wage (35)
    net = lambda w: 0.7 * w  # noqa: E731
    recs = [_owners(0, {0: 20, 1: 45, 2: 30}), _owners(1, {0: 20, 1: 45, 2: 44})]
    pooled = sm.welfare_vs_wage(recs, 0, net)
    for i, r in enumerate(recs):
        with_public(r, pub(ui_paid=40 * (i + 1), ui_tax=10 * (i + 1), ui_recipients=2,
                           assistance_paid=20, assist_recipients=4))
    w = sm.welfare_vs_wage(recs, 0, net)
    assert {k: w[k] for k in pooled} == pooled
    # UI is taxed (N2): net per recipient (40 - 10) / 2 = 15 and (80 - 20) / 2 = 30
    assert w["ui_per_recipient"] == pytest.approx(22.5)
    assert w["ui_per_recipient_gross"] == pytest.approx(30.0)  # (20 + 40) / 2
    assert w["assistance_per_recipient"] == pytest.approx(5.0)
    assert w["ui_ratio"] == pytest.approx(22.5 / 35)
    assert w["assistance_ratio"] == pytest.approx(5 / 35)
    # an owner closing its firm gets assistance, never UI: b = 5 in place of 30;
    # head 0's outside 35 x 0.9 + 0.1 x 5 = 32, (32 - 20) / 35 in both months
    s = sm.owner_sacrifice(recs, 0, net)
    assert s["q75"] == pytest.approx((12 / 35 + (32 - 30 + 32 - 44) / 2 / 35) / 2)


def test_pooled_measures_unchanged_without_public():
    recs = [_owners(0, {0: 20, 1: 45, 2: 30})]
    net = lambda w: 0.7 * w  # noqa: E731
    assert set(sm.welfare_vs_wage(recs, 0, net)) == {"welfare_per_recipient",
                                                     "mean_net_wage", "ratio"}


# ----- the experiment (preflight S9) ---------------------------------------------------------


def test_arms_and_baselines():
    pooled = [a for a in survival_b.ARMS if not any(
        a.startswith(f"{b}_{f}_") for b, s in survival_b.SWEEPS.items() for f in s)]
    assert set(pf.POOLED) == set(pooled) and len(pooled) == 8
    sweeps = {"founding_pf_ui_months_12", "founding_pf_assist_share_0.2",
              "founding_pf_assist_share_0.4", "founding_pf_release_12",
              "founding_pf_release_60"}
    assert set(pf.ARMS) == {f"{a}_pf" for a in pooled} | sweeps
    for a in pooled:
        econ, money, banking, capital, sv, policy = pf.arm_config(f"{a}_pf")
        assert (econ, money, banking, capital, sv) == survival_b.arm_config(a)
        assert policy == MIXED_ECONOMY_POLICY.__class__(
            **{**MIXED_ECONOMY_POLICY.__dict__, "public_finance": True})
        assert pf.arm_config(a)[5] == MIXED_ECONOMY_POLICY
        assert pf.baseline_of(f"{a}_pf") == a and pf.baseline_of(a) is None
    assert pf.arm_config("founding_pf_ui_months_12")[5].ui_months == 12
    assert pf.arm_config("founding_pf_assist_share_0.4")[5].assist_share == 0.4
    assert pf.arm_config("founding_pf_release_12")[5].budget_release == 1 / 12
    assert pf.arm_config("founding_pf_release_60")[5].budget_release == 1 / 60
    assert pf.arm_config("founding_pf")[5].budget_release == 1 / 36
    for s in sweeps:
        assert pf.baseline_of(s) == "founding_pf"
        assert pf.arm_config(s)[4] == pf.arm_config("founding_pf")[4]
    assert pf.runs_needed(("founding_pf_ui_months_12",)) == (
        "founding", "founding_pf", "founding_pf_ui_months_12")
    with pytest.raises(ValueError, match="nope"):
        pf.arm_config("nope")


def test_pooled_matches_survival_b(tmp_path, capsys):
    row = {"a": 1.0, "b": {"x": None, "y": 2}}
    ref = {"rows": {"books": [{"a": 1.0, "b": {"x": None, "y": 2}, "d": 4}]}, "seeds": [0],
           "size": {"months": 48}}
    path = tmp_path / "survival_b.json"
    path.write_text(json.dumps(ref))
    size = {"months": 48}
    assert pf._pooled_matches(path, {"books": {0: row}}, size) is True
    assert pf._pooled_matches(path, {"books": {0: {**row, "a": 2.0}}}, size) is False
    assert "books seed 0" in capsys.readouterr().err  # the first mismatch is named
    assert pf._pooled_matches(path, {"books": {0: {**row, "b": {"x": None, "y": 3}}}},
                              size) is False
    assert "first at 'b'" in capsys.readouterr().err
    assert pf._pooled_matches(path, {"books": {0: {"z": 1}}}, size) is False  # no shared field
    assert pf._pooled_matches(path, {"books": {1: row}}, size) is None  # seed absent
    assert pf._pooled_matches(path, {"founding": {0: row}}, size) is None  # arm absent
    assert pf._pooled_matches(path, {"books": {0: row}}, {"months": 360}) is None
    assert pf._pooled_matches(tmp_path / "none.json", {"books": {0: row}}, size) is None


@pytest.mark.slow
def test_quick_public_finance_writes_json(tmp_path):
    # the reference of `pooled_matches_survival_b`, written outside the timer (S9); both runs
    # use 4 processes (results do not depend on `workers`) to keep the whole test within 30 s
    survival_b.run_experiment(tmp_path, quick=True, seeds=(0, 1), arms=("books", "founding"),
                              workers=4)
    ref = (tmp_path / "survival_b.json").read_text()
    started = time.perf_counter()
    result = pf.run_experiment(tmp_path, quick=True, seeds=(0, 1),
                               arms=("books_pf", "founding_pf"), workers=4)
    assert time.perf_counter() - started <= 30
    assert (tmp_path / "survival_b.json").read_text() == ref  # never overwritten
    assert json.loads((tmp_path / "public_finance.json").read_text()) == result
    checks = result["checks"]
    assert set(checks) == {"identity_exact", "bank_books_exact", "capital_identity_exact",
                           "firm_cash_exact", "pool_exact", "nonnegative",
                           "pooled_matches_survival_b", "treasury_nonnegative"}
    assert all(v is True for v in checks.values()), checks
    assert set(result["rows"]) == {"books", "founding", "books_pf", "founding_pf"}
    assert result["baselines"]["founding_pf"] == "founding"
    assert set(result["steps"]) == {"books_pf", "founding_pf"}
    # the pooled rows are plan B's rows, field for field
    b_ref = json.loads(ref)
    assert result["rows"]["founding"] == b_ref["rows"]["founding"]
    row = result["rows"]["founding_pf"][0]
    shares = row["public_shares"]
    for k in ("ui_gdp", "assistance_gdp", "public_wages_gdp", "purchases_gdp",
              "public_employment_share", "replacement_gross", "replacement_net"):
        assert shares[k] > 0, k
    assert "government_spending" in row["pool"]
    assert "government_spending" not in result["rows"]["founding"][0]["pool"]
    assert row["welfare_vs_wage"]["ui_per_recipient"] > 0
    assert "public_shares" not in result["rows"]["founding"][0]
