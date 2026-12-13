import numpy as np
import pytest
from econostockes.graph import build_graph
from econostockes.economy import Economy, EconomyConfig, run
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import SYSTEMS
from econostockes.firms import type_shares, labour_income_share

@pytest.mark.slow
@pytest.mark.parametrize("name", ["capitalism", "cooperative", "state", "mixed"])
def test_every_preset_runs_and_conserves_money(name):
    rng = np.random.default_rng(0)
    policy = MIXED_ECONOMY_POLICY if name == "mixed" else None
    e = Economy(EconomyConfig(n_agents=1000), build_graph(10, "random", rng), rng, policy,
                system=SYSTEMS[name])
    recs = run(e, 60)
    assert all(r.total_money == 100_000 for r in recs)
    shares = type_shares(recs[-1])
    assert sum(shares.values()) == pytest.approx(1.0)
    assert 0 < labour_income_share(recs[24:]) <= 1.5
