"""Firm measures on hand-built records. Step month = record month - 1."""

from types import SimpleNamespace

import numpy as np
import pytest
from econostockes import firm_measures as fm
from econostockes.system import CAPITALIST, NO_FIRM
from econostockes.system import COOPERATIVE as COOP

N = 12


def arr(values=None):
    a = np.zeros(N, dtype=np.int64)
    for i, v in (values or {}).items():
        a[i] = v
    return a


def record(step, born=None, exits=(), staff=None, capital=None, invested=None,
           net_worth=None, price=(1.0,), sold=(0.0,), monetary=None):
    """One month's record; `step` is the step month, so `month` = step + 1."""
    b = np.full(N, -1, dtype=np.int64)
    for i, v in (born or {}).items():
        b[i] = v
    ft = np.where(b >= 0, CAPITALIST, NO_FIRM)
    cap = SimpleNamespace(born=b, exits=list(exits), staff=arr(staff), capital=arr(capital),
                          invested_units=arr(invested), net_worth=arr(net_worth))
    return SimpleNamespace(month=step + 1, firm_type=ft, capital=cap, price=np.array(price),
                           goods_sold=np.array(sold), monetary=monetary)


def test_spells_censor_and_truncate():
    recs = [record(5, {0: 1, 1: 5}),            # firm 0 born before the window: excluded
            record(6, {1: 5, 2: 6}),            # firm 2 born in the second window month
            record(7, {1: 5, 2: 6}, exits=[(3, 7, 7, "default", CAPITALIST)])]  # born at start of window
    # the window starts at record 0 (step month 5): firm 1 (born 5) is in the first cohort
    spells = fm.firm_spells(recs, 0)
    assert (1, 5, None, None) in spells and (2, 6, None, None) in spells
    assert all(s[0] != 0 for s in spells)
    assert (3, 7, 7, "default") in spells
    # starting at record 1 drops firm 1 (born 5 < 6)
    assert [s[0] for s in fm.firm_spells(recs, 1)] == [2, 3]


def test_exit_ends_a_spell_once_and_survivors_censor():
    recs = [record(3, {0: 3, 1: 3}),
            record(4, {1: 3}, exits=[(0, 3, 4, "voluntary", CAPITALIST)])]
    assert fm.firm_spells(recs, 0) == [(0, 3, 4, "voluntary"), (1, 3, None, None)]


def test_refounded_same_month_keeps_the_censored_spell():
    # head 4 founded and closed in month 6, refounded the same month, alive at the end
    recs = [record(5, {1: 5}),
            record(6, {1: 5, 4: 6}, exits=[(4, 6, 6, "default", CAPITALIST)])]
    spells = fm.firm_spells(recs, 0)
    assert (4, 6, 6, "default") in spells and (4, 6, None, None) in spells


def test_coops_are_excluded():
    recs = [record(5, {1: 5, 2: 5}), record(6, {1: 5, 2: 5}, exits=[(2, 5, 6, "dissolved", COOP)])]
    for r in recs:
        r.firm_type[2] = COOP
    assert fm.firm_spells(recs, 0) == [(1, 5, None, None)]
    assert fm.size_by_age(recs, 0, [0, 12])[0] == 0.0  # only head 1 counts
    h = fm.hazard_by_age(recs, 0, [0, 12])
    assert h[0] == 0.0  # the co-op exit is not counted


def test_survival_matches_kaplan_meier():
    # last_month 5: firm 2 (born 3) is censored at age 2, firm 3 (born 0) at age 5
    spells = [(0, 0, 1, "x"), (1, 0, 3, "x"), (2, 3, None, None), (3, 0, None, None)]
    s = fm.survival(spells, [1, 3, 5, 6], last_month=5)
    assert s[1] == pytest.approx(0.75)
    assert s[3] == pytest.approx(0.375)
    assert s[5] == pytest.approx(0.375)
    assert np.isnan(s[6])


