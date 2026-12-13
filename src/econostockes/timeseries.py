"""Time-series measures over a list of monthly records: inequality, mobility, flows, prices.

The price statistics use the definitions of `experiments/economy/closed_economy.py`: a node with no
price in a month is NaN in `MonthRecord.price`.
"""

import numpy as np

from econostockes.metrics import gini, rank_mobility, top_share
from econostockes.policy import ESTATE_TAX, PROFIT_TAX, WAGE_TAX, WEALTH_TAX
from econostockes.record import MonthRecord, UNEMPLOYED

TOP_FRACTION = 0.01


def _require_records(records: list[MonthRecord]) -> None:
    if len(records) == 0:
        raise ValueError("records must not be empty")


def _prices(records: list[MonthRecord]) -> np.ndarray:
    """Months x nodes array of prices, NaN where a node had no price."""
    return np.array([r.price for r in records], dtype=float)


def inequality_series(records: list[MonthRecord]) -> dict[str, np.ndarray]:
    """Gini coefficient and top 1% share of agent money, one value per month."""
    _require_records(records)
    return {
        "gini": np.array([gini(r.agent_money) for r in records]),
        "top1_share": np.array([top_share(r.agent_money, TOP_FRACTION) for r in records]),
    }


def mobility(records: list[MonthRecord], lag_months: int) -> float:
    """Mean over months t >= lag of the rank mobility between month t - lag and month t."""
    _require_records(records)
    if isinstance(lag_months, bool) or not isinstance(lag_months, (int, np.integer)):
        raise ValueError(f"lag_months must be an integer, got {lag_months!r}")
    if not 1 <= lag_months < len(records):
        raise ValueError(
            f"lag_months must be in [1, {len(records) - 1}] for {len(records)} records, "
            f"got {lag_months}"
        )
    return float(np.mean([
        rank_mobility(records[t - lag_months].agent_money, records[t].agent_money)
        for t in range(lag_months, len(records))
    ]))


def total_flows(records: list[MonthRecord]) -> np.ndarray:
    """Sum of the monthly flows, shape (3, K, K)."""
    _require_records(records)
    return np.sum([r.flows for r in records], axis=0)


def _price_dispersion(prices: np.ndarray) -> float:
    """Mean over months of population std / mean of the priced nodes' prices.

    Months with fewer than two priced nodes (or a non-positive mean) are skipped; NaN if none.
    """
    dispersions = []
    for row in prices:
        ok = row[~np.isnan(row)]
        if len(ok) >= 2 and ok.mean() > 0:
            dispersions.append(float(ok.std() / ok.mean()))
    return float(np.mean(dispersions)) if dispersions else float("nan")


def _log_price_lag1_autocorrelation(prices: np.ndarray) -> float:
    """Mean over nodes of the lag-1 autocorrelation of log price; NaN if undefined.

    Per node: x = log price minus the node's mean log price (over its months with a price);
    over the pairs of consecutive months that both have a price,
    r = sum(x_t x_{t+1}) / sqrt(sum x_t^2 * sum x_{t+1}^2). Nodes with fewer than two such
    pairs or no variation are skipped.
    """
    values = []
    for p in prices.T:
        ok = np.isfinite(p) & (p > 0)
        if ok.sum() < 3:
            continue
        x = np.full(len(p), np.nan)
        x[ok] = np.log(p[ok])
        x -= np.nanmean(x)
        a, b = x[:-1], x[1:]
        pair = np.isfinite(a) & np.isfinite(b)
        denom = np.sqrt(np.sum(a[pair] ** 2) * np.sum(b[pair] ** 2))
        if pair.sum() >= 2 and denom > 0:
            values.append(float(np.sum(a[pair] * b[pair]) / denom))
    return float(np.mean(values)) if values else float("nan")


