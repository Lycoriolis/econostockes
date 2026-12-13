"""Shared helpers of the survival tests: the capital A `capital` arm's base with a
`SurvivalConfig`, and `test_capital_helpers.run_hash_capital` with `survival` passed through."""

from functools import partial

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.capital import CapitalConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.survival import SurvivalConfig
from econostockes.system import SYSTEMS
from experiments.money.capital_a import arm_config
from experiments.money.money_smoke import DENSITY

# The capital A `capital` arm's config (`record_firms`, `smooth_firing`,
# `exit_rule="net_worth"`, `capital_enabled`).
CAPITAL_ARM = arm_config("capital")[3]


def run_hash_survival(money, econ, banking, capital=None, survival=None) -> str:
    """`tcc.run_hash(money, econ)` (seed 5, 4 nodes, 300 agents, 24 months, the mixed-economy
    policy, the default system) with `banking` and, unless None, `capital` and `survival`
    passed to the economy."""
    kw = {} if capital is None else {"capital": capital}
    if survival is not None:
        kw["survival"] = survival
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tcc, "Economy", partial(Economy, banking=banking, **kw))
        return tcc.run_hash(money, econ)


def survival_economy(seed: int, n_agents: int = 300, n_nodes: int = 4,
                     capital: CapitalConfig = CAPITAL_ARM, **survival) -> Economy:
    """The base of `capital_a.arm_config("capital")` (layer2_banks5, all capitalist, the
    mixed-economy policy) built as `capital_a._build` does, with `capital` and
    `SurvivalConfig(**survival)`."""
    econ, money, banking, _ = arm_config("capital")
    graph = build_graph(n_nodes, "random", np.random.default_rng([seed, 0]), density=DENSITY)
    return Economy(EconomyConfig(n_agents=n_agents, **econ), graph,
                   np.random.default_rng([seed, 1]), MIXED_ECONOMY_POLICY,
                   system=SYSTEMS["capitalism"], money_config=money, banking=banking,
                   capital=capital, survival=SurvivalConfig(**survival))


def set_node_price(e: Economy, node: int, prices, units: int = 0) -> None:
    """Node `node` cleared at `prices` (oldest first) in the last months, `last_price` the
    newest, and sold `units` last month (`_month_goods_sold`): its trailing price p_hat is
    their mean (spec amendment R2; no unit sold in the window, so the mean price)."""
    e._month_spent[node] = 0
    e._month_goods_sold[node] = 0
    for price in prices:
        e.last_price[node] = price
        e._price_known[node] = True
        e._push_node_prices()
    e._month_goods_sold[node] = units


def sell_at_node(e: Economy, node: int, spent: int, units: int) -> None:
    """Node `node` cleared one month: `units` sold for `spent` coins (price spent / units),
    pushed into the node's window as the 10b push does."""
    e.last_price[node] = spent / units
    e._price_known[node] = True
    e._month_spent[node] = spent
    e._month_goods_sold[node] = units
    e._push_node_prices()
