import math

import numpy as np
import pytest

from econostockes.policy import PolicyConfig
from econostockes.public_finance import (annual_budget, assistance, budget_release, pro_rata,
                                         public_headcount, ui_benefit)
from econostockes.record import PublicRecord


def test_ui_benefit():
    assert ui_benefit(50, 0.5) == 25
    assert ui_benefit(51, 0.5) == 25
    assert ui_benefit(100, 0.29) == 29  # exact, not 28.999...


def test_assistance():
    assert assistance(35.0, 0.3) == 10
    assert assistance(math.nan, 0.3) == 0


def test_annual_budget():
    assert annual_budget([]) == 0
    assert annual_budget([120]) == 120
    vals = list(range(1, 16))  # last twelve: 4..15, sum 114
    assert annual_budget(vals) == 114 // 12
    assert annual_budget([7, 8]) == 7


def test_budget_release():
    """Spec Amendment 1: floor(max(balance, 0) x rate), exact."""
    assert budget_release(3600, 1 / 36) == 100
    assert budget_release(3599, 1 / 36) == 99
    assert budget_release(-5, 1 / 36) == 0
    assert budget_release(1000, 0.0) == 0 and budget_release(1000, 1.0) == 1000
    assert budget_release(100, 0.29) == 29  # exact, not 28.999...


def test_release_spends_a_balance_down_geometrically():
    """With the intake flat and the budget all spent, the balance T falls by `budget_release`
    of itself a month: T' = T + I - (annual_budget([I] x 12) + budget_release(T))."""
    intake, t = 900, 3_600_000
    start = t
    for _ in range(36):
        before = t
        t = t + intake - (annual_budget([intake] * 12) + budget_release(t, 1 / 36))
        assert t / before == pytest.approx(35 / 36, abs=2e-6)
    assert t / start == pytest.approx((35 / 36) ** 36, rel=1e-4)


def test_pro_rata():
    dues = np.array([30, 20, 10])
    assert pro_rata(dues, 60).tolist() == [30, 20, 10]
    assert pro_rata(dues, 100).tolist() == [30, 20, 10]
    assert pro_rata(dues, 30).tolist() == [15, 10, 5]
    out = pro_rata(dues, 31)
    assert out.tolist() == [15, 10, 5] and int(out.sum()) == 30
    assert pro_rata(np.array([], dtype=np.int64), 5).tolist() == []
    assert pro_rata(dues, 0).tolist() == [0, 0, 0]
    assert pro_rata(dues, 30).dtype == np.int64


def test_pro_rata_never_overpays():
    rng = np.random.default_rng(1)
    for _ in range(200):
        dues = rng.integers(0, 50, size=int(rng.integers(1, 12)))
        avail = int(rng.integers(0, 300))
        out = pro_rata(dues, avail)
        assert int(out.sum()) <= avail and (out <= dues).all() and (out >= 0).all()


def test_public_headcount():
    assert public_headcount(100, 30) == 3
    assert public_headcount(100, 0) == 0
    assert public_headcount(0, 30) == 0


def test_public_record_fields():
    assert "treasury" not in PublicRecord.__dataclass_fields__
    for f in ("ui_paid", "assistance_paid", "public_wages", "purchases_paid",
              "purchases_set_aside", "shortfall", "budget", "ui_recipients",
              "assist_recipients", "public_employees", "ui_months_left",
              "public_staff_by_node", "purchases_by_node", "budget_release_paid",
              "ui_by_node", "assistance_by_node"):
        assert f in PublicRecord.__dataclass_fields__


def test_config_defaults_off():
    p = PolicyConfig()
    assert (p.public_finance, p.ui_replacement, p.ui_months, p.assist_share,
            p.assist_asset_test, p.public_wage_share) == (False, 0.5, 6, 0.3, 3, 0.5)
    assert p.budget_release == 1 / 36


@pytest.mark.parametrize("kw", [
    dict(ui_replacement=1.5), dict(ui_replacement=-0.1), dict(assist_share=2.0),
    dict(public_wage_share=-1.0), dict(ui_months=-1), dict(ui_months=2.5),
    dict(assist_asset_test=-1), dict(assist_asset_test=1.5),
    dict(budget_release=-0.01), dict(budget_release=1.5), dict(budget_release=float("nan")),
])
def test_config_validation(kw):
    with pytest.raises(ValueError):
        PolicyConfig(welfare_target="unemployed", **kw)


def test_public_finance_needs_unemployed_target():
    with pytest.raises(ValueError):
        PolicyConfig(public_finance=True, welfare_target="all")
    assert PolicyConfig(public_finance=True, welfare_target="unemployed").public_finance
