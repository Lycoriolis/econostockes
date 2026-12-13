"""The survival plan-A experiment: arm configurations, the recoveries record and a quick
end-to-end run."""

import dataclasses
import json

import pytest
from econostockes.survival import SurvivalConfig
from experiments.money import capital_a, survival_a
from test_survival_helpers import survival_economy

# Each step's arm against its baseline: the config fields that differ, as
# "capital.<field>" or "survival.<field>".
_L1 = {"survival.posted_wage", "survival.wage_search", "survival.vacancy_wages"}
_BOOKS = {"capital.exit_rule", "survival.firm_books"}
STEPS = {
    "exit": ("capital", {"capital.capital_enabled"}),
    "posted": ("capital", {"survival.posted_wage"}),
    "search": ("posted", {"survival.wage_search"}),
    "wages": ("search", {"survival.vacancy_wages"}),
    "wages_taylor": ("wages", {"survival.u_star_rule"}),
    "wages_vu": ("wages", {"survival.u_star_rule"}),
    "wages_rent": ("wages", {"survival.rent_sharing"}),
    "wages_exit": ("exit", _L1),
    "books_only": ("capital", _BOOKS),
    "books": ("wages_taylor", _BOOKS),
    "books_guarantee": ("books", {"survival.guarantee"}),
}
SWEEPS = {
    "wages": {"raise_step": (0.01, 0.03), "cut_patience": (12, 48), "search_sample": (3, 7),
              "otj_search": (0, 0.3), "reservation_decay": (0.05, 0.2)},
    "books": {"equity_months": (2, 12), "buffer_days": (13, 62), "exit_patience": (3, 12),
              "dormancy_max": (3, 12)},
}


def _diff(a: str, b: str) -> set[str]:
    """The config fields in which arms `a` and `b` differ."""
    _, _, _, ca, sa = survival_a.arm_config(a)
    _, _, _, cb, sb = survival_a.arm_config(b)
    out = set()
    for name, x, y in (("capital", ca, cb), ("survival", sa, sb)):
        dx, dy = dataclasses.asdict(x), dataclasses.asdict(y)
        out |= {f"{name}.{k}" for k in dx if dx[k] != dy[k]}
    return out


def test_arm_configs():
    econ0, money0, banking0, cap0 = capital_a.arm_config("capital")
    for arm in survival_a.ARMS:
        econ, money, banking, capital, survival = survival_a.arm_config(arm)
        assert (econ, money, banking) == (econ0, money0, banking0), arm
        assert capital.record_firms and survival.record_survival, arm
    assert survival_a.arm_config("capital")[3] == cap0
    assert survival_a.arm_config("capital")[4] == SurvivalConfig(record_survival=True)
    assert survival_a.arm_config("exit")[3] == capital_a.arm_config("exit")[3]
    assert survival_a.arm_config("wages_taylor")[4].u_star_rule == "adaptive"
    assert survival_a.arm_config("wages_vu")[4].u_star_rule == "vu"
    assert survival_a.arm_config("books")[4].firm_books
    assert survival_a.arm_config("books_guarantee")[4].guarantee
    assert survival_a.baseline_of("capital") is None
    for arm, (base, fields) in STEPS.items():
        assert survival_a.baseline_of(arm) == base, arm
        assert _diff(arm, base) == fields, arm
    n_sweeps = 0
    for base, sweeps in SWEEPS.items():
        for field, values in sweeps.items():
            for v in values:
                arm = f"{base}_{field}_{v}"
                assert survival_a.baseline_of(arm) == base, arm
                part = "capital" if field in ("exit_patience", "dormancy_max") else "survival"
                assert _diff(arm, base) == {f"{part}.{field}"}, arm
                cfg = survival_a.arm_config(arm)[3 if part == "capital" else 4]
                assert getattr(cfg, field) == v, arm
                n_sweeps += 1
    assert set(survival_a.ARMS) == {"capital", *STEPS} | {
        f"{b}_{f}_{v}" for b, s in SWEEPS.items() for f, vs in s.items() for v in vs}
    assert len(survival_a.ARMS) == 1 + len(STEPS) + n_sweeps
    with pytest.raises(ValueError, match="nope"):
        survival_a.arm_config("nope")
    with pytest.raises(ValueError, match="nope"):
        survival_a.baseline_of("nope")


