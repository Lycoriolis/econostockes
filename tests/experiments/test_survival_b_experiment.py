"""The survival plan-B experiment: arm configurations and a quick end-to-end run."""

import dataclasses
import json
import time

import pytest
from experiments.money import survival_a, survival_b

# Each step's arm against its baseline: the survival config fields that differ.
STEPS = {
    "books_owner": ("books", {"working_owner"}),
    "types": ("books_owner", {"firm_types"}),
    "types_flat": ("types", {"type_sd"}),
    "learning": ("types", {"learning_exit"}),
    "learning_no_owner": ("learning", {"working_owner"}),
    "customers": ("learning", {"customer_capital"}),
    "founding": ("customers", {"occupational_founding"}),
}
SWEEPS = {
    "types": {"type_sd": (0.15, 0.35), "type_rho": (1, 0.99)},
    "learning": {"outside_h": (0.2, 0.5)},
    "founding": {"h_dispersion": (0.25, 1)},
}


def _diff(a: str, b: str) -> set[str]:
    """The config fields in which arms `a` and `b` differ ("capital.<f>" for capital fields)."""
    _, _, _, ca, sa = survival_b.arm_config(a)
    _, _, _, cb, sb = survival_b.arm_config(b)
    out = set()
    for name, x, y in (("capital", ca, cb), ("survival", sa, sb)):
        dx, dy = dataclasses.asdict(x), dataclasses.asdict(y)
        out |= {(k if name == "survival" else f"capital.{k}") for k in dx if dx[k] != dy[k]}
    return out


def test_arm_configs_b():
    assert survival_b.arm_config("books") == survival_a.arm_config("books")
    assert survival_b.baseline_of("books") is None
    assert survival_b.arm_config("types_flat")[4].type_sd == 0
    for arm, (base, fields) in STEPS.items():
        assert survival_b.baseline_of(arm) == base, arm
        assert _diff(arm, base) == fields, arm
    n_sweeps = 0
    for base, sweeps in SWEEPS.items():
        for field, values in sweeps.items():
            for v in values:
                arm = f"{base}_{field}_{v}"
                assert survival_b.baseline_of(arm) == base, arm
                assert _diff(arm, base) == {field}, arm
                assert getattr(survival_b.arm_config(arm)[4], field) == v, arm
                n_sweeps += 1
    assert set(survival_b.ARMS) == {"books", *STEPS} | {
        f"{b}_{f}_{v}" for b, s in SWEEPS.items() for f, vs in s.items() for v in vs}
    assert len(survival_b.ARMS) == 1 + len(STEPS) + n_sweeps
    for arm in survival_b.ARMS:
        assert survival_b.arm_config(arm)[4].record_survival, arm
    with pytest.raises(ValueError, match="nope"):
        survival_b.arm_config("nope")
    with pytest.raises(ValueError, match="nope"):
        survival_b.baseline_of("nope")


@pytest.mark.slow
def test_quick_experiment_b_writes_json(tmp_path):
    # plan A's quick books rows, the reference of `books_matches_survival_a` (pre-flight S6)
    survival_a.run_experiment(tmp_path, quick=True, seeds=(0, 1), arms=("books",))
    started = time.perf_counter()
    result = survival_b.run_experiment(tmp_path, quick=True, seeds=(0, 1),
                                       arms=("books", "books_owner", "founding"))
    assert time.perf_counter() - started <= 30
    assert json.loads((tmp_path / "survival_b.json").read_text()) == result
    checks = result["checks"]
    assert set(checks) == {"identity_exact", "bank_books_exact", "capital_identity_exact",
                           "firm_cash_exact", "pool_exact", "nonnegative",
                           "books_matches_survival_a"}
    assert all(v is True for v in checks.values()), checks
    assert result["baselines"] == {"books": None, "books_owner": "books",
                                   "founding": "customers"}
    assert set(result["steps"]) == {"books_owner"}
    founding = result["rows"]["founding"][0]
    for key in ("survival_12m", "survival_employer_firms_12m", "survival_employer_firms_60m",
                "survival_employer_firms_120m", "solo_share", "noise_spread_ratio",
                "entrant_type_gap", "heads_share", "labour_force_u", "searching_unemployment",
                "occupational_foundings"):
        assert key in founding, key
    assert set(founding["hazard_size_b"]) == {"0", "1_4", "5_plus"}
    assert "outside_option" in founding["exits"]
    assert founding["exits"]["outside_option"] > 0
    assert sum(founding["exits"].values()) == (sum(founding["exits_age"].values())
                                               + founding["exits_unbinned_age"])
    assert set(founding["foundings_by_status"]) == {"employed", "unemployed", "owner",
                                                    "unbinned"}
    assert founding["occupational_foundings"]["total"] > 0
    assert founding["owner_sacrifice"]["n"] > 0
    assert set(founding["welfare_vs_wage"]) == {"welfare_per_recipient", "mean_net_wage",
                                                "ratio"}
    assert founding["solo_share"] > 0 and founding["noise_spread_ratio"] > 0
    books = result["rows"]["books"][0]
    assert books["solo_share"] == 0 and books["occupational_foundings"]["total"] == 0
    assert books["noise_spread_ratio"] is None and books["entrant_type_gap"] is None
    assert result["targets"] and all("source" in t and "built_in" in t
                                     for t in result["targets"])
    # final-review minor 5: plan A's first-dormant employer reading stays in the books rows
    # only (the S6 comparison); plan B's employer reading is survival_employer_firms_*
    assert "survival_employer_12m" in books and "median_life_employer" in books
    assert "survival_employer_12m" not in founding and "median_life_employer" not in founding
    assert not any(f.startswith("survival_employer_") and "firms" not in f
                   for t in result["targets"] for f in t["fields"])
    # final-review minor 2: buffers of employer and solo firms apart
    assert founding["buffer_days_employer"]["n"] > 0 and founding["buffer_days_solo"]["n"] > 0
    assert (founding["buffer_days_employer"]["n"] + founding["buffer_days_solo"]["n"]
            == founding["buffer_days"]["n"])


def test_books_check_compares_with_survival_a(tmp_path):
    """S6: `books_matches_survival_a` compares the `books` rows field by field with
    `survival_a.json`'s on every seed (fields in both); None with a note when that file or the
    seed is absent."""
    row = {"a": 1.0, "b": {"x": None, "y": 2}, "c": 3}
    ref = {"rows": {"books": [{"a": 1.0, "b": {"x": None, "y": 2}, "d": 4}]}, "seeds": [0],
           "size": {"months": 48}}
    path = tmp_path / "survival_a.json"
    path.write_text(json.dumps(ref))
    size = {"months": 48}
    assert survival_b._books_matches(path, {0: row}, size) is True
    assert survival_b._books_matches(path, {0: {**row, "a": 2.0}}, size) is False
    assert survival_b._books_matches(path, {1: row}, size) is None  # seed not in the file
    assert survival_b._books_matches(path, {0: row}, {"months": 360}) is None  # other size
    assert survival_b._books_matches(tmp_path / "none.json", {0: row}, size) is None
    # D18-2: rows that share no compared key do not pass vacuously, at the top or nested
    assert survival_b._books_matches(path, {0: {"z": 1}}, size) is False
    assert survival_b._books_matches(path, {0: {**row, "b": {"q": 1}}}, size) is False
    assert survival_b._common_equal({}, {}) is True
