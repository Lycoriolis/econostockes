import numpy as np
import pytest
from econostockes import swing as sw
from econostockes.graph import build_graph


def _ring_qp(k, s=0.5, money=None):
    g = build_graph(k, "ring", np.random.default_rng(0))
    p = sw.choice_matrix(list(g.neighbors), np.ones(k), s)
    m = np.ones(k) if money is None else money
    return p, sw.qp_matrix(p, m)


def test_choice_matrix_rows_sum_to_one_and_favour_cheap():
    nb = [np.array([1]), np.array([0, 2]), np.array([1])]
    p = sw.choice_matrix(nb, np.array([1.0, 2.0, 1.0]), 1.0)
    assert p.sum(axis=1) == pytest.approx(1.0)
    assert p[0, 2] == 0 and p[0, 0] > p[0, 1]


def test_ring_equal_spending_qp_is_a_squared():
    k = 16
    p, qp = _ring_qp(k)
    assert p == pytest.approx(p.T)
    got = np.sort(np.linalg.eigvals(qp).real)
    theta = 2 * np.pi * np.arange(k) / k
    want = np.sort(((1 + 2 * np.cos(theta)) / 3) ** 2)
    assert got == pytest.approx(want, abs=1e-10)


def _setting(kind, k, noise=0.0, s=0.5, seed=0):
    """(P, money) on a graph, at equal means or means perturbed by `noise` (relative)."""
    g = build_graph(k, kind, np.random.default_rng(0))
    rng = np.random.default_rng(seed)
    price = 1 + noise * rng.standard_normal(k)
    money = 1 + noise * rng.standard_normal(k)
    return sw.choice_matrix(list(g.neighbors), price, s), money


def test_complete_graph_one_class_of_nine():
    p, m = _setting("complete", 10)
    classes = sw.pattern_classes(p, m)
    assert len(classes) == 1
    assert classes[0]["mu"] == pytest.approx(0, abs=1e-9)
    pat = classes[0]["patterns"]
    assert pat.shape == (9, 10)
    assert np.linalg.norm(pat, axis=1) == pytest.approx(1.0)


def _assert_full_rank_left_eigenvectors(p, m, tol=0.01):
    qp = sw.qp_matrix(p, m)
    w = np.sort(np.linalg.eigvals(qp).real)
    kept = w[w <= 0.99]
    classes = sw.pattern_classes(p, m, tol)
    assert sum(len(c["patterns"]) for c in classes) == len(kept) == len(p) - 1
    for c in classes:
        pats = c["patterns"]
        # as many patterns as eigenvalues in the class, and independent
        n = int(((kept >= c["mu"] - tol) & (kept <= c["mu"] + tol)).sum())
        assert len(pats) == n
        assert np.linalg.matrix_rank(pats, tol=1e-8) == len(pats)
        assert np.isrealobj(pats)
        for v in pats:
            mu = v @ qp @ v                       # unit norm
            assert v @ qp == pytest.approx(mu * v, abs=1e-12)
            assert abs(mu - c["mu"]) <= tol


@pytest.mark.parametrize("noise", [0.0, 0.02])
@pytest.mark.parametrize("s", [0.25, 0.5, 0.85])
def test_complete_graph_class_of_nine_has_full_rank(noise, s):
    p, m = _setting("complete", 10, noise, s)
    classes = sw.pattern_classes(p, m)
    assert [len(c["patterns"]) for c in classes] == [9]
    _assert_full_rank_left_eigenvectors(p, m)


@pytest.mark.parametrize("noise", [0.0, 0.02])
@pytest.mark.parametrize("s", [0.25, 0.5, 0.75])
def test_grid_classes_have_full_rank(noise, s):
    p, m = _setting("torus", 36, noise, s)
    classes = sw.pattern_classes(p, m)
    near_zero = [c for c in classes if abs(c["mu"]) < 0.01]
    assert near_zero and len(near_zero[0]["patterns"]) == 4    # the 6 x 6 grid's mu ~ 0 class
    _assert_full_rank_left_eigenvectors(p, m)


def test_patterns_are_left_eigenvectors():
    for p, m in (_ring_qp(16)[0], np.ones(16)), _setting("ring", 32, 0.02), \
            _setting("random", 10, 0.02), _setting("star", 10, 0.02):
        _assert_full_rank_left_eigenvectors(p, m)


def test_classes_need_positive_revenue():
    p, m = _setting("ring", 8)
    m[:] = 0.0
    with pytest.raises(ValueError):
        sw.pattern_classes(p, m)


def test_classes_stable_under_noise():
    rng = np.random.default_rng(1)
    p, _ = _ring_qp(32)
    a = sw.pattern_classes(p, np.ones(32))
    b = sw.pattern_classes(p, 1 + 0.01 * rng.standard_normal(32))
    assert len(a) == len(b)
    assert [len(c["patterns"]) for c in a] == [len(c["patterns"]) for c in b]


