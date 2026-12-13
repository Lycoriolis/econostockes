import numpy as np
import pytest
from econostockes import transport as tr
from econostockes.graph import build_graph
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS

RING = build_graph(16, "ring", np.random.default_rng(0))
WAVE = tr.cosine_pattern(np.arange(16), 8)
LAM = tr.shrink_factor(8)
MEAN = 20_000.0
RING4 = build_graph(4, "ring", np.random.default_rng(0))
WAVE4 = tr.cosine_pattern(np.arange(4), 4)

def seep(money, d):
    """One month of a made-up diffusion: every market sends `d` of its money to each neighbour."""
    flow = np.zeros((16, 16))
    for i, near in enumerate(RING.neighbors):
        flow[i, near] = d * money[i]
    return flow, money - flow.sum(axis=1) + flow.sum(axis=0)

def test_spent_share():
    assert tr.spent_share(1) == 0.5
    assert tr.spent_share(3200) == pytest.approx(0.39350, abs=1e-5)
    assert tr.spent_share(3200) / 3 == pytest.approx(0.131, abs=5e-4)      # K5 on a ring
    assert tr.spent_share(7200) / 5 == pytest.approx(0.079, abs=5e-4)      # K5 on the grid

def test_pattern_and_shrink_factor():
    assert tr.cosine_pattern(np.arange(4), 4) == pytest.approx([1, 0, -1, 0], abs=1e-12)
    assert tr.shrink_factor(4) == pytest.approx(2.0) and LAM == pytest.approx(2 - 2 ** 0.5)
    grid = tr.cosine_pattern(np.arange(36) % 6, 6)          # along one axis of the 6 x 6 grid
    assert grid[:6] == pytest.approx(grid[30:]) and abs(grid.sum()) < 1e-12

def test_pattern_size():
    x = 0.3 * WAVE + 0.1 * tr.cosine_pattern(np.arange(16), 4) + 5.0
    assert tr.pattern_size(x, WAVE) == pytest.approx(0.3)
    assert tr.pattern_size(np.stack([x, 2 * x]), WAVE) == pytest.approx([0.3, 0.6])
    x[3] = np.nan
    assert np.isnan(tr.pattern_size(x, WAVE))

def test_a_made_up_diffusion_gives_back_its_coefficient():
    money = MEAN * (1 + 0.3 * WAVE)
    flow, after = seep(money, 0.2)
    end = tr.pattern_size(after / MEAN - 1, WAVE)
    assert tr.diffusion_from_sizes(0.3, end, LAM) == pytest.approx(0.2)                 # from a hold
    assert tr.diffusion_from_flow(flow, WAVE, MEAN, 0.3, LAM) == pytest.approx(0.2)     # from its flows
    assert tr.edge_net(flow, RING.edges) == pytest.approx(0.2 * MEAN * 0.3 * tr.edge_gap(WAVE, RING.edges))
    for _ in range(2):
        _, after = seep(after, 0.2)
    ratio = tr.pattern_size(after / MEAN - 1, WAVE) / 0.3
    assert ratio == pytest.approx((1 - 0.2 * LAM) ** 3)
    assert tr.decay_coefficient(ratio, 3, LAM) == pytest.approx(0.2)                    # from a decay
    assert np.isnan(tr.decay_coefficient(-0.1, 3, LAM)) and np.isnan(tr.diffusion_from_sizes(0.0, 0.1, LAM))

def test_made_up_flows_satisfy_the_identity():
    # K8: the change in a pattern's size is what the month's flows carried along it
    rng = np.random.default_rng(0)
    money = np.rint(MEAN * (1 + 0.3 * WAVE))
    kinds = rng.integers(0, 500, (3, 16, 16)).astype(float)
    after = money - kinds.sum(axis=(0, 2)) + kinds.sum(axis=(0, 1))
    start, end = (tr.pattern_size(m / MEAN - 1, WAVE) for m in (money, after))
    parts = [tr.diffusion_from_flow(f, WAVE, MEAN, start, LAM) for f in kinds]
    assert sum(parts) == pytest.approx(tr.diffusion_from_sizes(start, end, LAM), abs=1e-12)

