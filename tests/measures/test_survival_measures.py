"""Survival measures (survival plan A, task 11) on hand-built records. Step month = record
month - 1; `start` is the first record index of the window."""

import math
from types import SimpleNamespace

import numpy as np
import pytest
from econostockes import survival_measures as sm
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.system import CAPITALIST, NO_FIRM

N = 110


def arr(values=None, dtype=np.int64):
    a = np.zeros(N, dtype=dtype)
    for i, v in (values or {}).items():
        a[i] = v
    return a


def farr(values=None):
    a = np.full(N, np.nan)
    for i, v in (values or {}).items():
        a[i] = v
    return a


def record(step, firms=None, exits=(), posted=None, cash=None, outlays=None, job_to_job=0,
           vacancies=0, seekers=0, revenue=0, profit=0, noncap=0, born=None, obs=None,
           producers=None, theta=None, solo=0, draws=None, wage_income=None, welfare=None):
    """One month's record. `firms` maps each capitalist head to its staff (a list of agents);
    `posted`, `cash` and `outlays` map heads to their posted wage, firm cash and mean outlay;
    `born` overrides a head's founding month (0 by default); `obs`, `producers` and `theta`
    map heads to their observation, producers and log theta (plan B); `draws` heads to their
    owner draws; `wage_income` and `welfare` agents to theirs."""
    firms = firms or {}
    born_at = born or {}
    born = np.full(N, -1, dtype=np.int64)
    firm_type = np.full(N, NO_FIRM, dtype=np.int64)
    agent_firm = np.full(N, -1, dtype=np.int64)
    agent_class = np.full(N, UNEMPLOYED, dtype=np.int64)
    staff = arr()
    for head, workers in firms.items():
        born[head] = born_at.get(head, 0)
        firm_type[head] = CAPITALIST
        agent_firm[head] = head
        staff[head] = len(workers)
        if workers:
            agent_class[head] = CAPITALISTS
        for w in workers:
            agent_firm[w] = head
            agent_class[w] = WORKERS
    capital = SimpleNamespace(born=born, staff=staff, exits=list(exits))
    survival = SimpleNamespace(posted_wage=arr(posted), outlays=arr(outlays),
                               job_to_job=job_to_job, vacancies_total=vacancies,
                               searching_unemployed=seekers, profit=profit,
                               noncapitalist_revenue=noncap, observation=farr(obs),
                               producers=arr(producers), log_theta=farr(theta),
                               solo_firms=solo, draws=arr(draws))
    return SimpleNamespace(month=step + 1, firm_type=firm_type, agent_firm=agent_firm,
                           agent_class=agent_class, firm_cash=arr(cash), revenue=revenue,
                           capital=capital, survival=survival,
                           agent_wage_income=arr(wage_income), agent_welfare=arr(welfare))


def test_hazard_by_size():
    # 10 one-worker firms (heads 0-9, workers 10-19) and 4 firms of 2-4 (heads 20-23)
    small = {h: [10 + h] for h in range(10)}
    mid = {20: [24, 25], 21: [26, 27, 28], 22: [29, 30, 31, 32], 23: [33, 34]}
    exits = [(h, 0, 1, "distress_wage", CAPITALIST) for h in (0, 1, 2)]
    exits.append((21, 0, 1, "solvent_loss", CAPITALIST))
    recs = [record(0, {**small, **mid}), record(1, {}, exits=exits)]
    h = sm.hazard_by_size(recs, 0)
    assert h[0] == pytest.approx(0.3) and h[1] == pytest.approx(0.25)
    assert math.isnan(h[2]) and len(h) == 3


def test_hazard_by_size_skips_dormant_and_counts_five_plus():
    firms = {0: [], 1: [10, 11, 12, 13, 14]}  # a dormant firm (no staff) is in no bin
    exits = [(0, 0, 1, "solvent_dormant", CAPITALIST), (1, 0, 1, "distress_loan", CAPITALIST)]
    h = sm.hazard_by_size([record(0, firms), record(1, {}, exits=exits)], 0)
    assert math.isnan(h[0]) and math.isnan(h[1]) and h[2] == 1.0


