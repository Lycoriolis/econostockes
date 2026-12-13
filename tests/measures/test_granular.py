import numpy as np
import pytest
from econostockes import granular as gr


def test_herfindahl():
    out = gr.herfindahl([np.array([0.5, 0.5]), np.array([1.0]), np.array([])])
    assert out[:2] == pytest.approx([0.5, 1.0]) and np.isnan(out[2])


def _logs(t=4000, k=3, seed=0):
    rng = np.random.default_rng(seed)
    common = rng.normal(size=(t, k))
    s = 2.0 * rng.normal(size=(t, k)) + common * 1.5 + 5
    g = 1.0 * rng.normal(size=(t, k)) + common * 1.5 + 3
    return s, g


def test_variance_split_with_positive_covariance():
    s, g = _logs()
    out = gr.variance_split(s, g)
    assert out["var_s"] == pytest.approx(6.25, rel=0.1)
    assert out["var_g"] == pytest.approx(3.25, rel=0.1)
    assert out["cov"] == pytest.approx(2.25, rel=0.1)
    assert out["var_p"] == pytest.approx(out["var_s"] + out["var_g"] - 2 * out["cov"])
    assert out["var_s"] / out["var_p"] > 0.5 and out["var_g"] / out["var_p"] > 0.5
    assert out["g_share"] == pytest.approx(out["var_g"] / (out["var_s"] + out["var_g"]))


def test_variance_split_skips_nan_months():
    s, g = _logs(200, 2)
    ref = gr.variance_split(s[10:], g[10:])
    s2, g2 = s.copy(), g.copy()
    s2[:10] = 7.0
    g2[:10, 0] = np.nan          # no goods at market 0
    s2[:10, 1] = np.nan
    out = gr.variance_split(s2, g2)
    assert np.isfinite(out["g_share"])
    # market 0 loses its first 10 months, market 1 too: same cells as the truncated reference
    assert out == pytest.approx(ref)
    s3, g3 = s.copy(), g.copy()
    g3[:10] = np.nan
    assert gr.variance_split(s3, g3) == pytest.approx(ref)


def test_log_slope():
    sizes = np.array([500, 1000, 2000, 4000])
    assert gr.log_slope(sizes, 3 * sizes ** -0.5) == pytest.approx(-0.5)


A = [0.1, 0.12, 0.08, 0.11, 0.09]
B = [0.5, 0.52, 0.48, 0.51, 0.49]


def test_noise_verdicts():
    hi, lo, mid = [0.8, 0.9, 0.75], [0.1, 0.2, 0.3], [0.4, 0.5, 0.6]
    # firms: goods carries, H_G tracks sd_g, H_S does not matter
    assert gr.read_noise_verdict(hi, A, A, B, A)["verdict"] == "firms"
    assert gr.read_noise_verdict(lo, A, A, A, B)["verdict"] == "spenders"
    assert gr.read_noise_verdict(mid, A, A, A, A)["verdict"] == "both"
    # carrying side not explained by its candidate
    v = gr.read_noise_verdict(hi, A, A, B, B)
    assert v["verdict"] == "neither" and v["carries"] == "goods"
    # g crossing a bound at one size
    assert gr.read_noise_verdict([0.8, 0.5, 0.9], A, A, A, A)["verdict"] == "neither"
    # mid g but one candidate off
    assert gr.read_noise_verdict(mid, A, A, B, A)["verdict"] == "neither"


def test_noise_exact_agreement_and_bounds():
    C = [0.2, 0.2, 0.2]
    assert gr.read_noise_verdict([0.8, 0.9], C, C, C, C)["verdict"] == "firms"   # exact 0 gap
    v = gr.read_noise_verdict([0.8, 0.9], C, C, C, [0.3, 0.3, 0.3])
    assert v["verdict"] == "neither" and v["gaps_se"]["firms"] == float("inf")
    assert gr.read_noise_verdict([1 / 3, 0.5, 2 / 3], A, A, A, A)["verdict"] == "both"
    assert gr.read_noise_verdict([2 / 3, 0.9], A, A, A, A)["verdict"] == "neither"
    assert gr.read_noise_verdict([1 / 3, 0.2], A, A, A, A)["verdict"] == "neither"
