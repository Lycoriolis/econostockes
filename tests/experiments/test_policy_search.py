import numpy as np
import pytest
from experiments.economy.policy_search import (setting_to_configs, evaluate, known_answer, OBJECTIVES,
                                               DIALS_WITH_COOPS, DIALS_WITHOUT_COOPS)

BASE = dict(income_tax_rate=0.2, progressivity=0.0, wealth_tax_rate=0.0, estate_tax_rate=0.0,
            coop_share=0.0, state_share=0.0, bailout_prob=0.95, welfare_target="all")

def test_dial_spaces():
    assert "coop_share" in DIALS_WITH_COOPS and "coop_share" not in DIALS_WITHOUT_COOPS
    assert DIALS_WITH_COOPS["income_tax_rate"] == (0.0, 0.5)
    assert OBJECTIVES == ("output_per_head", "employment", "mobility_3m")

def test_setting_to_configs():
    system, policy = setting_to_configs(dict(BASE, coop_share=0.3, state_share=0.1, progressivity=0.2))
    assert system.firm_type_weights == pytest.approx((0.6, 0.3, 0.1))
    assert policy.income_tax_high_rate == pytest.approx(0.4) and policy.income_tax_threshold == 500
    assert policy.death_rate == pytest.approx(1 / 480)
    system, _ = setting_to_configs(dict(BASE, coop_share=0.9, state_share=0.2))
    assert sum(system.firm_type_weights) == pytest.approx(1.0) and system.firm_type_weights[0] == 0

@pytest.mark.slow
def test_evaluate_is_reproducible_and_complete():
    kw = dict(seeds=[0, 1], key=[9], n_agents=200, n_nodes=4, years=3, burn_in_years=1, workers=1)
    a, b = evaluate(BASE, **kw), evaluate(BASE, **kw)
    assert a == b
    for name in OBJECTIVES:
        assert set(a[name]) == {"mean", "sd", "values"} and len(a[name]["values"]) == 2

@pytest.mark.slow
def test_known_answer_quick():
    out = known_answer(seed=0, quick=True)
    assert {"estimate", "found_between", "passed", "changepoint", "method_note",
            "threshold_method"} <= set(out)
    assert {"breakpoint", "level", "slope", "rss"} == set(out["changepoint"])
    assert out["estimate"] == out["changepoint"]["breakpoint"]
    assert {"estimate", "found_between", "passed"} <= set(out["threshold_method"])

def test_first_crossing_brackets_and_interpolates():
    from experiments.economy.policy_search import first_crossing
    r = np.array([2.0, 0.5, 1.0, 1.5])
    out = first_crossing(r, np.array([0.5, 0.0, 0.0, 0.2]), 0.05)
    assert out["found_between"] == [1.0, 1.5] and out["estimate"] == pytest.approx(1.125)
    assert first_crossing(r, np.zeros(4), 0.05)["estimate"] is None

@pytest.mark.slow
def test_evaluate_does_not_depend_on_workers():
    kw = dict(seeds=[0, 1], key=[9], n_agents=200, n_nodes=4, years=3, burn_in_years=1)
    assert evaluate(BASE, workers=1, **kw) == evaluate(BASE, workers=2, **kw)

def test_changepoint_recovers_a_hand_made_breakpoint():
    from experiments.economy.policy_search import fit_changepoint
    rng = np.random.default_rng(3)
    r = np.linspace(0.25, 4.0, 40)
    y = 0.1 + 0.3 * np.maximum(r - 1.1, 0) + rng.normal(0, 0.005, r.size)
    fit = fit_changepoint(r, y)
    assert abs(fit["breakpoint"] - 1.1) < 0.05
    assert fit["level"] == pytest.approx(0.1, abs=0.01) and fit["slope"] == pytest.approx(0.3, abs=0.03)
    assert fit["rss"] >= 0