def test_every_arm_builds():
    for arm in survival_a.ARMS:
        econ, money, banking, capital, survival = survival_a.arm_config(arm)
        e = survival_a._build(0, {"n_agents": 40, "n_nodes": 2}, econ, money, banking, capital,
                              survival)
        assert e.survival == survival, arm


def test_recoveries_recorded_from_banks():
    e = survival_economy(0, n_agents=40, n_nodes=2, record_survival=True)
    e.step_month()
    assert e._survival_record().recoveries == 0
    for b, bank in enumerate(e.banks):
        bank.recovered = 7 + b
    assert e._survival_record().recoveries == sum(7 + b for b in range(len(e.banks)))


@pytest.mark.slow
def test_quick_experiment_writes_json(tmp_path):
    result = survival_a.run_experiment(tmp_path, quick=True, seeds=(0, 1),
                                       arms=("capital", "books", "books_only"))
    assert json.loads((tmp_path / "survival_a.json").read_text()) == result
    checks = result["checks"]
    assert set(checks) == {"identity_exact", "bank_books_exact", "capital_identity_exact",
                           "firm_cash_exact", "pool_exact", "nonnegative",
                           "capital_matches_capital_a"}
    assert all(v is True for v in checks.values()), checks
    assert set(result["summary"]) == {"capital", "books", "books_only"}
    summary = result["summary"]
    assert summary["capital"]["survival_12m"]["n"] == 2
    assert result["baselines"] == {"capital": None, "books": "wages_taylor",
                                   "books_only": "capital"}
    assert set(result["steps"]) == {"books_only"}  # only books_only's baseline ran
    step = result["steps"]["books_only"]
    assert step["arm"] == "books_only" and step["baseline"] == "capital"
    assert step["diff"] == "arm - baseline" and step["fields"]
    assert result["rows"]["books_only"][0]["entry_rate"] is not None
    assert result["targets"] and all("source" in t and "built_in" in t
                                     for t in result["targets"])
    books = result["rows"]["books"][0]
    assert "taylor_gap" in books and "entry_rate" in books
    for key in ("hazard_age", "hazard_size", "size_age", "exits", "exits_age", "exits_size",
                "exit_shares", "pool", "phillips_beveridge", "wage_changes", "buffer_days",
                "founding_stake", "draws", "injections"):
        assert isinstance(books[key], dict), key
    assert set(books["hazard_age"]) == {"0_12", "12_24", "24_60", "60_120", "120_240"}
    assert books["buffer_days"]["median"] is not None
    assert result["rows"]["capital"][0]["buffer_days"]["median"] is None
    assert books["draws"]["total"] > 0
    assert sum(books["exits"].values()) == sum(books["exits_age"].values()) + books[
        "exits_unbinned_age"]
    for row in result["rows"]["books"] + result["rows"]["capital"]:
        assert row["recoveries"] >= 0 and row["raises_per_year"] >= 0


def test_exits_binned_takes_a_cause_list():
    # pre-flight B2: plan B's learning exit is not among plan A's causes; `_exits_binned`
    # takes the cause list (plan A's by default) and `_row` tolerates a cause absent from it
    from econostockes.capital import LEARNING_EXIT_CAUSES
    from econostockes.system import CAPITALIST
    from test_survival_measures import record

    exits = [(0, 0, 3, "outside_option", CAPITALIST), (1, 0, 3, "distress_wage", CAPITALIST)]
    window = [record(2, {0: [], 1: [10, 11]}), record(3, {}, exits=exits)]
    with pytest.raises(KeyError):
        survival_a._exits_binned(window)
    causes = survival_a.CAUSES + LEARNING_EXIT_CAUSES
    by_age, by_size, un_age, un_size = survival_a._exits_binned(window, causes)
    assert by_age["outside_option.0_12"] == 1 and by_age["distress_wage.0_12"] == 1
    assert by_size["outside_option.0"] == 1 and by_size["distress_wage.2_4"] == 1
    assert un_age == un_size == 0