def test_wage_change_shares():
    # four stayer-years (one worker in each of four firms), posted 50 -> 50, 50, 52, 48; a
    # worker who moved (agent 14: firm 4 -> firm 0) is not a stayer
    firms0 = {0: [10], 1: [11], 2: [12], 3: [13], 4: [14]}
    firms1 = {0: [10, 14], 1: [11], 2: [12], 3: [13], 4: []}
    p0 = {0: 50, 1: 50, 2: 50, 3: 50, 4: 40}
    p1 = {0: 50, 1: 50, 2: 52, 3: 48, 4: 30}
    recs = [record(0, firms0, posted=p0)] + [record(m, firms0, posted=p0) for m in range(1, 12)]
    recs.append(record(12, firms1, posted=p1))
    s = sm.wage_change_shares(recs, 0)
    assert s == {"no_change": 0.5, "cut": 0.25, "raise": 0.25, "n": 4}


def test_wage_change_shares_needs_same_firm():
    # the head closed and founded again (a new founding month): not the same employer
    a = record(0, {0: [10]}, posted={0: 50})
    b = record(12, {0: [10]}, posted={0: 50})
    b.capital.born[0] = 7
    s = sm.wage_change_shares([a] + [a] * 11 + [b], 0)
    assert s["n"] == 0 and math.isnan(s["no_change"])


def test_buffer_days():
    firms = {0: [10], 1: [11], 2: [12]}
    r = record(0, firms, cash={0: 45, 1: 90, 2: 180}, outlays={0: 100, 1: 100, 2: 100})
    b = sm.buffer_days([r], 0)
    assert b["median"] == pytest.approx(27)
    assert b["q25"] == pytest.approx(20.25) and b["q75"] == pytest.approx(40.5)
    assert b["n"] == 3


def test_buffer_days_employer_and_solo_apart():
    # final-review minor 2: solo firms' outlays are interest and principal only, so their
    # buffers are read apart from the employer firms' (staff >= 1)
    firms = {0: [10], 1: [11], 2: []}
    r = record(0, firms, cash={0: 45, 1: 90, 2: 900}, outlays={0: 100, 1: 100, 2: 100})
    assert sm.buffer_days([r], 0)["n"] == 3
    emp = sm.buffer_days([r], 0, employer=True)
    assert emp["n"] == 2 and emp["median"] == pytest.approx((13.5 + 27) / 2)
    solo = sm.buffer_days([r], 0, employer=False)
    assert solo["n"] == 1 and solo["median"] == pytest.approx(270)


def test_buffer_days_skips_heads_without_outlays():
    r = record(0, {0: [10], 1: [11]}, cash={0: 90, 1: 500}, outlays={0: 100})
    assert sm.buffer_days([r], 0)["median"] == pytest.approx(27)


def test_exit_cause_shares():
    spells = [(0, 0, 3, "distress_wage"), (1, 0, 4, "distress_loan"),
              (2, 0, 5, "solvent_loss"), (3, 0, 6, "solvent_dormant"), (4, 0, None, None)]
    s = sm.exit_cause_shares(spells)
    assert s["solvent"] == 0.5
    assert s["distress_wage"] == s["distress_loan"] == 0.25
    assert s["n"] == 4


def test_job_to_job_rate():
    # 100 workers of capitalist firms in each of 3 months, 2 moves a month
    firms = {h: list(range(4 + 25 * h, 4 + 25 * h + 25)) for h in range(4)}
    recs = [record(m, firms, job_to_job=2) for m in range(3)]
    assert sm.job_to_job_rate(recs, 0) == pytest.approx(0.02)


def test_wage_bill_share():
    # capitalist revenue 100 a month (revenue 120, of which 20 non-capitalist), profit 40
    recs = [record(m, revenue=120, noncap=20, profit=40) for m in range(2)]
    assert sm.wage_bill_share(recs, 0) == pytest.approx(0.6)


