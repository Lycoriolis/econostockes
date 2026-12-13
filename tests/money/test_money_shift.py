import numpy as np
import pytest
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.shocks import pattern_targets, place_pattern, shift_money

WAVE = np.array([1.0, 0.0, -1.0, 0.0])

def economy(kind="ring", k=4, n=400, seed=0, money=None, **kw):
    rng = np.random.default_rng(seed)
    return Economy(EconomyConfig(n_agents=n, **kw), build_graph(k, kind, rng), rng,
                   money_config=money)

def by_hand(money, home):
    e = economy(kind="complete", k=2, n=len(money))
    e.money[:] = money; e.home[:] = home
    return e

def held(e):
    return np.bincount(e.home, weights=e.money, minlength=e.graph.n_nodes).astype(np.int64)

def history(recs, e):
    return ([r.class_counts.tolist() for r in recs], [r.flows.tolist() for r in recs],
            e.money.tolist(), e.home.tolist(), e.employer.tolist())

def test_targets_in_whole_coins():
    assert pattern_targets(4000, WAVE, 0.3).tolist() == [1300, 1000, 700, 1000]
    assert pattern_targets(1001, WAVE, 0.3).tolist() == [326, 250, 175, 250]
    assert pattern_targets(1003, np.array([1.0, -1.0, 1.0, -1.0]), 0.0).tolist() == [251, 251, 251, 250]
    cosine = np.cos(2 * np.pi * np.arange(16) / 8)
    t = pattern_targets(320_001, cosine, 0.3)
    assert t.dtype == np.int64 and t.sum() == 320_001
    assert np.abs(t - 320_001 / 16 * (1 + 0.3 * cosine)).max() < 1

@pytest.mark.parametrize("args,name", [
    ((-1, WAVE, 0.3), "total_money"),
    ((4000.0, WAVE, 0.3), "total_money"),
    ((4000, np.array([1.0, 0.0, 0.0, 0.0]), 0.3), "pattern"),
    ((4000, np.array([1.0, np.nan, -1.0, 0.0]), 0.3), "pattern"),
    ((4000, WAVE, 1.5), "size"),
    ((4000, WAVE, float("nan")), "size"),
])
def test_bad_targets_raise(args, name):
    with pytest.raises(ValueError, match=name):
        pattern_targets(*args)

def test_shift_takes_and_gives_in_proportion():
    e = by_hand([10, 0, 5, 3, 2, 0], [0, 1, 0, 1, 0, 1])
    shift_money(e, np.array([-6, 6]))
    # market 0 holds 10, 5, 2: six seventeenths of each is 3.53, 1.76, 0.71, so 3, 2, 1
    assert e.money.tolist() == [7, 0, 3, 9, 1, 0]

def test_a_market_holding_nothing_shares_equally():
    e = by_hand([7, 0, 0, 0], [0, 1, 1, 1])
    shift_money(e, np.array([-7, 7]))
    assert e.money.tolist() == [0, 3, 2, 2]

def test_ties_go_to_the_lowest_index():
    e = by_hand([5, 5, 5, 0], [0, 0, 0, 1])
    shift_money(e, np.array([-2, 2]))
    assert e.money.tolist() == [4, 4, 5, 2]

def test_a_running_economy_keeps_its_total_and_draws_nothing():
    e = economy(seed=3)
    run(e, 6)
    before, state = held(e), e.rng.bit_generator.state
    shift_money(e, np.array([-500, 200, 300, 0]))
    assert (held(e) - before).tolist() == [-500, 200, 300, 0]
    assert e.total_money() == 40_000 and (e.money >= 0).all()
    assert e.rng.bit_generator.state == state

def test_zero_shifts_change_nothing():
    a, b = economy(seed=5), economy(seed=5)
    ra = run(a, 12)
    rb = []
    for _ in range(12):
        shift_money(b, np.zeros(4, dtype=np.int64))
        rb.append(b.step_month())
    assert history(ra, a) == history(rb, b)

def test_placing_sets_every_market_and_placing_again_moves_nothing():
    e = economy(seed=1)
    run(e, 6)
    targets = place_pattern(e, WAVE, 0.3)
    assert targets.tolist() == [13_000, 10_000, 7_000, 10_000] and held(e).tolist() == targets.tolist()
    money = e.money.copy()
    place_pattern(e, WAVE, 0.3)
    assert e.money.tolist() == money.tolist()

def test_money_is_conserved_under_a_hold():
    e = economy(k=8, n=800, seed=2)
    wave = np.cos(2 * np.pi * np.arange(8) / 4)
    for _ in range(12):
        place_pattern(e, wave, 0.3)
        assert e.step_month().total_money == 80_000
    assert (e.money >= 0).all()

@pytest.mark.parametrize("coins", [
    np.array([-5, 5, 1, 0]),                 # does not sum to zero
    np.array([-5, 5, 0]),                    # one number per market
    np.array([-5.0, 5.0, 0.0, 0.0]),         # whole coins
    np.array([-10_001, 10_001, 0, 0]),       # more than market 0 holds
])
def test_bad_shifts_raise_and_move_nothing(coins):
    e = economy()
    with pytest.raises(ValueError, match="coins_by_node"):
        shift_money(e, coins)
    assert e.money.tolist() == [100] * 400

def test_a_market_without_residents_cannot_be_given_coins():
    e = by_hand([10, 5, 5, 0], [0, 0, 0, 0])
    with pytest.raises(ValueError, match="coins_by_node"):
        shift_money(e, np.array([-5, 5]))
    assert e.money.tolist() == [10, 5, 5, 0]

def test_bank_books_refuse():
    e = economy(money=MoneyConfig(bank_enabled=True))
    with pytest.raises(ValueError, match="bank"):
        shift_money(e, np.array([-5, 5, 0, 0]))
