"""Market clearing: one price per node and month, firms paid in proportion to goods sold."""


def clear_market(
    spent: int, goods_by_firm: dict[int, int]
) -> tuple[float | None, dict[int, int]]:
    """Clear one market. Returns `(price, revenue_by_firm)`.

    price = spent / total goods, or None when nothing was spent or nothing is on sale.
    Each firm gets floor(spent * goods / total goods) coins; the leftover coins go to the
    firm with the most goods (lowest index on a tie), so revenue sums to `spent`.
    With no goods the revenue is empty and the caller must refund the spenders.
    """
    if spent < 0:
        raise ValueError(f"spent must be non-negative, got {spent}")
    for firm, units in goods_by_firm.items():
        if units < 0:
            raise ValueError(f"goods must be non-negative, got {units} for firm {firm}")
    total = sum(goods_by_firm.values())
    if total == 0:
        return None, {}
    if spent == 0:
        return None, {firm: 0 for firm in goods_by_firm}
    revenue = {firm: spent * units // total for firm, units in goods_by_firm.items()}
    leftover = spent - sum(revenue.values())
    top = min(goods_by_firm, key=lambda f: (-goods_by_firm[f], f))
    revenue[top] += leftover
    return spent / total, revenue