def test_phillips_beveridge():
    # one firm of 12 workers; yearly posted wage 1000, 1100, 1320, 1716: growth 0.1, 0.2, 0.3
    # in years 1-3 against vacancy rates V / (V + 12) of 0.2, 0.4, 0.6 (V 3, 8, 18): slope 0.5;
    # searching u 0.3, 0.2, 0.1 falls as the rate rises
    firm = {0: list(range(1, 13))}
    years = [(1000, 3, 30), (1100, 3, 30), (1320, 8, 20), (1716, 18, 10)]
    recs = [record(12 * y + m, firm, posted={0: w}, vacancies=v, seekers=s)
            for y, (w, v, s) in enumerate(years) for m in range(12)]
    pb = sm.phillips_beveridge(recs, 0)
    assert pb["slope"] == pytest.approx(0.5)
    assert pb["corr"] == pytest.approx(1.0)
    assert pb["beveridge_corr"] == pytest.approx(-1.0)
    assert pb["n"] == 3


def test_hazard_by_size_zero_edge():
    # plan B (N16): edges (0, 1, 5) give 0 / 1-4 / 5+; a solo firm (staff 0) is in bin 0
    solo = {0: [], 1: []}
    mid = {2: [20], 3: [21, 22], 4: [23, 24, 25, 26]}
    big = {5: [30, 31, 32, 33, 34]}
    exits = [(0, 0, 1, "outside_option", CAPITALIST), (3, 0, 1, "distress_wage", CAPITALIST)]
    h = sm.hazard_by_size([record(0, {**solo, **mid, **big}), record(1, {}, exits=exits)], 0,
                          edges=(0, 1, 5))
    assert h.tolist() == [0.5, pytest.approx(1 / 3), 0.0]


def test_solvent_causes_include_outside_option():
    # pre-flight B2: the learning exit is a solvent closure
    assert "outside_option" in sm.SOLVENT_CAUSES
    spells = [(0, 0, 3, "outside_option"), (1, 0, 4, "distress_loan")]
    s = sm.exit_cause_shares(spells)
    assert s["solvent"] == 0.5 and s["outside_option"] == 0.5


def test_employer_survival():
    # heads 0 and 1 had an employee at some month (employer firms); head 2 never did (solo);
    # head 3 had one under an earlier founding (born 0), not under its spell's (born 2)
    recs = [record(0, {0: [10], 1: [], 2: [], 3: [13]}),
            record(1, {0: [], 1: [11], 2: []}),
            record(2, {0: [], 1: [], 3: []}, born={3: 2}),
            record(3, {1: [], 3: []}, born={3: 2})]
    spells = [(0, 0, 3, "outside_option"), (1, 0, None, None), (2, 0, 2, "outside_option"),
              (3, 2, None, None)]
    # employer spells date from the first month with an employee (BLS BED): head 0 from
    # step 0, exit at step 3 (age 3); head 1 from step 1, censored at step 3 (age 2)
    s = sm.employer_survival(spells, recs, (1, 2, 3, 4))
    assert s[1] == 1.0 and s[2] == 1.0 and s[3] == 0.0 and math.isnan(s[4])


def test_employer_survival_from_window_start():
    # final-review minor 3: a firm founded before the window that first hires inside it is an
    # employer-firm birth in the window (BLS BED); one that hired before the window is not.
    # Window from step 2: head 0 (born 0) first hires at step 2, exits at step 3 (age 1); head
    # 1 (born 0) hired at step 0, before the window: left out; head 2 born at 2 hires at 2
    recs = [record(0, {0: [], 1: [11]}),
            record(1, {0: [], 1: []}),
            record(2, {0: [10], 1: [11], 2: [12]}, born={2: 2}),
            record(3, {1: [11], 2: [12]}, born={2: 2})]
    spells = [(0, 0, 3, "outside_option"), (1, 0, None, None), (2, 2, None, None)]
    s = sm.employer_survival(spells, recs, (1, 2), start_month=2)
    # at risk at age 1: heads 0 (exits at 1) and 2 (censored at 1): S(1) = 1/2
    assert s[1] == pytest.approx(0.5) and math.isnan(s[2])