@pytest.mark.slow
def test_quick_search_structure(tmp_path):
    from experiments.economy.policy_search import run_policy_search
    r = run_policy_search(tmp_path, quick=True, seed=0)
    assert {"known_answer", "with_coops", "without_coops", "notes"} <= set(r)
    for name in ("with_coops", "without_coops"):
        s = r[name]
        assert {"sample", "sensitivity", "frontier_initial", "refinement", "frontier",
                "fresh_seeds", "frontier_fresh", "changed_definitions"} <= set(s)
        assert len(s["sample"]) == 20 and len(s["refinement"]) == 10
        assert set(s["sensitivity"]) == set(OBJECTIVES)
        assert [p["setting"]["welfare_target"] for p in s["sample"][:4]] == [
            "all", "unemployed", "all", "unemployed"]
        assert set(s["sensitivity_by_welfare_target"]) == {"all", "unemployed"}
        assert len(s["fresh_seeds"]) == len(s["frontier"])
        assert len(s["frontier_fresh"]["kept"]) == len(s["frontier"])
        assert set(s["changed_definitions"]) == {"mobility_1m", "mobility_6m"}
    assert "coop_share" not in r["without_coops"]["sample"][0]["setting"]
    assert (tmp_path / "policy_search.json").exists()
    assert (tmp_path / "policy_search_timing.json").exists()
    assert len(list(tmp_path.glob("policy_search_*.png"))) == 6


@pytest.mark.slow
def test_batch_evaluation_matches_evaluate_for_any_worker_count():
    from experiments.economy.policy_search import evaluate_batch
    kw = dict(n_agents=200, n_nodes=4, years=2, burn_in_years=1)
    other = dict(BASE, coop_share=0.5, welfare_target="unemployed")
    jobs = [(BASE, [1, 2], [0, 0, 0, 0]), (other, [1, 2], [0, 0, 0, 1])]
    one = evaluate_batch(jobs, workers=1, **kw)
    assert one == evaluate_batch(jobs, workers=3, **kw)
    assert one[1] == evaluate(other, seeds=[1, 2], key=[0, 0, 0, 1], workers=1, **kw)


def test_refinement_perturbs_continuous_dials_within_range():
    from experiments.economy.policy_search import refine_settings
    base = [dict(BASE, welfare_target="unemployed"), dict(BASE, income_tax_rate=0.5)]
    dials = DIALS_WITH_COOPS
    a = refine_settings(base, 5, dials, np.random.default_rng([1, 2]))
    assert a == refine_settings(base, 5, dials, np.random.default_rng([1, 2]))
    assert [s["welfare_target"] for s in a] == ["unemployed", "all"] * 2 + ["unemployed"]
    for s in a:
        for name, (lo, hi) in dials.items():
            assert lo <= s[name] <= hi
    assert a[0]["income_tax_rate"] != BASE["income_tax_rate"]
    with pytest.raises(ValueError, match="base"):
        refine_settings([], 3, dials, np.random.default_rng(0))


def test_run_policy_search_rejects_bad_arguments(tmp_path):
    from experiments.economy.policy_search import run_policy_search
    with pytest.raises(ValueError, match="seed"):
        run_policy_search(tmp_path, seed=-1)
    with pytest.raises(ValueError, match="workers"):
        run_policy_search(tmp_path, workers=0)


def test_random_streams_never_coincide():
    """SeedSequence ignores trailing zeros, so keys are compared with them stripped."""
    from experiments.economy.policy_search import stream_keys
    keys = stream_keys(seed=0, quick=False, n_frontier=200)
    stripped = [tuple(np.trim_zeros(np.array(k), "b")) for k in keys]
    assert len(set(stripped)) == len(stripped)


@pytest.mark.parametrize("bad", [float("nan"), -0.1])
def test_invalid_progressivity_raises(bad):
    with pytest.raises(ValueError, match="progressivity"):
        setting_to_configs(dict(BASE, progressivity=bad))