def test_a_slow_second_stock_gives_back_first_steady_and_build_up():
    money = MEAN * (1 + 0.3 * WAVE)
    spending = [tr.diffusion_from_flow(seep(money, 0.13)[0], WAVE, MEAN, 0.3, LAM)] * 24
    wages = [tr.diffusion_from_flow(seep(money, 0.2 * (1 - 0.6 ** t))[0], WAVE, MEAN, 0.3, LAM)
             for t in range(1, 25)]                       # the wage flow builds month by month
    first, steady = tr.first_and_steady(np.add(spending, wages), 13)
    assert first == pytest.approx(0.13 + 0.08)
    assert steady == pytest.approx(0.33 - 0.2 * np.mean(0.6 ** np.arange(13, 25)))
    assert tr.build_up_month(wages, tr.first_and_steady(wages, 13)[1]) == 2
    assert tr.build_up_month(spending, 0.13) == 1
    assert tr.build_up_month([-0.1, -0.6], -1.0) == 2
    assert tr.build_up_month([0.0, 0.01], 1.0) is None
    assert tr.build_up_month([1.0], 0.0) is None and tr.build_up_month([1.0], np.nan) is None

def test_jobs_between_and_their_imbalance():
    c, w, u = CAPITALISTS, WORKERS, UNEMPLOYED
    home = np.array([0, 0, 1, 1, 2, 2])
    cls = np.array([c, w, w, w, u, c])
    firm = np.array([0, 0, 0, 5, -1, 5])                 # agents 1 and 2 work for 0, agent 3 for 5
    assert tr.jobs_between(home, cls, firm, 3).tolist() == [[1, 1, 0], [0, 0, 0], [0, 1, 0]]
    jobs = np.zeros((4, 4), dtype=np.int64)
    jobs[0, 1] = jobs[0, 3] = jobs[1, 2] = jobs[3, 2] = 5    # heads on the richer side of each edge
    jobs[1, 0] = jobs[3, 0] = jobs[2, 1] = jobs[2, 3] = 2
    # 3 net jobs on each of 4 edges, each across a money difference of 0.3
    assert tr.imbalance_size(jobs, WAVE4, RING4.edges, 0.3) == pytest.approx(10.0)

def test_rule_spending():
    money = np.array([1300.0, 1000.0, 700.0, 1000.0])
    flat = tr.rule_spending(money, np.ones(4), RING4.neighbors, 0.3)
    assert flat[0] == pytest.approx([0, 130, 0, 130]) and flat[2, 1] == pytest.approx(70)
    # K5: with shoppers blind to price the rule is a diffusion of the spent share over d + 1
    assert tr.diffusion_from_flow(flat, WAVE4, 1000.0, 0.3, tr.shrink_factor(4)) == pytest.approx(0.1)
    priced = tr.rule_spending(money, np.array([1.0, 2.0, 1.0, 2.0]), RING4.neighbors, 0.3)
    assert priced[0, 1] == pytest.approx(0.3 * 1300 * 2 / 5)
    assert priced[1, 0] == pytest.approx(0.3 * 1000 * 1 / 4)

def test_share_check():
    # K3: of the spending that leaves a market, the share each neighbour gets
    rng = np.random.default_rng(1)
    tri = build_graph(3, "complete", rng)
    out = rng.uniform(500, 1500, (40, 3))
    shares = np.stack([tr.rule_spending(np.ones(3), w, tri.neighbors, 1.0)
                       for w in rng.uniform(0.5, 2.0, (40, 3))])
    shares /= shares.sum(axis=2, keepdims=True)
    gap, slope = tr.share_check(out[:, :, None] * shares, shares)
    assert gap == pytest.approx(0.0, abs=1e-12) and slope == pytest.approx(1.0)
    evenly = out[:, :, None] * (shares > 0) / 2          # shoppers who ignore the weights
    gap, slope = tr.share_check(evenly, shares)
    assert gap > 0.001 and slope == pytest.approx(0.0, abs=1e-12)
    gap, slope = tr.share_check(evenly, (shares > 0) / 2)
    assert gap == pytest.approx(0.0, abs=1e-12) and np.isnan(slope)

def test_dip_and_rebound():
    curve = np.array([0.6, 0.3, 0.0, -0.2, -0.3, -0.2, 0.0, 0.1, 0.2, 0.1, 0.0, 0.0])
    paths = curve + np.array([[-0.03], [0.0], [0.03]])       # three seeds, the same curve shifted
    dip, rebound = tr.dip_and_rebound(paths, window=3)
    se = 0.03 / 3 ** 0.5
    assert dip["start"] == 4 and dip["mean"] == pytest.approx(-0.7 / 3)
    assert dip["se"] == pytest.approx(se) and dip["in_se"] == pytest.approx(-0.7 / 3 / se)
    assert rebound["start"] == 8 and rebound["mean"] == pytest.approx(0.4 / 3)
    assert rebound["in_se"] == pytest.approx(0.4 / 3 / se)
    assert tr.dip_and_rebound(np.abs(paths), window=3) == (None, None)
    dip, rebound = tr.dip_and_rebound(paths[:, :7], window=3)    # nothing left after the dip
    assert dip["start"] == 4 and rebound is None
    dip, _ = tr.dip_and_rebound(paths[:1], window=3)             # one seed has no spread
    assert dip["start"] == 4 and np.isnan(dip["se"]) and np.isnan(dip["in_se"])
    assert tr.dip_and_rebound(paths[:, :2], window=3) == (None, None)

