import numpy as np

from experiments.fluid.growing import after, booms, brier, distance, in_place, shared, summary, swings, turns, works


def logs(*parts):
    """Changes in the log of one path, starting at 1."""
    return np.diff(np.log(np.concatenate([[1.0], *parts])))[None]


def quiet(x, mkt):
    with np.errstate(all="ignore"):  # made-up paths have still years, so some ratios divide by zero
        return booms(x, mkt)


def test_a_boom_that_crashes():
    x = logs(np.full(70, 1.0), np.linspace(1.1, 2.0, 10), np.linspace(2.1, 2.6, 6), np.full(40, 1.0))
    seen, crashes, _ = quiet(x, np.zeros(x.shape[1]))
    (row,) = seen[1.0]
    assert row[0] and row[4] and row[2] == 6 and crashes > 0
    assert np.isclose(row[1], -0.5) and np.isclose(row[3], 0.3)


def test_a_rising_market_alone_is_no_boom():
    mkt = np.full(200, np.log(2.5) / 24)
    assert not len(booms(np.zeros((1, 200)), mkt)[0][0.5])


def test_a_recovery_is_no_boom():
    """Halved, then doubled: up by 100% in two years but not by 50% in five."""
    x = logs(np.full(70, 1.0), np.full(30, 0.5), np.full(40, 1.05))
    seen = quiet(x, np.zeros(x.shape[1]))[0]
    assert not len(seen[1.0])


def test_missing_months_are_skipped():
    x = logs(np.full(70, 1.0), np.full(60, 2.2))
    assert len(quiet(x, np.zeros(x.shape[1]))[0][1.0]) == 1
    x[0, 85] = np.nan
    assert not len(quiet(x, np.zeros(x.shape[1]))[0][1.0])


def test_swings_of_a_random_walk():
    rng = np.random.default_rng(1)
    mkt = rng.normal(0, 0.05, 1000)
    s = swings(rng.normal(0, 0.04, (150, 1000)) + 0.2 * mkt * rng.normal(size=(150, 1)), mkt)
    assert abs(s["again1"]) < 0.01 and abs(s["size1"]) < 0.02 and abs(s["over24"] - 1) < 0.05
    assert abs(s["follow"] - 0.2) < 0.04 and all(abs(s[k] - 1) < 0.1 for k in ("low1", "high1"))
    assert distance(s, s) == 0


def test_a_random_walk_has_no_ladder():
    """With steady swings, a doubling must not make a crash much more likely."""
    rng = np.random.default_rng(2)
    s = summary([booms(rng.normal(0, 0.09, (300, 500)), np.zeros(500))])
    assert s["booms"][2] > 100
    assert max(abs(s[k] - s["any"]) for k in ("crash50", "crash100", "crash150")) < 0.06


def test_only_the_real_pass_marks_count_as_working():
    good = {f"B{k}": True for k in range(1, 9)}
    assert works(good) and works(good | {"B5": False, "B8": False})
    for bad in ({"B1": False}, {"B2": False}, {"B7": False}, {"B3": False, "B4": False}):
        assert not works(good | bad)


def test_an_economy_looks_in_place_next_to_itself():
    rng = np.random.default_rng(1)
    x, mkt = 0.09 * rng.standard_t(5, (60, 400)), np.zeros(400)
    place = in_place([x], mkt, summary([booms(x, mkt)]), draws=40)
    assert len(place) == 12 and sum(p[2] for p in place.values()) >= 10


def test_shared_news_and_storms_are_seen():
    rng = np.random.default_rng(2)
    mkt, storm = 0.05 * rng.normal(size=600), np.repeat(rng.choice([0.5, 1.5], 50), 12)
    own = rng.normal(size=(20, 600))
    alone, tied = shared(own, mkt), shared(own + np.repeat(rng.normal(size=(4, 600)), 5, axis=0), mkt)
    assert alone["kin"] < 0.07 < 0.15 < tied["kin"] and tied["close"] > 0.4
    windy = shared(own * storm, mkt)
    assert abs(alone["storms"]) < 0.02 < 0.1 < windy["storms"] and windy["storm1"] > 0.5


def test_turns_see_overshooting():
    rng = np.random.default_rng(3)
    news, mkt = rng.normal(size=(40, 900)), 0.05 * rng.normal(size=900)
    fades = np.concatenate([np.ones(12), -np.ones(48) / 4]) / 4  # one more year of it, then four years back
    over = news + np.array([np.convolve(r, np.concatenate([[0], fades]))[:900] for r in news])
    plain, crowd = turns(news, mkt), turns(over, mkt)
    assert crowd["next12"] > plain["next12"] + 0.05 and crowd["next60"] < plain["next60"] - 0.1
    assert abs(plain["keeps5"]) < 0.15 and turns(news + mkt * 20 * rng.normal(size=(40, 1)), mkt)["keeps15"] > 0.8


def test_booms_can_be_counted_in_one_era_only():
    rng = np.random.default_rng(3)
    mkt, x = np.zeros(900), rng.normal(0, 0.09, (60, 900))
    whole, early, late = (booms(x, mkt, *k) for k in ((), (0, 522), (523,)))
    for s in whole[0]:
        assert len(early[0][s]) + len(late[0][s]) == len(whole[0][s]) > 0
    assert np.isclose(early[2] + late[2], whole[2])


def test_after_a_rise_sees_the_fall_the_flight_and_nothing_later():
    rng = np.random.default_rng(4)
    mkt, x = rng.normal(0, 0.05, 700), rng.normal(0, 0.03, (40, 700))
    plain = after(x, mkt)
    x[:, 100:120] += 0.045  # everybody rises by 0.9, then gives 0.48 back
    x[:, 124:148] -= 0.02
    a = after(x, mkt)
    assert a["fell3"] < plain["fell3"] - 0.2
    x[:, 120:144] -= 0.05 * (mkt[120:144] < -0.05)
    b = after(x, mkt)
    assert b["flight"] < a["flight"] - 0.01
    x[:, 522 + 24:] = 5.0
    assert after(x, mkt) == b


def test_brier_rewards_the_better_chances():
    def booms_with(*crashes):
        return {s: np.array([[c] + [0] * 8 for c in v], float).reshape(-1, 9) for s, v in zip((0.5, 1.0, 1.5), crashes)}, 0, 0

    seen = booms_with([1, 0, 0, 0], [1, 1], [1])
    good, chance, count = brier([booms_with([1, 0, 0, 0], [1, 1, 1, 0], [1])], seen)
    bad = brier([booms_with([1, 0, 0, 0], [0, 0, 0, 1], [0])], seen)[0]
    assert chance == [0.25, 0.75, 1.0] and count == [(1, 4), (2, 2), (1, 1)]
    assert np.isclose(good, (0.75 + 2 * 0.0625) / 7) and good < bad
