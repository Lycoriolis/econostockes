"""Validation, defaults and cross-field rules of the banking switches."""

import numpy as np
import pytest
from econostockes.banking import (
    CALIBRATED_SWITCH_COST,
    DEPOSIT_COVER_COINS,
    REVIEW_TRIGGERS,
    BankingConfig,
)
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig

NAN = float("nan")
BOOLS = ("treasury_at_cb", "dgs_enabled", "clearing_enabled", "bank_choice_enabled",
         "second_lender", "main_bank_pricing", "deposit_rates")


@pytest.mark.parametrize(
    "name, value",
    [("n_banks", 0), ("n_banks", 2.0), ("n_banks", True),
     ("bank_footprints", "regional"), ("bail_in_rule", "everyone"), ("bail_in_amount", "all"),
     ("dgs_premium_basis", "size"),
     ("deposit_cover", -1), ("dgs_target", 0.0), ("dgs_target", NAN),
     ("dgs_premium_rate", NAN), ("slf_spread", NAN), ("hh_review_hazard", NAN),
     ("risk_penalty", NAN), ("deposit_rate_init", NAN),
     ("slf_haircut_loans", 1.5), ("firm_review_hazard", 1.1),
     ("review_triggers", ("moved", "rumour")),
     ("bank_search_set", 0), ("switch_cost", NAN), ("switch_cost", -1.0),
     ("rate_sensitivity", float("inf")), ("large_exposure_cap", 0.0),
     ("large_exposure_cap", NAN), ("deposit_rate_step", -0.001)]
    + [(b, v) for b in BOOLS for v in (0, "on", None)],
)
def test_bad_value_raises_naming_the_field(name, value):
    with pytest.raises(ValueError, match=name):
        BankingConfig(**{name: value})


def test_cross_field_rules():
    ok = dict(treasury_at_cb=True, bail_in_rule="own_creditors")
    with pytest.raises(ValueError, match="treasury_at_cb"):
        BankingConfig(n_banks=2, bail_in_rule="own_creditors")
    with pytest.raises(ValueError, match="bail_in_rule"):
        BankingConfig(n_banks=2, treasury_at_cb=True)
    BankingConfig(n_banks=2, **ok)
    with pytest.raises(ValueError, match="switch_cost"):
        BankingConfig(bank_choice_enabled=True, switch_cost=None)
    BankingConfig(bank_choice_enabled=True, switch_cost=0.0)
    with pytest.raises(ValueError, match="deposit_cover"):
        BankingConfig(dgs_enabled=True, deposit_cover=None)
    BankingConfig(dgs_enabled=True, deposit_cover=0)
    with pytest.raises(ValueError, match="n_national_banks"):
        BankingConfig(n_banks=2, bank_footprints="mixed", n_national_banks=3, **ok)
    BankingConfig(n_banks=2, bank_footprints="mixed", n_national_banks=2, **ok)


def test_defaults_off_and_pinned():
    b = BankingConfig()
    assert not any(getattr(b, k) for k in BOOLS)
    assert (b.n_banks, b.bank_footprints, b.n_national_banks) == (1, "national", 2)
    assert (b.bail_in_rule, b.dgs_premium_basis) == ("all_holders", "risk")
    # deposit_cover is the calibrated cover (Task 4); switch_cost is the fitted one (Task 12).
    assert b.deposit_cover == DEPOSIT_COVER_COINS
    assert b.switch_cost == CALIBRATED_SWITCH_COST == 2.96
    assert (b.dgs_target, b.dgs_premium_rate) == (0.008, 0.0008)
    assert (b.slf_spread, b.slf_haircut_loans) == (0.0025, 0.3)
    assert (b.hh_review_hazard, b.firm_review_hazard) == (0.024, 0.024)
    assert b.review_triggers == REVIEW_TRIGGERS == (
        "credit_refused", "moved", "resolution", "dividend_cut")
    assert (b.bank_search_set, b.rate_sensitivity, b.risk_penalty) == (3, 124.0, 13.3)
    assert b.rate_sensitivity == pytest.approx(0.56 / (0.005 * 0.9), abs=0.5)
    assert b.risk_penalty == pytest.approx(0.12 / (0.01 * 0.9), abs=0.05)
    assert b.large_exposure_cap is None
    assert (b.deposit_rate_init, b.deposit_rate_step) == (0.25, 0.0005)
    assert b.is_default
    # Layer settings alone do not make a config non-default; a switch or a second bank does.
    assert BankingConfig(deposit_cover=None, switch_cost=None).is_default
    assert not BankingConfig(clearing_enabled=True).is_default
    assert not BankingConfig(n_banks=2, treasury_at_cb=True,
                             bail_in_rule="own_creditors").is_default


def test_economy_rejects_bad_banking():
    rng = np.random.default_rng(0)
    graph = build_graph(3, "random", rng)
    cfg = EconomyConfig(n_agents=50)
    with pytest.raises(ValueError, match="banking"):
        Economy(cfg, graph, rng, banking="one")
    with pytest.raises(ValueError, match="banking"):
        Economy(cfg, graph, rng, banking=BankingConfig(clearing_enabled=True))
    Economy(cfg, graph, rng, banking=BankingConfig())
    Economy(cfg, graph, rng, money_config=MoneyConfig(bank_enabled=True),
            banking=BankingConfig(clearing_enabled=True))


def test_recapitalise_needs_bankrupt():
    rng = np.random.default_rng(0)
    graph = build_graph(3, "random", rng)
    cfg = EconomyConfig(n_agents=50)
    banking = BankingConfig(bail_in_amount="recapitalise")
    assert not banking.is_default
    with pytest.raises(ValueError, match="recapitalise"):
        Economy(cfg, graph, rng, money_config=MoneyConfig(bank_enabled=True), banking=banking)
    Economy(cfg, graph, rng, banking=banking,
            money_config=MoneyConfig(bank_enabled=True, bank_failure="bankrupt"))