def test_a_straight_profile_gives_back_its_slope():
    steps = np.abs(np.arange(16) - 8)                       # steps round the ring from market 8
    x = 0.2 - 0.05 * steps
    x[8] += 0.3; x[0] -= 0.3                                # the fed and the drained market stand off the line
    profile = tr.arc_profile(x, 8)
    assert profile[0] == pytest.approx(0.5) and profile[1:8] == pytest.approx(0.2 - 0.05 * np.arange(1, 8))
    fall, r2 = tr.fall_per_edge(profile)
    assert fall == pytest.approx(0.05) and r2 == pytest.approx(1.0)
    assert tr.pump_coefficient(400, 20_000, fall) == pytest.approx(0.4)
    assert np.isnan(tr.pump_coefficient(400, 20_000, 0.0))
    flow = np.zeros((16, 16))
    for i in range(1, 9):                                   # 700 coins a month towards market 0, 300 back
        flow[i, i - 1], flow[i - 1, i] = 700, 300
        flow[16 - i, (17 - i) % 16], flow[(17 - i) % 16, 16 - i] = 700, 300
    assert tr.arc_flow(flow, 8) == pytest.approx(400)
    assert tr.arc_flow(np.stack([flow, 2 * flow]), 8) == pytest.approx([400, 800])
    for bad in (np.zeros(5), np.zeros(2)):
        with pytest.raises(ValueError, match="values"):
            tr.arc_profile(bad, 0)

def test_lagged_coefficients_recover_a_known_law():
    rng = np.random.default_rng(2)
    x = tr.edge_gap(rng.normal(0, 0.1, (200, 16)), RING.edges)
    p = tr.edge_gap(rng.normal(0, 0.2, (200, 16)), RING.edges)
    flow = np.zeros_like(x)
    flow[1:] = 0.2 * x[:-1] + 0.05 * p[:-1] + 0.001         # this month's flow, last month's differences
    assert tr.lagged_coefficients(flow, [x, p]) == pytest.approx([0.2, 0.05])
    assert tr.lagged_coefficients(flow, [x]) == pytest.approx([0.2], abs=0.02)
    flow[5, 3] = np.nan
    assert tr.lagged_coefficients(flow, [x, p]) == pytest.approx([0.2, 0.05])
    assert np.isnan(tr.lagged_coefficients(flow, [0 * x, p])).all()      # a push that never varies
    assert np.isnan(tr.lagged_coefficients(flow[:1], [x[:1]])).all()     # no month to pair

def test_gap_in_se():
    assert tr.gap_in_se([1.0, 2.0, 4.0], [0.5, 1.0, 2.0], paired=True) == pytest.approx(7 ** 0.5)
    assert tr.gap_in_se([1.0, 3.0], [0.0, 0.0, 0.0], paired=False) == pytest.approx(2.0)
    assert np.isnan(tr.gap_in_se([0.0, 0.0], [0.0, 0.0], paired=True))      # no spread at all
    assert np.isnan(tr.gap_in_se([1.0], [0.0], paired=True))
    assert np.isnan(tr.gap_in_se([1.0], [0.0, 1.0], paired=False))
    with pytest.raises(ValueError, match="pair"):
        tr.gap_in_se([1.0, 2.0], [1.0, 2.0, 3.0], paired=True)

@pytest.mark.parametrize("flow_gap,state_gap,overshoot,expected", [
    (0.5, -1.0, False, 1),        # neither sign
    (5.0, -4.0, False, 2),        # a larger steady flow and a faster decay after a hold
    (-5.0, 4.0, False, 2),        # the reverse
    (5.0, -4.0, True, 3),
    (5.0, 4.0, True, 3),
    (5.0, 4.0, False, 4),         # both signs, pointing apart
    (5.0, -1.0, False, 4),        # one sign without the other
    (0.5, -4.0, False, 4),
    (0.5, -1.0, True, 4),         # an overshoot without both signs
    (float("nan"), -4.0, False, 4),
    (3.0, -3.0, False, 1),        # three standard errors exactly is not "more than three"
])
def test_verdict(flow_gap, state_gap, overshoot, expected):
    assert tr.verdict(flow_gap, state_gap, overshoot) == expected


