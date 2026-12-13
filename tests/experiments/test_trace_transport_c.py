import json
import math

import pytest

from experiments.transport import trace_transport_c as trc
from experiments.transport.transport_c import run_transport_c


def test_follows_is_undetermined_without_finite_seeds():
    out = trc.follows([None, None, None])
    assert out["follows"] is None and out["n_finite"] == 0 and math.isnan(out["in_se"])
    out = trc.follows([float("nan"), None, 1.0])          # one finite seed: no standard error
    assert out["follows"] is None and out["n_finite"] == 1


def test_follows_uses_only_the_finite_seeds():
    finite = [1.0, 1.1, 0.9, 1.05]
    with_nan = trc.follows(finite + [None, float("nan")])
    alone = trc.follows(finite)
    assert with_nan["n_finite"] == 4 and with_nan["n"] == 6
    assert with_nan["in_se"] == pytest.approx(alone["in_se"])
    assert with_nan["follows"] is True                   # far beyond three se from 0
    assert trc.follows([0.1, -0.1, 0.05, -0.02])["follows"] is False


@pytest.mark.slow
def test_trace_recomputes_every_stored_verdict(tmp_path, capsys):
    result = run_transport_c(tmp_path, quick=True, workers=1)
    assert {"swing", "threshold", "returns", "noise"} <= result.keys()
    path = tmp_path / "transport_c.json"
    assert trc.main([str(path)]) == 0
    out = trc.trace(json.loads(path.read_text()))
    assert out["problems"] == []
    stored = result["verdicts"]
    recomputed = out["verdicts"]
    assert recomputed["swing"]["name"] == stored["swing"]["name"] is not None
    for key in ("number", "name", "routes", "gap"):
        assert recomputed["returns"][key] == stored["returns"][key]
    for key in ("verdict", "carries"):
        assert recomputed["noise"][key] == stored["noise"][key]
    text = capsys.readouterr().out
    assert "MISMATCH" not in text and "S1:" in text and "S3" in text and "R5" in text