def test_noise_spread_ratio():
    # firm 0 observes 1, 3 (mean 2); firm 1 observes 5, 7, 9 (mean 7); firm 2 one observation
    # (left out); record 0 is before the window; a NaN month and producers 0 are skipped.
    # within: (1 + 1 + 4 + 0 + 4) / (1 + 2) = 10/3; spread: sd(2, 7) = sqrt(12.5)
    firms = {0: [10], 1: [11], 2: []}
    p = {0: 2, 1: 2, 2: 1}
    recs = [record(0, firms, obs={0: 100.0, 1: -50.0, 2: 3.0}, producers=p),
            record(1, firms, obs={0: 1.0, 1: 5.0, 2: 4.0}, producers=p),
            record(2, firms, obs={0: 3.0, 1: 7.0}, producers=p),
            record(3, firms, obs={1: 9.0, 2: 6.0}, producers={0: 2, 1: 2, 2: 0}),
            record(4, firms, obs={1: 9.0}, producers=p, born={1: 4})]  # a new firm at head 1
    assert sm.noise_spread_ratio(recs, 1) == pytest.approx(math.sqrt((10 / 3) / 12.5))


def test_entrant_type_gap():
    # step 20: ages 5, 12, 20 with log theta 0.2, 0, -0.3; step 21: ages 21, 6 with -0.3, 0.4.
    # young (age <= 12) firm-months 0.2, 0, 0.4 (mean 0.2); all 0.2, 0, -0.3, -0.3, 0.4 (0)
    recs = [record(19, {0: [], 1: []}, theta={0: 5.0, 1: 5.0}),
            record(20, {0: [], 1: [], 2: []}, born={0: 15, 1: 8, 2: 0},
                   theta={0: 0.2, 1: 0.0, 2: -0.3}),
            record(21, {2: [], 3: []}, born={2: 0, 3: 15}, theta={2: -0.3, 3: 0.4})]
    assert sm.entrant_type_gap(recs, 1) == pytest.approx(0.2)


def test_heads_share_and_labour_force_u():
    recs = [record(0, {0: [], 1: [], 2: []}, seekers=10),
            record(1, {h: [] for h in range(5)}, seekers=0),
            record(2, {0: list(range(10, 40))}, seekers=10)]
    assert sm.heads_share(recs, 1) == pytest.approx((5 + 1) / 2 / N)
    # u: month 1 has no labour force (left out), month 2 10 / (10 + 30)
    assert sm.labour_force_u(recs, 1) == pytest.approx(0.25)
    recs.append(record(3, {0: list(range(10, 30))}, seekers=20))
    assert sm.labour_force_u(recs, 1) == pytest.approx((0.25 + 0.5) / 2)


def test_measures_nan_on_empty():
    recs = [record(0, {})]
    assert np.isnan(sm.hazard_by_size(recs, 0, edges=(0, 1, 5))).all()
    assert math.isnan(sm.employer_survival([], recs, (12,))[12])
    assert math.isnan(sm.noise_spread_ratio([], 0))
    assert math.isnan(sm.noise_spread_ratio(recs, 0))
    one = [record(m, {0: [10]}, obs={0: float(m)}, producers={0: 2}) for m in range(3)]
    assert math.isnan(sm.noise_spread_ratio(one, 0))  # one firm: no spread
    assert math.isnan(sm.entrant_type_gap([], 0))
    assert math.isnan(sm.entrant_type_gap(recs, 0))
    assert math.isnan(sm.heads_share([], 0))
    assert math.isnan(sm.labour_force_u([], 0))
    assert math.isnan(sm.labour_force_u(recs, 0))
    assert np.isnan(sm.hazard_by_size([], 0)).all()
    assert np.isnan(sm.hazard_by_size(recs, 0)).all()
    assert math.isnan(sm.wage_change_shares(recs, 0)["no_change"])
    assert math.isnan(sm.wage_change_shares(recs, 0)["cut"])
    assert math.isnan(sm.buffer_days(recs, 0)["median"])
    assert math.isnan(sm.buffer_days([], 0)["q25"])
    assert math.isnan(sm.job_to_job_rate(recs, 0))
    assert math.isnan(sm.job_to_job_rate([], 0))
    assert math.isnan(sm.wage_bill_share(recs, 0))
    pb = sm.phillips_beveridge(recs, 0)
    assert all(math.isnan(pb[k]) for k in ("slope", "corr", "beveridge_corr"))
    assert math.isnan(sm.exit_cause_shares([])["solvent"])
    assert math.isnan(sm.exit_cause_shares([(0, 0, None, None)])["solvent"])


