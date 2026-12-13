import json

import pytest

from experiments.transport import founders
from experiments.transport import trace_founders as tf


@pytest.fixture(scope="module")
def quick_json(tmp_path_factory):
    d = tmp_path_factory.mktemp("founders")
    founders.run_founders(d, quick=True, only=["pilot"], workers=1)
    return d / "founders.json"


def test_trace_exits_zero(quick_json, tmp_path, capsys):
    missing = tmp_path / "none.json"
    assert tf.main([str(quick_json), str(missing)]) == 0
    out = capsys.readouterr().out
    assert "0 mismatches" in out and "skipped" in out


def test_altered_pooled_rate_exits_one(quick_json, tmp_path, capsys):
    data = json.loads(quick_json.read_text())
    data["pilot"]["aim_rate"]["3 sums"]["steepest_half"] += 0.1
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(data))
    assert tf.main([str(bad), str(tmp_path / "none.json")]) == 1
    assert "MISMATCH" in capsys.readouterr().out


def _fake_4c(path, sizes, rows=1):
    row = {"delta": 0.2, "length": 16, "price_sensitivity": 0.5, "mobility": 0.05,
           "sizes": {"money": {"by_seed": [r["money"] for r in sizes]},
                     "coin_return": {"by_seed": [r["coin_return"] for r in sizes]}}}
    path.write_text(json.dumps({"returns": {"rows": [row] * rows}}))


def test_4c_equal_and_altered(quick_json, tmp_path):
    sizes = json.loads(quick_json.read_text())["pilot"]["sizes_by_seed"]
    ok = tmp_path / "ok.json"
    _fake_4c(ok, sizes)
    assert tf.main([str(quick_json), str(ok), "--require-4c"]) == 0
    sizes[0]["money"] += 1e-12
    bad = tmp_path / "bad4c.json"
    _fake_4c(bad, sizes)
    assert tf.main([str(quick_json), str(bad)]) == 1
    dup = tmp_path / "dup.json"
    _fake_4c(dup, sizes, rows=2)
    assert tf.main([str(quick_json), str(dup)]) == 1


def test_require_4c_missing_is_mismatch(quick_json, tmp_path):
    assert tf.main([str(quick_json), str(tmp_path / "none.json"), "--require-4c"]) == 1