def test_hazard_by_age_counts_firm_months():
    born = {i: 4 for i in range(10)}
    recs = [record(4, born), record(5, {i: 4 for i in range(2, 10)},
                                    exits=[(0, 4, 5, "default", CAPITALIST), (1, 4, 5, "default", CAPITALIST)])]
    h = fm.hazard_by_age(recs, 0, [0, 12, 24])
    assert h[0] == pytest.approx(0.2)
    assert np.isnan(h[1])


def test_hazard_by_net_worth_deciles():
    born = {i: 0 for i in range(10)}
    nw = {i: 100 * i for i in range(10)}
    recs = [record(1, born, net_worth=nw),
            record(2, {i: 0 for i in range(1, 10)}, exits=[(0, 0, 2, "default", CAPITALIST)])]
    h = fm.hazard_by_net_worth(recs, 0, n=10)
    assert h[0] == 1.0 and np.nansum(h[1:]) == 0.0


def test_size_by_age_uses_per_head_staff():
    recs = [record(5, {0: 5, 1: 0}, staff={0: 4, 1: 2})]
    s = fm.size_by_age(recs, 0, [0, 3, 12])
    assert s[0] == 4.0 and s[1] == 2.0


def test_investment_stats_example():
    born = {i: 0 for i in range(4)}
    cap = {i: 100 for i in range(4)}
    recs = [record(0, born, capital=cap, invested={0: 0, 1: 1, 2: 10, 3: 30})]
    recs += [record(t, born, capital=cap) for t in range(1, 12)]
    st = fm.investment_stats(recs, 0)
    assert st["n"] == 4
    assert st["zero_share"] == 0.25 and st["small_share"] == 0.25 and st["spike_share"] == 0.25
    assert st["top8_share"] == pytest.approx(30 / 41)


def test_ratios():
    born = {0: 0}
    recs = [record(t, born, capital={0: 100}, invested={0: 2}, sold=(10.0,)) for t in range(12)]
    assert fm.capital_output_months(recs, 0) == pytest.approx(10.0)
    assert fm.investment_share(recs, 0) == pytest.approx(0.2)
    assert fm.nominal_output(recs[0]) == pytest.approx(10.0)
    mon = SimpleNamespace(banks=SimpleNamespace(loans=np.array([30, 10]),
                                                reserves=np.array([50, 10])))
    assert fm.loans_share_of_assets(SimpleNamespace(monetary=mon)) == pytest.approx(40 / 100)


def test_measures_nan_on_empty():
    recs = [record(t, sold=(0.0,)) for t in range(24)]
    assert fm.firm_spells(recs, 0) == []
    assert np.isnan(list(fm.survival([], [1, 2], 5).values())).all()
    assert np.isnan(fm.hazard_by_age(recs, 0, [0, 12, 24])).all()
    assert np.isnan(fm.hazard_by_net_worth(recs, 0)).all()
    assert np.isnan(fm.size_by_age(recs, 0, [0, 12, 24])).all()
    st = fm.investment_stats(recs, 0)
    assert st["n"] == 0 and np.isnan(st["zero_share"])
    assert np.isnan(fm.capital_output_months(recs, 0))
    assert np.isnan(fm.investment_share(recs, 0))
    assert np.isnan(fm.investment_volatility(recs, 0))
    assert fm.nominal_output(recs[0]) == 0.0
    assert np.isnan(fm.loans_share_of_assets(SimpleNamespace(monetary=None)))
    empty = SimpleNamespace(banks=SimpleNamespace(loans=np.zeros(0), reserves=np.zeros(0)))
    assert np.isnan(fm.loans_share_of_assets(SimpleNamespace(monetary=empty)))
    assert fm.firm_spells([], 0) == []


def test_investment_volatility():
    born = {0: 0}
    inv = [2, 4, 3, 6]  # per-year invested; sold 10,20,15,30 a year -> same growth
    recs = []
    for y, i in enumerate(inv):
        for m in range(12):
            recs.append(record(12 * y + m, born, capital={0: 50},
                               invested={0: i if m == 0 else 0}, sold=(sum([10, 20, 15, 30][y:y+1]) / 12,)))
    assert fm.investment_volatility(recs, 0) == pytest.approx(1.0)