# ----- plan B task 8: the experiment's extra measures ------------------------------------------


def _owners(step, draws):
    """Firm 0 with workers 10, 11 posting 50; solo firms 1 and 2; 11 seekers (u = 0.1 of
    N = 110); agents 20 and 21 paid 30 welfare each (b = 30)."""
    return record(step, {0: [10, 11], 1: [], 2: []}, posted={0: 50, 1: 40, 2: 40},
                  seekers=11, draws=draws, welfare={20: 30, 21: 30})


def test_owner_sacrifice_and_welfare_vs_wage():
    # net wage 0.7 x 50 = 35 (solo firms' posted wages carry no staff weight); outside income
    # 35 x 0.9 + 0.1 x 30 = 34.5; per owner the mean of (34.5 - draws) / 35 over its months:
    # head 0 (14.5, 14.5), head 1 (-10.5, -10.5), head 2 (4.5, -9.5) -> 14.5, -10.5, -2.5
    recs = [_owners(0, {0: 20, 1: 45, 2: 30}), _owners(1, {0: 20, 1: 45, 2: 44})]
    net = lambda w: 0.7 * w  # noqa: E731
    s = sm.owner_sacrifice(recs, 0, net)
    assert s["median"] == pytest.approx(-2.5 / 35) and s["n"] == 3
    assert s["q25"] == pytest.approx(-6.5 / 35) and s["q75"] == pytest.approx(6 / 35)
    # without welfare to give up (universal welfare: an owner keeps it) b counts 0
    assert sm.owner_sacrifice(recs[:1], 0, net, benefit=False)["median"] == pytest.approx(
        1.5 / 35)
    w = sm.welfare_vs_wage(recs, 0, net)
    assert w == {"welfare_per_recipient": 30.0, "mean_net_wage": pytest.approx(35.0),
                 "ratio": pytest.approx(30 / 35)}


def test_foundings_by_status():
    # step 4: agent 5 works for firm 0, agent 6 is unemployed, agent 1 heads a firm, agent 7
    # founded at step 4 (in the window's first record: no month before, unbinned)
    a = record(4, {0: [5], 1: [], 7: []}, born={0: 0, 1: 2, 7: 4})
    # step 5: agents 5, 6 and 1 found (1 closed and founded again the same month)
    b = record(5, {0: [], 1: [], 5: [], 6: [], 7: []}, born={0: 0, 1: 5, 5: 5, 6: 5, 7: 4})
    assert sm.foundings_by_status([a, b], 0) == {"employed": 1, "unemployed": 1, "owner": 1,
                                                 "unbinned": 1}
    assert sm.foundings_by_status([a, b], 1)["unbinned"] == 0


def test_solo_share():
    recs = [record(0, {0: [10], 1: [11], 2: [12], 3: []}, solo=1),
            record(1, {}, solo=0),
            record(2, {0: [], 1: []}, solo=2)]
    assert sm.solo_share(recs, 0) == pytest.approx((0.25 + 1.0) / 2)


def test_plan_b_extras_nan_on_empty():
    recs = [record(0, {})]
    assert math.isnan(sm.owner_sacrifice(recs, 0)["median"])
    assert sm.owner_sacrifice([], 0)["n"] == 0
    w = sm.welfare_vs_wage(recs, 0)
    assert all(math.isnan(v) for v in w.values())
    assert math.isnan(sm.solo_share(recs, 0))
    assert sm.foundings_by_status([], 0)["unbinned"] == 0
