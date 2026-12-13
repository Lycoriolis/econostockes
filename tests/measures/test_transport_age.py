import json

from experiments.transport.transport_age import run_age


def test_quick_age_control_reproduces_the_fresh_runs(tmp_path):
    result = run_age(tmp_path, quick=True, workers=2)
    assert json.loads((tmp_path / "transport_age.json").read_text()) == result
    assert result["fresh_reproduced"]["exact"]          # same keys and placing as the runner's
    assert result["settings"]["late_start"] == result["settings"]["held_months"] + 1
    assert len(result["late"]["decay_ratio"]["values"]) == result["settings"]["n_seeds"]
    assert result["reading"] in ("hold", "age", "not separated")
    assert result["differs"] == {name: abs(result[f"late_minus_{key}"]["in_se"]) > 3
                                 for name, key in (("hold", "released"), ("age", "fresh"))}
