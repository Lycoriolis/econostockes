"""Demand boosts and schedules: experimental pushes on where shoppers spend (no money created).

Also moving money that already exists between markets: `pattern_targets` (whole-coin targets of
a pattern), `shift_money` (move coins between the markets' residents, in proportion to what they
hold) and `place_pattern` (shift so that each market holds its target). None draws a random number.
"""

import math
from collections.abc import Callable

import numpy as np

from econostockes.economy import Economy
from econostockes.record import MonthRecord


def _check_node(n_nodes: int, node: int) -> None:
    if isinstance(n_nodes, bool) or not isinstance(n_nodes, (int, np.integer)) or n_nodes < 1:
        raise ValueError(f"n_nodes must be a positive integer, got {n_nodes!r}")
    if isinstance(node, bool) or not isinstance(node, (int, np.integer)) or not 0 <= node < n_nodes:
        raise ValueError(f"node must be an integer in [0, {n_nodes}), got {node!r}")


def _check_factor(factor: float) -> None:
    if not (isinstance(factor, (int, float, np.floating, np.integer)) and 0.0 < factor < math.inf):
        raise ValueError(f"factor must be finite and positive, got {factor!r}")


def constant_boost(n_nodes: int, node: int, factor: float) -> np.ndarray:
    """Ones with `factor` at `node`."""
    _check_node(n_nodes, node)
    _check_factor(factor)
    boost = np.ones(n_nodes)
    boost[node] = factor
    return boost


def step_schedule(
    n_nodes: int, node: int, factor: float, start: int, end: int | None
) -> Callable[[int], np.ndarray]:
    """Boost `factor` at `node` for months `start <= t < end` (all `t >= start` if end is None)."""
    _check_node(n_nodes, node)
    _check_factor(factor)
    if isinstance(start, bool) or not isinstance(start, (int, np.integer)) or start < 0:
        raise ValueError(f"start must be a non-negative integer, got {start!r}")
    if end is not None and (
        isinstance(end, bool) or not isinstance(end, (int, np.integer)) or end <= start
    ):
        raise ValueError(f"end must be None or an integer greater than start, got {end!r}")

    def schedule(t: int) -> np.ndarray:
        if t >= start and (end is None or t < end):
            return constant_boost(n_nodes, node, factor)
        return np.ones(n_nodes)

    return schedule


def run_with_schedule(
    economy: Economy, n_months: int, schedule: Callable[[int], np.ndarray]
) -> list[MonthRecord]:
    """Run `n_months`; before month t (0-based) set the boost to `schedule(t)`, then step."""
    if n_months < 0:
        raise ValueError(f"n_months must be non-negative, got {n_months}")
    records = []
    for t in range(n_months):
        economy.set_demand_boost(schedule(t))
        records.append(economy.step_month())
    return records


def _is_integer(value: object) -> bool:
    return isinstance(value, (int, np.integer)) and not isinstance(value, bool)


def pattern_targets(total_money: int, pattern: np.ndarray, size: float) -> np.ndarray:
    """Whole-coin money for each of the `K` markets: `total_money / K * (1 + size * pattern)`.

    Take the floor, then give the coins left over one each to the markets with the largest
    fractions (ties to the lowest index), so the targets sum to `total_money`.
    """
    if not _is_integer(total_money) or total_money < 0:
        raise ValueError(f"total_money must be a non-negative integer, got {total_money!r}")
    pattern = np.asarray(pattern)
    if pattern.ndim != 1 or pattern.size < 1 or pattern.dtype.kind not in "iuf":
        raise ValueError(f"pattern must be a one-dimensional array of numbers, got {pattern!r}")
    pattern = pattern.astype(np.float64)
    k = pattern.size
    if not np.isfinite(pattern).all():
        raise ValueError(f"pattern must be finite, got {pattern!r}")
    if abs(pattern.sum()) > 1e-9 * k:
        raise ValueError(f"pattern must sum to zero, got a sum of {pattern.sum()!r}")
    if isinstance(size, bool) or not isinstance(size, (int, float, np.integer, np.floating)):
        raise ValueError(f"size must be a finite number, got {size!r}")
    if not math.isfinite(size):
        raise ValueError(f"size must be finite, got {size!r}")
    exact = total_money / k * (1.0 + size * pattern)
    if (exact < 0).any():
        raise ValueError(f"size {size!r} gives a target below zero")
    floors = np.floor(exact)
    targets = floors.astype(np.int64)
    left = int(total_money - targets.sum())
    if left:
        order = np.argsort(-(exact - floors), kind="stable")
        targets[order[:left]] += 1
    return targets


def _split(holds: np.ndarray, n: int) -> np.ndarray:
    """Whole-coin parts (all >= 0, summing to `n >= 0`) of `n` coins over holders of `holds`."""
    total = int(holds.sum())
    if total == 0:
        parts = np.full(holds.size, n // holds.size, dtype=np.int64)
        parts[: n - int(parts.sum())] += 1
        return parts
    parts = holds * n // total
    left = n - int(parts.sum())
    if left:
        order = np.argsort(-(holds * n % total), kind="stable")
        parts[order[:left]] += 1
    return parts


def shift_money(economy: Economy, coins_by_node) -> None:
    """Market k's residents gain `coins_by_node[k]` coins in all (lose, if negative).

    `coins_by_node` is `K` whole numbers (an integer dtype) summing to zero. A market that gains
    or loses `n` coins splits them over its residents in proportion to what they hold: each gets
    `m_i * n // M` (`m_i` its money, `M` the residents' total), and the coins still to place go
    one each to the largest remainders `m_i * n % M`, ties to the lowest agent index. Residents
    holding nothing in all share a gain equally, the rest to the lowest indices. Integer
    arithmetic only; nothing is drawn. Every check runs before any coin moves.
    """
    if economy.money_config.bank_enabled:
        raise ValueError("shift_money does not work with bank books: bank_enabled is set")
    k = economy.graph.n_nodes
    coins = np.asarray(coins_by_node)
    if coins.dtype.kind not in "iu" or coins.shape != (k,):
        raise ValueError(f"coins_by_node must be {k} whole numbers (an integer array), got {coins_by_node!r}")
    coins = coins.astype(np.int64)
    if int(coins.sum()) != 0:
        raise ValueError(f"coins_by_node must sum to zero, got a sum of {int(coins.sum())}")
    residents = [np.flatnonzero(economy.home == node) for node in range(k)]
    for node in range(k):
        n = int(coins[node])
        if n < 0 and -n > int(economy.money[residents[node]].sum()):
            raise ValueError(f"coins_by_node takes {-n} coins from market {node}, which holds fewer")
        if n > 0 and residents[node].size == 0:
            raise ValueError(f"coins_by_node gives {n} coins to market {node}, which has no residents")
    for node in range(k):
        n = int(coins[node])
        if n:
            idx = residents[node]
            economy.money[idx] += np.sign(n) * _split(economy.money[idx], abs(n))


def place_pattern(economy: Economy, pattern: np.ndarray, size: float) -> np.ndarray:
    """Shift money so each market's residents hold `pattern_targets(all people's money, ...)`.

    Returns the targets.
    """
    k = economy.graph.n_nodes
    if np.shape(pattern) != (k,):
        raise ValueError(f"pattern must have one number per market ({k}), got shape {np.shape(pattern)}")
    targets = pattern_targets(int(economy.money.sum()), pattern, size)
    held = np.zeros(k, dtype=np.int64)
    np.add.at(held, economy.home, economy.money)
    shift_money(economy, targets - held)
    return targets
