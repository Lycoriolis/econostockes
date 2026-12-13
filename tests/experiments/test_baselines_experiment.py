import json

import pytest

from experiments.wealth.baselines import run_baselines


@pytest.mark.slow
def test_quick_run_writes_expected_structure(tmp_path):
    result = run_baselines(tmp_path, quick=True, seed=0)
    on_disk = json.loads((tmp_path / "baselines.json").read_text())
    assert on_disk == result
    assert set(result) == {"exchange", "bouchaud_mezard", "yardsale"}
    assert set(result["exchange"]) == {"no_saving", "uniform_saving_0.5", "heterogeneous_saving"}
    assert set(result["bouchaud_mezard"]) == {"J=2,sigma=1", "J=0.5,sigma=1"}
    assert len(result["yardsale"]["sweep"]) == 7
    for row in result["yardsale"]["sweep"]:
        assert {
            "chi", "zeta", "ratio", "oligarch_share", "predicted_share",
            "clipped_trades", "n_agents", "dt",
        } <= set(row)
    diag = result["yardsale"]["clipping_diagnostic"]
    assert {
        "n_agents", "dt", "chi", "zeta", "ratio", "n_sweeps",
        "oligarch_share", "predicted_share", "clipped_trades",
    } <= set(diag)
    assert len(list(tmp_path.glob("*.png"))) == 3