def test_seeds_that_agree_exactly_have_no_spread():
    assert np.isnan(tr.gap_in_se([0.308] * 20, [0.117] * 20, paired=True))
    assert np.isnan(tr.gap_in_se([0.1] * 3, [0.0] * 3, paired=True))
    assert np.isnan(tr.gap_in_se([0.1] * 10, [0.3] * 20, paired=False))
    assert tr.verdict(tr.gap_in_se([0.308] * 20, [0.117] * 20, paired=True),
                      tr.gap_in_se([0.542] * 20, [0.755] * 20, paired=True), False) == 4
    curve = np.array([0.6, 0.3, 0.0, -0.2, -0.3, -0.2, 0.0, 0.1, 0.2, 0.1, 0.0, 0.0])
    for n in (10, 20):
        dip, rebound = tr.dip_and_rebound(np.tile(curve, (n, 1)), window=3)
        for found in (dip, rebound):
            assert found["se"] == 0.0 and np.isnan(found["in_se"])
    rng = np.random.default_rng(2)
    x = tr.edge_gap(rng.normal(0, 0.1, (200, 16)), RING.edges)
    flow = 0.2 * np.roll(x, 1, axis=0)
    assert np.isnan(tr.lagged_coefficients(flow, [np.full_like(x, 0.3)])).all()
    assert tr.fall_per_edge(np.array([0.9, 0.1, 0.1, 0.1, 0.1, 0.5])) [0] == 0.0
    assert np.isnan(tr.fall_per_edge(np.array([0.9, 0.1, 0.1, 0.1, 0.1, 0.5]))[1])


@pytest.mark.parametrize("call", [
    lambda: tr.first_and_steady([1.0, 2.0], 0),
    lambda: tr.first_and_steady([1.0, 2.0], -5),
    lambda: tr.dip_and_rebound(np.zeros((2, 8)), window=0),
    lambda: tr.dip_and_rebound(np.zeros((2, 8)), window=-1),
    lambda: tr.spent_share(float("nan")),
    lambda: tr.spent_share(0),
    lambda: tr.shrink_factor(float("nan")),
    lambda: tr.cosine_pattern(np.arange(4), float("nan")),
    lambda: tr.decay_coefficient(0.5, float("nan"), 0.5),
    lambda: tr.arc_profile(np.arange(16.0), 20),
    lambda: tr.arc_profile(np.arange(16.0), -1),
    lambda: tr.arc_flow(np.zeros((16, 16)), 16),
])
def test_invalid_parameters_raise_naming_them(call):
    with pytest.raises(ValueError, match="steady_from|window|n_agents|length|months|fed"):
        call()


def test_first_and_steady_beyond_the_last_month_is_nan():
    first, steady = tr.first_and_steady([1.0, 2.0], 5)
    assert first == 1.0 and np.isnan(steady)


def test_a_zero_divisor_gives_nan_without_a_warning():
    assert np.isnan(tr.pattern_size(WAVE, np.ones(16)))
    assert np.isnan(tr.pattern_size(WAVE, np.full(16, 0.1)))
    assert np.isnan(tr.diffusion_from_sizes(0.3, 0.2, 0.0))
    assert np.isnan(tr.pump_coefficient(400, 0.0, 0.05))
    flow = np.ones((16, 16))
    for args in ((WAVE, MEAN, 0.0, LAM), (WAVE, 0.0, 0.3, LAM), (WAVE, MEAN, 0.3, 0.0)):
        assert np.isnan(tr.diffusion_from_flow(flow, *args))


# ---- returns measures (task 4) ----

def test_coin_return_per_market():
    home = np.array([0, 0, 1, 1, 1, 0])
    cls = np.array([CAPITALISTS, CAPITALISTS, CAPITALISTS, WORKERS, UNEMPLOYED, WORKERS])
    revenue = np.array([30.0, 50.0, 12.0, 99.0, 99.0, 99.0])
    wages = np.array([20.0, 20.0, 0.0, 99.0, 99.0, 99.0])
    out = tr.coin_return(home, cls, revenue, wages, 3)
    assert out[0] == pytest.approx((80 - 40) / 40)
    assert np.isnan(out[1])          # no wages paid
    assert np.isnan(out[2])          # no capitalists


