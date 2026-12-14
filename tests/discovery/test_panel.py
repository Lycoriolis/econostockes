"""The Z.1 discovery panel: fit window, exact continuity, slack node and holdout lock (plan Phase 2)."""

import numpy as np
import pytest
from econostockes.discovery import panel as panel_module
from econostockes.discovery.panel import ERAS, FIT_END, FIT_START, load_discovery_panel

HAVE_DATA = (panel_module.RAW / "z1" / "csv").is_dir()


@pytest.fixture(scope="module")
def panel():
    if not HAVE_DATA:
        pytest.skip("Z.1 raw data not downloaded (data/raw/z1/csv)")
    return load_discovery_panel()


def test_fit_window_has_246_target_quarters_and_three_eras(panel):
    assert (FIT_START, FIT_END) == ("1953Q3", "2014Q4")
    assert panel.quarters[0] == "1953Q3" and panel.quarters[-1] == "2014Q4"
    assert len(panel.quarters) == 246
    assert ERAS == (("1953Q3", "1973Q4"), ("1974Q1", "1994Q4"), ("1995Q1", "2014Q4"))
    sizes = [panel.quarters.index(b) - panel.quarters.index(a) + 1 for a, b in ERAS]
    assert sizes == [82, 84, 80]
    assert sum(sizes) == len(panel.quarters)


def test_shapes(panel):
    t = len(panel.quarters)
    assert len(panel.sectors) == 8 and panel.sectors[6] == "other financial"
    assert panel.rho.shape == panel.rho_prev.shape == panel.S.shape == (t, 8)
    assert panel.J.shape == (t, 9)
    assert panel.g.shape == panel.Y.shape == panel.spread.shape == (t,)
    h = len(panel.history_quarters)
    for name in ("fl_assets", "fl_liabilities", "fu_assets", "fu_liabilities", "gross_saving"):
        assert getattr(panel, name).shape == (h, 8)
    assert panel.Y_history.shape == panel.spread_history.shape == (h,)
    assert panel.history_quarters[-1] == panel.quarters[-1]


def test_no_nan_or_inf_over_the_fit_quarters(panel):
    for name in ("rho", "rho_prev", "J", "S", "g", "Y", "spread", "continuity_residual"):
        assert np.isfinite(getattr(panel, name)).all(), name


def test_continuity_identity_closes_to_rounding_for_every_sector_and_quarter(panel):
    assert np.abs(panel.continuity_residual).max() < 1e-12
    np.testing.assert_array_equal(panel.rho_prev[1:], panel.rho[:-1])
    implied = panel.rho_prev - panel.J[:, :8] + panel.S - panel.g[:, None] * panel.rho_prev
    assert np.abs(panel.rho - implied).max() < 1e-12


def test_slack_node_closes_the_nine_node_sum(panel):
    assert np.abs(panel.J.sum(axis=1)).max() <= 1e-14
    np.testing.assert_array_equal(panel.J[:, 8], -panel.J[:, :8].sum(axis=1))


def test_definitions_follow_the_financial_account(panel):
    off = panel.history_quarters.index(panel.quarters[0])
    rows = slice(off, off + len(panel.quarters))
    y = panel.Y_history[rows, None]
    fa, fl = panel.fl_assets, panel.fl_liabilities
    np.testing.assert_allclose(panel.rho, (fa - fl)[rows] / y, rtol=1e-14)
    np.testing.assert_allclose(panel.J[:, :8], -(panel.fu_assets - panel.fu_liabilities)[rows] / y,
                               rtol=1e-14)
    net = fa - fl
    flows = panel.fu_assets - panel.fu_liabilities
    s = (net[off:off + len(panel.quarters)] - net[off - 1:off - 1 + len(panel.quarters)]
         - flows[rows]) / y
    np.testing.assert_allclose(panel.S, s, rtol=1e-12, atol=1e-15)


def test_gdp_is_built_from_genuine_quarters_only(panel):
    # Z.1 rows before 1952Q1 are annual (the FU 1951Q4 row is the 1951 total): Y needs four real
    # quarters, so it starts in 1952Q4 and flows are missing in 1951Q4.
    assert panel.history_quarters[0] == "1951Q4"
    first = panel.history_quarters.index("1952Q4")
    assert np.isnan(panel.Y_history[:first]).all() and np.isfinite(panel.Y_history[first:]).all()
    assert np.isnan(panel.fu_assets[0]).all() and np.isnan(panel.gross_saving[0]).all()
    assert np.isfinite(panel.fl_assets).all()
    i = panel.history_quarters.index("1953Q3")
    gdp = panel.gdp_history
    assert panel.Y[0] == gdp[i - 3:i + 1].sum()


def test_truncated_panel_is_a_prefix_of_the_full_one(panel):
    short = load_discovery_panel(max_quarter="1990Q4")
    n = len(short.quarters)
    assert short.quarters == panel.quarters[:n]
    for name in ("rho", "J", "S", "g", "Y", "spread"):
        np.testing.assert_array_equal(getattr(short, name), getattr(panel, name)[:n])


def test_fred_is_cut_at_max_quarter_before_averaging(panel, monkeypatch):
    asked = []
    real = panel_module.load_fred

    def spy(name, last_quarter=None):
        asked.append(last_quarter)
        return real(name, last_quarter=last_quarter)

    monkeypatch.setattr(panel_module, "load_fred", spy)
    load_discovery_panel(max_quarter="1990Q4")
    assert asked == [1990 * 4 + 3]


@pytest.mark.parametrize("max_quarter", ["2015Q1", "2026Q3"])
def test_holdout_guard_raises_unless_unlocked(max_quarter):
    with pytest.raises(RuntimeError, match="holdout"):
        load_discovery_panel(max_quarter=max_quarter)
