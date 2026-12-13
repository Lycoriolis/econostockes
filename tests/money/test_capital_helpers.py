"""Shared helpers of the capital tests: the layer2_banks5 base with a `CapitalConfig`, and
`test_causal_checks.run_hash` with the economy keywords, banking and capital passed through."""

from functools import partial

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.capital import CapitalConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import SYSTEMS
from experiments.money.money_smoke import DENSITY
from experiments.money.several_banks import arm_config

BASE_ARM = "layer2_banks5"


def run_hash_capital(money, econ, banking, capital=None) -> str:
    """`tcc.run_hash(money, econ)` (seed 5, 4 nodes, 300 agents, 24 months, the mixed-economy
    policy, the default system) with `banking` and, unless None, `capital` passed to the
    economy."""
    kw = {} if capital is None else {"capital": capital}
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tcc, "Economy", partial(Economy, banking=banking, **kw))
        return tcc.run_hash(money, econ)


def base_economy(seed: int, n_agents: int = 300, n_nodes: int = 4, **capital) -> Economy:
    """The plan's base (`several_banks.arm_config("layer2_banks5")`, all capitalist, the
    mixed-economy policy) built as `several_banks._build` does, with `CapitalConfig(**capital)`."""
    econ, money, banking = arm_config(BASE_ARM)
    graph = build_graph(n_nodes, "random", np.random.default_rng([seed, 0]), density=DENSITY)
    return Economy(EconomyConfig(n_agents=n_agents, **econ), graph,
                   np.random.default_rng([seed, 1]), MIXED_ECONOMY_POLICY,
                   system=SYSTEMS["capitalism"], money_config=money, banking=banking,
                   capital=CapitalConfig(**capital))
