"""Universal lagged contenders: slots, first valid quarters, causality and fit-only standardisation."""

import dataclasses

import numpy as np
import pytest
from econostockes.discovery import panel as panel_module
from econostockes.discovery.contenders import SLOTS, build_contender_tensors
from econostockes.discovery.panel import DiscoveryPanel, load_discovery_panel


EXPECTED = {
    "gross_saving_gdp": ("phi", "1953Q3"),
    "net_fin_worth_gdp": ("phi", "1953Q3"),
    "leverage_ratio": ("phi", "1953Q3"),
    "val_return_4q_lag": ("phi", "1953Q3"),
    "inv_spread": ("c", "1953Q3"),
    "pair_mass": ("c", "1953Q3"),
    "gravity": ("c", "1953Q3"),
    "gross_turnover_vol": ("T", "1954Q1"),
    "val_return_4q_vol": ("T", "1953Q3"),
    "credit_growth_3y": ("strain", "1956Q1"),
}
HISTORY_FIELDS = ("fl_assets", "fl_liabilities", "fu_assets", "fu_liabilities", "gross_saving",
                  "Y_history", "spread_history", "gdp_history")


@pytest.fixture(scope="module")
def panel():
    if not (panel_module.RAW / "z1" / "csv").is_dir():
        pytest.skip("Z.1 raw data not downloaded (data/raw/z1/csv)")
    return load_discovery_panel()


@pytest.fixture(scope="module")
def contenders(panel):
    return build_contender_tensors(panel)


def test_one_slot_per_contender_name(contenders):
    assert SLOTS == ("phi", "c", "T", "strain")
    assert set(contenders) == set(EXPECTED)
    assert set(contenders.slots) == set(contenders) == set(contenders.raw)
    for name, (slot, _) in EXPECTED.items():
        assert contenders.slots[name] == slot
    assert {s for s in contenders.slots.values()} == set(SLOTS)


def test_shapes(panel, contenders):
    t = len(panel.quarters)
    assert contenders.quarters == panel.quarters
    for name, slot in contenders.slots.items():
        assert contenders[name].shape == ((t, 8, 8) if slot == "c" else (t, 8)), name
        assert contenders.raw[name].shape == contenders[name].shape


def test_first_valid_quarters_and_no_padding(contenders):
    quarters = contenders.quarters
    for name, (_, first) in EXPECTED.items():
        assert contenders.first_valid[name] == first, name
        i = quarters.index(first)
        for arr in (contenders[name], contenders.raw[name]):
            assert np.isfinite(arr[i:]).all(), name
            assert np.isnan(arr[:i]).all(), name     # missing, never zero-padded or back-filled


def test_common_valid_range(contenders):
    assert contenders.common_valid_range(["gross_saving_gdp", "gravity"]) == ("1953Q3", "2014Q4")
    assert contenders.common_valid_range(["leverage_ratio", "gross_turnover_vol"]) == ("1954Q1", "2014Q4")
    assert contenders.common_valid_range(list(contenders)) == ("1956Q1", "2014Q4")


@pytest.mark.parametrize("t", [0, 3, 12, 120, 244])
def test_perturbing_quarter_t_and_later_leaves_features_at_t_bit_identical(panel, contenders, t):
    cut = panel.history_quarters.index(panel.quarters[t])
    rng = np.random.default_rng(t)
    changed = {}
    for name in HISTORY_FIELDS:
        arr = getattr(panel, name).copy()
        arr[cut:] *= rng.uniform(0.5, 1.5, size=arr[cut:].shape)
        changed[name] = arr
    moved = build_contender_tensors(dataclasses.replace(panel, **changed), fit_stats=contenders.stats)
    for name in contenders:
        np.testing.assert_array_equal(moved[name][:t + 1], contenders[name][:t + 1], err_msg=name)
        np.testing.assert_array_equal(moved.raw[name][:t + 1], contenders.raw[name][:t + 1])
    assert any(not np.array_equal(moved[n][t + 1:], contenders[n][t + 1:], equal_nan=True)
               for n in contenders)


