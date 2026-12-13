import pytest

import experiments.transport.founders as fo
import experiments.transport.transport_c as tc


def test_task_defaults_leave_stage_4c_unchanged():
    t = tc.Task("returns", 6, 0, 0, "ring", 32, 0, 200, 0.5, 60, 300, delta=0.2, length=16)
    assert t.founder_mobility == 0.0 and t.dial_scale == 1.0 and t.key == ("returns", 6, 0)


def test_quick_pilot_writes_rates_for_every_window_and_estimator(tmp_path):
    out = fo.run_founders(tmp_path, quick=True, only=["pilot"], workers=1)
    rates = out["pilot"]["aim_rate"]
    assert set(rates) == {f"{w} {e}" for w in (3, 12, 36) for e in ("sums", "mean")}
    assert all(0.0 <= v["steepest_half"] <= 1.0 for v in rates.values())
    assert "choice" in out["pilot"] and (tmp_path / "founders.json").exists()


def test_quick_pilot_economies_match_stage_4c_default(tmp_path):
    # the pilot's first seed is stage 4c's default-row economy: same x series
    out = fo.run_founders(tmp_path, quick=True, only=["pilot"], workers=1)
    ref = tc.run_transport_c(tmp_path / "c", quick=True, only=["returns"], workers=1)
    assert out["pilot"]["x_seed0"] == pytest.approx(fo.default_x_seed0(ref))


def test_main_refuses_before_the_pilot_choice(tmp_path, monkeypatch):
    monkeypatch.setattr(fo, "FOUNDER_SIGNAL", None)
    with pytest.raises(RuntimeError):
        fo.run_founders(tmp_path, quick=True, only=["main"], workers=1)