def test_multiplier_recovers_known_ar():
    rng = np.random.default_rng(2)
    t, k = 4000, 3
    pi = rng.standard_normal((t, k))
    x = rng.standard_normal((t, k))
    r = np.zeros((t, k))
    r[1:] = -0.4 * pi[:-1] + 0.3 * x[:-1] + 0.1 * rng.standard_normal((t - 1, k))
    pats = np.eye(k)
    assert sw.class_multiplier(pi, r, x, pats) == pytest.approx(-0.4, abs=0.02)


def test_multiplier_drops_nonfinite_lag_pairs():
    rng = np.random.default_rng(3)
    t, k = 400, 3
    pi = rng.standard_normal((t, k))
    x = rng.standard_normal((t, k))
    r = np.zeros((t, k))
    r[1:] = -0.4 * pi[:-1] + 0.3 * x[:-1]          # exact: no noise
    pats = np.eye(k)
    full = sw.class_multiplier(pi, r, x, pats)
    assert sw.class_multiplier(pi, r, x, pats, drop_nonfinite=True) == full   # all finite
    bad = r.copy()
    bad[[10, 200], 1] = np.nan                     # a market without revenue in two months
    bad[300, 2] = np.inf
    assert sw.class_multiplier(pi, bad, x, pats, drop_nonfinite=True) == pytest.approx(-0.4)
    assert sw.dropped_pairs(pi, bad, x) == 6
    assert sw.dropped_pairs(pi, r, x) == 0


def test_multiplier_singular_is_nan():
    z = np.zeros((20, 2))
    assert np.isnan(sw.class_multiplier(z, z, z, np.eye(2)))


def test_s1_class_passes():
    assert sw.s1_class_passes([-0.2, -0.22, -0.18, -0.21], 0.5, [0.6] * 4)
    assert not sw.s1_class_passes([-0.4, -0.42, -0.38, -0.41], 0.5, [0.6] * 4)


def test_onset_cases():
    v = {0.85: [0.0] * 5, 0.9: [0.0, 0.5, 0.5, 0.0, 0.0], 0.95: [0.5, 0.5, 0.5, 0.0, 0.0],
         1.0: [0.5] * 5}
    assert sw.onset(v, 0.1, above=True) == (0.95, "")
    assert sw.onset(v, 0.1, above=True, min_seeds=2) == (0.9, "")
    assert sw.onset(v, 0.9, above=True) == (None, "above")
    low = {0.85: [0.5] * 5, 0.9: [0.5] * 5}
    assert sw.onset(low, 0.1, above=True) == (0.85, "at or below")
    assert sw.onset({0.85: [-1.0] * 4 + [0.0], 0.9: [-1.0] * 5}, -0.9, above=False) == (
        0.85, "at or below")


GRID = (0.85, 1.20)


def test_s2_s3_on_bounds():
    assert sw.s2_passes((1.0, ""), 1.006, GRID)
    assert not sw.s2_passes((1.1, ""), 1.006, GRID)
    assert sw.s2_passes((0.85, "at or below"), 0.88, GRID)
    assert not sw.s2_passes((0.85, "at or below"), 1.006, GRID)
    assert sw.s2_passes((None, "above"), 1.18, GRID)
    assert not sw.s2_passes((None, "above"), 1.006, GRID)
    ok = {"star": (1.1, ""), "ring": (1.0, ""), "complete": (1.0, "")}
    assert sw.s3_order(ok) == "passes"
    assert sw.s3_order({**ok, "star": (1.0, "")}) == "fails"
    assert sw.s3_order({"star": (None, "above"), "ring": (1.1, ""), "complete": (1.0, "")}) == "passes"
    assert sw.s3_order({"star": (None, "above"), "ring": (None, "above"), "complete": (1.0, "")}) == "not decided"
    assert sw.s3_order({"star": (0.85, "at or below"), "ring": (1.0, ""), "complete": (1.0, "")}) == "fails"
    assert sw.s3_order({"star": (1.0, ""), "ring": (0.85, "at or below"), "complete": (0.85, "at or below")}) == "passes"


def _rows(n_pass, n_fail, extra=()):
    rows = [{"s": 0.5, "mu": 0.5, "passes": True}] * n_pass
    rows += [{"s": 0.5, "mu": 0.5, "passes": False}] * n_fail
    return rows + list(extra)


def test_verdict_rules():
    s2 = {"ring": True, "star": True}
    assert sw.read_swing_verdict(_rows(9, 1), s2, "passes") == "holds"
    assert sw.read_swing_verdict(_rows(9, 1), {**s2, "star": False}, "passes") == "holds where linear"
    assert sw.read_swing_verdict(_rows(9, 1), s2, "fails") == "holds where linear"
    assert sw.read_swing_verdict(_rows(8, 2), s2, "passes") == "fails"
    # classes with s(1-mu) > 0.75 are not counted
    far = [{"s": 0.75, "mu": -0.5, "passes": False}] * 5
    assert sw.read_swing_verdict(_rows(9, 1, far), s2, "passes") == "holds"
    assert sw.read_swing_verdict(_rows(9, 1), s2, "not decided") == "holds where linear"
    assert sw.read_swing_verdict(_rows(8, 2), s2, "not decided") == "fails"