def test_truncated_panel_gives_the_same_features(contenders):
    short = build_contender_tensors(load_discovery_panel(max_quarter="1980Q4"),
                                    fit_stats=contenders.stats)
    n = len(short.quarters)
    for name in contenders:
        np.testing.assert_array_equal(short[name], contenders[name][:n])


def test_standardisation_fitted_on_the_window(contenders):
    for name, slot in contenders.slots.items():
        x = contenders[name]
        if slot == "c":
            x = x[:, ~np.eye(8, dtype=bool)]
        x = x[np.isfinite(x)]
        if slot in ("phi", "strain"):
            assert abs(x.mean()) < 1e-12 and abs(x.std() - 1) < 1e-12, name
        else:                                  # c >= 0 and T >= 0: scaled, never shifted
            assert x.min() >= 0 and abs(x.std() - 1) < 1e-12, name
            np.testing.assert_allclose(contenders[name], contenders.raw[name] / contenders.stats.stds[name])


def test_holdout_rows_need_frozen_stats():
    # no data read: the guard looks at the quarter labels only, before any value
    empty = np.empty((0, 8))
    holdout_rows = DiscoveryPanel(
        quarters=["2014Q4", "2015Q1"], sectors=[str(i) for i in range(8)], rho=empty,
        rho_prev=empty, J=empty, S=empty, g=empty, Y=empty, spread=empty,
        continuity_residual=empty, history_quarters=[], fl_assets=empty, fl_liabilities=empty,
        fu_assets=empty, fu_liabilities=empty, gross_saving=empty, gdp_history=empty,
        Y_history=empty, spread_history=empty)
    with pytest.raises(RuntimeError, match="holdout"):
        build_contender_tensors(holdout_rows)


def test_lagged_definitions(panel, contenders):
    raw = contenders.raw
    np.testing.assert_array_equal(raw["net_fin_worth_gdp"][1:], panel.rho[:-1])
    np.testing.assert_array_equal(raw["net_fin_worth_gdp"][0], panel.rho_prev[0])
    # valuation return of quarter s = S_s / (FL^A_s / Y_s), summed over t-4..t-1
    off = panel.history_quarters.index(panel.quarters[0])
    assets = panel.fl_assets[off:off + len(panel.quarters)]
    r = panel.S / (assets / panel.Y[:, None])
    t = 50
    np.testing.assert_allclose(raw["val_return_4q_lag"][t], r[t - 4:t].sum(axis=0), rtol=1e-10)
    np.testing.assert_allclose(raw["val_return_4q_vol"][t], r[t - 5:t].std(axis=0, ddof=1), rtol=1e-9)
    liab = panel.fl_liabilities[off:off + len(panel.quarters)] / panel.Y[:, None]
    np.testing.assert_allclose(raw["credit_growth_3y"][t], liab[t - 1] - liab[t - 13], rtol=1e-12)
    mass = (panel.fl_assets + panel.fl_liabilities)[off + t - 1] / panel.Y[t - 1]
    off_diag = ~np.eye(8, dtype=bool)
    np.testing.assert_allclose(raw["gravity"][t][off_diag],
                               (np.sqrt(np.outer(mass, mass)) / panel.spread[t - 1])[off_diag])
    assert (np.diag(raw["gravity"][t]) == 0).all()


def test_weights_must_be_symmetric_nonnegative_with_zero_diagonal(panel, contenders):
    w = np.ones((8, 8)) - np.eye(8)
    w[0, 1] = w[1, 0] = 3.0
    weighted = build_contender_tensors(panel, weights=w)
    np.testing.assert_allclose(weighted.raw["gravity"], contenders.raw["gravity"] * w)
    np.testing.assert_array_equal(weighted.weights, w)                  # the fits' one source
    np.testing.assert_array_equal(contenders.weights, np.ones((8, 8)) - np.eye(8))
    bad = w.copy(); bad[0, 2] = 2.0
    with pytest.raises(ValueError):
        build_contender_tensors(panel, weights=bad)
    with pytest.raises(ValueError):
        build_contender_tensors(panel, weights=np.ones((8, 8)))
