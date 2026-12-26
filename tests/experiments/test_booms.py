import numpy as np

from experiments.fluid.booms import any_crash, booms, futures, monthly, score


def path(*parts):
    return np.array([np.concatenate(parts)])


def test_a_boom_that_crashes():
    m = path(np.full(30, 1.0), np.linspace(1.1, 2.0, 10), np.linspace(2.1, 2.6, 6), np.full(40, 1.0))
    (b,) = booms(m, 1.0)
    crashed, change, month, gain, sudden = b
    assert crashed and sudden and month == 6
    assert np.isclose(change, -0.5) and np.isclose(gain, 0.3)


def test_a_boom_that_keeps_climbing():
    m = path(np.full(30, 1.0), 1.03 ** np.arange(60))
    found = booms(m, 1.0)
    assert found and not any(b[0] for b in found)
    assert np.isclose(found[0][1], 1.03**24 - 1)


def test_a_slow_crash_is_not_sudden():
    m = path(np.full(30, 1.0), [2.0], 2.0 * 0.95 ** np.arange(1, 40))
    assert [(b[0], b[4]) for b in booms(m, 1.0)][:1] == [(True, False)]


def test_a_point_that_fails_counts_as_crashed_and_never_revives():
    m = path(np.full(30, 1.0), np.full(5, 2.0), np.zeros(10), np.full(40, 3.0))
    (b,) = booms(m, 1.0)
    assert b[0] and np.isclose(b[1], 0.0)
    assert not futures(m)[3][0, 36]


def test_monthly_keeps_the_clock():
    money = np.arange(2200)[None] + 1
    assert monthly(money, 0.1, 24.0)[0, :3].tolist() == [201, 211, 221]


def test_a_random_walk_has_no_ladder():
    """Without booms of any kind, a doubling must not make a crash much more likely."""
    rng = np.random.default_rng(1)
    m = np.exp(np.cumsum(rng.normal(0, 0.09, (600, 400)), axis=1))
    s = score([m])
    assert s["booms"][2] > 100
    assert max(abs(s[k] - any_crash([m])) for k in ("crash50", "crash100", "crash150")) < 0.05
