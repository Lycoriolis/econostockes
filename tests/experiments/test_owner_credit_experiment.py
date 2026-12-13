"""The owner-credit ladder experiment (`experiments/money/owner_credit.py`): arm names, one switch per
rung, rung 0 equal to the public-finance configuration, and the quick ladder."""

import dataclasses
import json
import time

import pytest
from experiments.money import owner_credit as oc
from experiments.money import public_finance as pf
from experiments.money import survival_b
from experiments.money.capital_a import QUICK


def test_arm_names_and_baselines():
    assert len(oc.BASES) == 16 and len(oc.RUNGS) == 4 and len(oc.ARMS) == 64
    assert oc.BASES == pf.POOLED + tuple(f"{a}_pf" for a in pf.POOLED)
    assert oc.baseline_of("books_pf_legal_uw") == "books_pf_legal"
    assert oc.baseline_of("books_pf_legal") == "books_pf"
    assert oc.baseline_of("books") is None
    assert oc.baseline_of("books_pf") is None
    with pytest.raises(ValueError):
        oc.arm_config("nope")


def _diff(a, b):
    """The fields of two dataclasses that differ: {name: (a, b)}."""
    return {f.name: (getattr(a, f.name), getattr(b, f.name))
            for f in dataclasses.fields(a) if getattr(a, f.name) != getattr(b, f.name)}


def test_rung_configs_add_one_switch_each():
    for base in ("books", "founding_pf"):
        c0, c1, c2, c3 = (oc.arm_config(base + r) for r in oc.RUNGS)
        assert c0[0] == c1[0] == c2[0] == c3[0]
        assert _diff(c0[4], c1[4]) == {"legal_form": (False, True),
                                       "guarantee": (False, True)}
        for a, b in ((c0, c1), (c1, c2), (c2, c3)):
            assert a[5] == b[5] and a[3] == b[3]
        assert c0[1] == c1[1]
        assert _diff(c0[2], c1[2]) == {}
        assert _diff(c1[1], c2[1]) == {"self_employed_underwriting": (False, True)}
        assert _diff(c1[2], c2[2]) == {} and c1[4] == c2[4]
        assert _diff(c2[2], c3[2]) == {"bail_in_amount": ("loss", "recapitalise")}
        assert c2[1] == c3[1] and c2[4] == c3[4]


def test_rung0_is_public_finance_config():
    assert oc.arm_config("founding_pf") == pf.arm_config("founding_pf")
    assert oc.arm_config("books") == pf.arm_config("books")


@pytest.mark.slow
def test_quick_ladder_writes_json(tmp_path):
    arms = tuple(f"books_pf{r}" for r in oc.RUNGS)
    started = time.perf_counter()
    result = oc.run_experiment(tmp_path, quick=True, seeds=(0, 1), arms=arms, workers=4)
    assert time.perf_counter() - started <= 30
    assert json.loads((tmp_path / "owner_credit.json").read_text()) == result
    assert set(result["rows"]) == set(arms) | {"books_pf"}
    checks = result["checks"]
    assert "rung0_matches_public_finance" in checks and "treasury_nonnegative" in checks
    assert all(v is True or v is None for v in checks.values()), checks
    assert checks["rung0_matches_public_finance"] is None  # no public_finance.json here
    for rows in result["rows"].values():
        for row in rows:
            assert "credit" in row and "public_shares" in row
    assert result["baselines"]["books_pf_legal_uw"] == "books_pf_legal"
    assert "books_pf" not in result["steps"]


@pytest.mark.slow
def test_identities_full_ladder_top():
    size = {**QUICK, "months": 120}
    cfg = oc.arm_config("founding_pf_legal_uw_recap")
    for seed in (0, 1):
        row, _, _ = survival_b._plan_b_row(
            "founding", seed, size, cfg[5], config=cfg[:5])
        for k in ("identity", "book", "capital", "firm_cash", "pool"):
            assert row[f"max_abs_{k}_gap"] == 0, k
        assert row["min_money"] >= 0 and row["min_firm_cash"] >= 0
