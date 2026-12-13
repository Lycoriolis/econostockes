import json
import math
import subprocess
import sys
from pathlib import Path
import pytest
from tools.golden import CASES, main, parse_map, run_digests, state_digest

RECORDED = json.loads(Path("tests/golden/fingerprints.json").read_text())

def test_every_case_is_recorded():
    assert set(CASES) == set(RECORDED)

def test_fingerprints_match_the_tag():
    for name, digests in RECORDED.items():
        assert run_digests(name, len(digests)) == digests, name

def test_nan_fields_hash_equal():
    assert state_digest({"x": float("nan")}) == state_digest({"x": math.nan})

def test_fingerprint_is_stable_across_processes():
    name = next(iter(CASES))
    code = f"from tools.golden import run_digests; print(run_digests({name!r}, 3)[-1])"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == run_digests(name, 3)[-1]


def test_map_accepts_a_known_module_with_an_importable_replacement():
    assert parse_map(["experiments.wealth.baselines=experiments.wealth.baselines"]) == {
        "experiments.wealth.baselines": "experiments.wealth.baselines"}


@pytest.mark.parametrize("item", ["experiments.baselinez=experiments.wealth.baselines",
                                  "experiments.wealth.baselines=experiments.no_such_module",
                                  "experiments.wealth.baselines", "=experiments.wealth.baselines"])
def test_map_rejects_a_typo_or_an_unimportable_module(item):
    with pytest.raises(ValueError, match="--map"):
        parse_map([item])


def test_map_failure_exits_non_zero_without_running_anything(capsys):
    with pytest.raises(SystemExit) as exit_:
        main(["experiments", "check", "--map", "experiments.baselinez=experiments.wealth.baselines"])
    assert exit_.value.code == 2
    assert "experiments.baselinez" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["experiments", "traces"])
def test_check_without_a_record_stops_at_once(command, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("tools.golden.GOLDEN", tmp_path / "golden")
    assert main([command, "check"]) == 1
    assert "no golden record" in capsys.readouterr().out
    assert not (tmp_path / "golden").exists()