def price_statistics(records: list[MonthRecord]) -> dict[str, float]:
    """Price dispersion across nodes, share of months with a priceless node, log-price memory."""
    _require_records(records)
    prices = _prices(records)
    return {
        "price_dispersion": _price_dispersion(prices),
        "share_months_with_priceless_node": float(np.isnan(prices).any(axis=1).mean()),
        "log_price_lag1_autocorrelation": _log_price_lag1_autocorrelation(prices),
    }


def node_averages(records: list[MonthRecord]) -> dict[str, np.ndarray]:
    """Per node (shape (K,)) averages over the months."""
    _require_records(records)
    prices = _prices(records)
    counts = np.array([r.class_counts for r in records], dtype=float)  # months x K x 3
    residents = counts.sum(axis=2)
    with np.errstate(invalid="ignore", divide="ignore"):
        unemployed_share = counts[:, :, UNEMPLOYED] / residents  # NaN where no residents
        priced = ~np.isnan(prices)
        log_sum = np.where(priced, np.log(np.where(priced, prices, 1.0)), 0.0).sum(axis=0)
        mean_log_price = np.where(priced.any(axis=0), log_sum / priced.sum(axis=0), np.nan)
    live = ~np.isnan(unemployed_share)
    share_sum = np.where(live, unemployed_share, 0.0).sum(axis=0)
    mean_unemployed = np.where(live.any(axis=0), share_sum / np.maximum(live.sum(axis=0), 1), np.nan)
    return {
        "mean_log_price": mean_log_price,
        "mean_firms": counts[:, :, 0].mean(axis=0),
        "mean_residents": residents.mean(axis=0),
        "mean_money": np.array([r.node_money for r in records], dtype=float).mean(axis=0),
        "mean_unemployed_share": mean_unemployed,
    }


def output_per_head(records: list[MonthRecord]) -> float:
    """Mean over months of the goods sold in all nodes, divided by the number of agents."""
    _require_records(records)
    n_agents = len(records[0].agent_money)
    return float(np.mean([int(r.goods_sold.sum()) for r in records]) / n_agents)


def profit_rates(records: list[MonthRecord]) -> np.ndarray:
    """(revenue - wages paid) / wages paid, one value per agent-month with wages paid > 0.

    Revenue and wages are the month's amounts before any tax; values are pooled over the
    records, month by month in agent order.
    """
    _require_records(records)
    rates = []
    for r in records:
        paid = r.agent_wages_paid > 0
        wages = r.agent_wages_paid[paid].astype(float)
        rates.append((r.agent_revenue[paid] - wages) / wages)
    return np.concatenate(rates)


_TAX_KINDS = {"wage": WAGE_TAX, "profit": PROFIT_TAX, "wealth": WEALTH_TAX,
              "estate": ESTATE_TAX}


def tax_take(records: list[MonthRecord]) -> dict[str, float]:
    """Taxes collected of each kind, and in total, divided by total revenue over the records.

    NaN for every entry when the records have no revenue.
    """
    _require_records(records)
    taxes = np.sum([r.taxes.sum(axis=1) for r in records], axis=0)  # per tax kind
    revenue = sum(int(r.revenue) for r in records)
    if revenue == 0:
        return {name: float("nan") for name in (*_TAX_KINDS, "total")}
    out = {name: float(taxes[t] / revenue) for name, t in _TAX_KINDS.items()}
    out["total"] = float(taxes.sum() / revenue)
    return out


def market_money_dispersion(records: list[MonthRecord]) -> float:
    """Mean over months of population std / mean of money per resident across nodes.

    Only nodes with residents count; months where their mean is not positive are skipped.
    NaN if no month qualifies.
    """
    _require_records(records)
    values = []
    for r in records:
        residents = r.class_counts.sum(axis=1)
        live = residents > 0
        per_head = r.node_money[live] / residents[live]
        if per_head.size and per_head.mean() > 0:
            values.append(float(per_head.std() / per_head.mean()))
    return float(np.mean(values)) if values else float("nan")