def test_coin_return_of_every_owner_ignores_class():
    home = np.array([0, 0, 1, 1, 1, 0])
    cls = np.array([CAPITALISTS, CAPITALISTS, CAPITALISTS, WORKERS, UNEMPLOYED, WORKERS])
    revenue = np.array([30.0, 50.0, 12.0, 99.0, 99.0, 99.0])
    wages = np.array([20.0, 20.0, 0.0, 99.0, 99.0, 99.0])
    out = tr.coin_return(home, cls, revenue, wages, 3, capitalists_only=False)
    assert out[0] == pytest.approx((179 - 139) / 139)
    assert out[1] == pytest.approx((210 - 198) / 198)
    assert np.isnan(out[2])          # nobody there
    same = tr.coin_return(home, cls, revenue, wages, 3, capitalists_only=True)
    assert np.array_equal(same, tr.coin_return(home, cls, revenue, wages, 3), equal_nan=True)


def _rows(closed, default, shoppers, movers, ret):
    return {"closed": {"x": closed}, "default": {"x": default, "return_pattern": ret},
            "shoppers": {"x": shoppers}, "movers": {"x": movers}}


ZERO = [0.01, -0.01, 0.02, -0.02, 0.0]
UP = [0.5, 0.6, 0.55, 0.45, 0.5]
DOWN = [-0.5, -0.6, -0.55, -0.45, -0.5]


def test_returns_verdict_numbers():
    assert tr.read_returns_verdict(_rows(UP, UP, UP, UP, UP))["number"] == 0
    v = tr.read_returns_verdict(_rows(ZERO, ZERO, UP, UP, UP))
    assert v["number"] == 1 and v["routes"] is None and v["gap"] is None
    assert tr.read_returns_verdict(_rows(ZERO, UP, UP, ZERO, ZERO))["number"] == 2
    assert tr.read_returns_verdict(_rows(ZERO, DOWN, DOWN, ZERO, ZERO))["number"] == 3


def test_returns_verdict_routes_and_gap():
    v = tr.read_returns_verdict(_rows(ZERO, UP, UP, ZERO, ZERO))
    assert v["routes"] == "shoppers" and v["gap"] == "closes"
    assert tr.read_returns_verdict(_rows(ZERO, UP, ZERO, UP, UP))["routes"] == "movers"
    assert tr.read_returns_verdict(_rows(ZERO, UP, UP, UP, UP))["routes"] == "both"
    v = tr.read_returns_verdict(_rows(ZERO, UP, ZERO, ZERO, UP))
    assert v["routes"] == "only together" and v["gap"] == "stays"
    # a route with the opposite sign does not count
    assert tr.read_returns_verdict(_rows(ZERO, UP, DOWN, ZERO, ZERO))["routes"] == "only together"
    assert set(v["gaps_se"]) >= {"closed", "default", "shoppers", "movers", "return_pattern"}


NAN = [float("nan")] * 5


def test_returns_verdict_nan_is_undetermined():
    v = tr.read_returns_verdict(_rows(NAN, UP, UP, UP, UP))
    assert v["number"] is None and v["name"] == "undetermined" and v["nan_inputs"] == ["closed"]
    v = tr.read_returns_verdict(_rows(ZERO, NAN, UP, UP, UP))
    assert v["number"] is None and v["nan_inputs"] == ["default"]
    v = tr.read_returns_verdict(_rows(ZERO, UP, UP, UP, NAN))
    assert v["number"] == 2 and v["gap"] is None and v["routes"] == "both"
    assert v["nan_inputs"] == ["return_pattern"]
    v = tr.read_returns_verdict(_rows(ZERO, UP, NAN, UP, UP))
    assert v["number"] == 2 and v["routes"] is None and v["nan_inputs"] == ["shoppers"]


def test_returns_verdict_three_routes_and_exact_agreement():
    v = tr.read_returns_verdict(_rows(ZERO, DOWN, DOWN, DOWN, DOWN))
    assert v["number"] == 3 and v["routes"] == "both"
    assert tr.read_returns_verdict(_rows(ZERO, DOWN, DOWN, UP, DOWN))["routes"] == "shoppers"
    assert tr._from_zero([0.0, 0.0, 0.0]) == 0.0
    assert tr._from_zero([0.5, 0.5]) == float("inf")
    assert tr._from_zero([-0.5, -0.5]) == float("-inf")
    v = tr.read_returns_verdict(_rows([0.0] * 3, [0.4] * 3, [0.4] * 3, [0.0] * 3, [0.0] * 3))
    assert v["number"] == 2 and v["routes"] == "shoppers" and v["gap"] == "closes"
