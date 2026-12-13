"""Transport measures: how money moves between markets (stage 4b, design sections 5, 6 and 8).

All functions are pure. `K` is the number of markets, `E` the number of edges (`graph.edges`,
shape `(E, 2)`, first market's index below the second's). A pattern is `(K,)`, a flow is
`(K, K)` in coins from the row market to the column market, months are counted from 1.
Where a shape starts with `...` the function also takes stacked arrays. An undefined value is
`nan`, handled explicitly so numpy never warns.
"""

import math

import numpy as np

from econostockes.record import CAPITALISTS, WORKERS


def _out(x):
    """A plain float for a 0-d result, the array otherwise."""
    x = np.asarray(x, dtype=float)
    return float(x) if x.ndim == 0 else x


def _centred(pattern) -> np.ndarray:
    pattern = np.asarray(pattern, dtype=float)
    return pattern - pattern.mean()


def spent_share(n_agents: int) -> float:
    """K1: the share of all money spent in a month, 1 - (1 - 1/(2N))^N."""
    if not n_agents >= 1:
        raise ValueError("n_agents must be at least 1")
    return float(1.0 - (1.0 - 1.0 / (2 * n_agents)) ** n_agents)


def cosine_pattern(positions, length: int) -> np.ndarray:
    """cos(2 pi positions / length): positions are market indices on a ring, columns on the torus."""
    if not length > 0:
        raise ValueError("length must be positive")
    return np.cos(2 * math.pi * np.asarray(positions, dtype=float) / length)


def shrink_factor(length: int) -> float:
    """lambda = 2 - 2 cos(2 pi / length): the factor by which D = 1 shrinks the pattern in a month."""
    if not length > 0:
        raise ValueError("length must be positive")
    return float(2.0 - 2.0 * math.cos(2 * math.pi / length))


def pattern_size(values, pattern):
    """Least-squares coefficient of `values` (..., K) on `pattern`, each with its mean over markets
    taken off. A nan anywhere in a set of values gives nan for that set."""
    values = np.asarray(values, dtype=float)
    c = _centred(pattern)
    if np.ptp(pattern) == 0:
        return _out(np.full(values.shape[:-1], np.nan))
    v = values - values.mean(axis=-1, keepdims=True)
    return _out((v * c).sum(axis=-1) / float(c @ c))


def diffusion_from_sizes(start: float, end: float, shrink: float) -> float:
    """(start - end) / (start * shrink); nan when `start` is 0."""
    if start == 0 or shrink == 0:
        return float("nan")
    return float((start - end) / (start * shrink))


def diffusion_from_flow(flow, pattern, mean_money: float, size, shrink: float):
    """The part of D that a flow (..., K, K) carried:
    sum c_i (sent_i - received_i) / (mean_money * size * shrink * sum c_i^2), with the pattern's
    mean taken off and every market's coins sent and received summed over the whole matrix.
    nan when `size` is 0."""
    flow = np.asarray(flow, dtype=float)
    c = _centred(pattern)
    sent = flow.sum(axis=-1)
    received = flow.sum(axis=-2)
    carried = ((sent - received) * c).sum(axis=-1)
    size = np.asarray(size, dtype=float)
    denom = mean_money * size * shrink * float(c @ c)
    out = np.full(np.broadcast(carried, denom).shape, np.nan)
    np.divide(carried, denom, out=out, where=np.broadcast_to(denom != 0, out.shape))
    return _out(out)


def decay_coefficient(ratio: float, months: int, shrink: float) -> float:
    """The D of a plain diffusion that leaves `ratio` of a pattern after `months` months,
    (1 - ratio^(1/months)) / shrink; nan unless ratio > 0."""
    if not months >= 1:
        raise ValueError("months must be at least 1")
    if not ratio > 0:
        return float("nan")
    return float((1.0 - ratio ** (1.0 / months)) / shrink)


def first_and_steady(by_month, steady_from: int) -> tuple[float, float]:
    """The value in month 1, and the mean from month `steady_from` to the last."""
    if not steady_from >= 1:
        raise ValueError("steady_from must be at least 1")
    by_month = np.asarray(by_month, dtype=float)
    tail = by_month[steady_from - 1:]
    steady = float(tail.mean()) if tail.size else float("nan")
    return float(by_month[0]), steady


def build_up_month(by_month, steady: float) -> int | None:
    """The first month in which `by_month` reaches half of `steady`, same sign; None if never,
    or if `steady` is 0 or nan."""
    if np.isnan(steady) or steady == 0:
        return None
    by_month = np.asarray(by_month, dtype=float)
    reached = np.zeros(by_month.shape, dtype=bool)
    np.greater_equal(by_month * np.sign(steady), abs(steady) / 2, out=reached,
                     where=~np.isnan(by_month))
    hits = np.flatnonzero(reached)
    return int(hits[0]) + 1 if hits.size else None


def jobs_between(agent_home, agent_class, agent_firm, n_nodes: int) -> np.ndarray:
    """int64 (K, K): [i, j] is the number of workers living at j whose firm's head lives at i."""
    home = np.asarray(agent_home)
    working = (np.asarray(agent_class) == WORKERS) & (np.asarray(agent_firm) >= 0)
    heads = home[np.asarray(agent_firm)[working]].astype(np.int64)
    living = home[working].astype(np.int64)
    counts = np.bincount(heads * n_nodes + living, minlength=n_nodes * n_nodes)
    return counts.reshape(n_nodes, n_nodes).astype(np.int64)


def edge_gap(values, edges):
    """`values` (..., K) at each edge's first market minus at its second, (..., E)."""
    values = np.asarray(values, dtype=float)
    edges = np.asarray(edges)
    return values[..., edges[:, 0]] - values[..., edges[:, 1]]


def edge_net(flow, edges):
    """Net flow (..., K, K) from each edge's first market to its second, (..., E)."""
    flow = np.asarray(flow, dtype=float)
    edges = np.asarray(edges)
    a, b = edges[:, 0], edges[:, 1]
    return flow[..., a, b] - flow[..., b, a]


def imbalance_size(jobs, pattern, edges, size: float) -> float:
    """The job imbalance per unit of money difference,
    sum (c_i - c_j) n_ij / (size * sum (c_i - c_j)^2) over edges, n_ij = jobs[i, j] - jobs[j, i]."""
    jobs = np.asarray(jobs, dtype=float)
    edges = np.asarray(edges)
    a, b = edges[:, 0], edges[:, 1]
    net = jobs[a, b] - jobs[b, a]
    diff = edge_gap(_centred(pattern), edges)
    denom = size * float(diff @ diff)
    if size == 0 or denom == 0 or np.isnan(denom):
        return float("nan")
    return float(diff @ net) / denom


def rule_spending(money, weights, neighbors, spent: float) -> np.ndarray:
    """K9, (K, K): [i, j] = spent * money[i] * weights[j] / Z_i for j a neighbour of i, Z_i the sum
    of `weights` over i and its neighbours; 0 elsewhere, the diagonal included."""
    money = np.asarray(money, dtype=float)
    weights = np.asarray(weights, dtype=float)
    k = money.shape[0]
    out = np.zeros((k, k))
    for i, near in enumerate(neighbors):
        z = weights[i] + weights[near].sum()
        if z > 0:
            out[i, near] = spent * money[i] * weights[near] / z
        elif np.isnan(z):
            out[i, near] = np.nan
    return out


def share_check(flows, shares) -> tuple[float, float]:
    """K3 over a run. `flows` (T, K, K) is the spending between markets, `shares` (T, K, K) the
    rule's share of what leaves i that goes to j. `gap`: the largest difference over pairs between
    the run's share of what left i that reached j and the rule's. `slope`: how the month's share
    answers the rule's, over months and neighbouring pairs, weighted by what left; nan when the
    rule's shares never leave an even split."""
    flows = np.asarray(flows, dtype=float)
    shares = np.asarray(shares, dtype=float)
    out = flows.sum(axis=2)                                        # (T, K)
    total = out.sum(axis=0)                                        # (K,)
    seen = total > 0
    if not seen.any():
        return float("nan"), float("nan")
    got = flows.sum(axis=0)[seen] / total[seen, None]
    rule = (out[:, :, None] * shares).sum(axis=0)[seen] / total[seen, None]
    gap = float(np.abs(got - rule).max())

    near = (shares > 0).any(axis=0)                                # (K, K) neighbouring pairs
    count = near.sum(axis=1)
    even = np.zeros(near.shape)
    np.divide(1.0, count[:, None], out=even, where=near)
    even = np.where(near, even, 0.0)
    dev = np.where(near, shares - even, 0.0)                       # (T, K, K)
    num = ((flows - out[:, :, None] * even) * dev).sum()
    den = (out[:, :, None] * dev ** 2).sum()
    if not den > 1e-20 * out.sum():
        return gap, float("nan")
    return gap, float(num / den)


def _window_entry(m: np.ndarray, spread: np.ndarray, index: int) -> dict:
    mean = float(m[index])
    se = float(spread[index])
    in_se = mean / se if se > 0 else float("nan")
    return {"start": index + 1, "mean": mean, "se": se, "in_se": in_se}


def dip_and_rebound(paths, window: int = 6) -> tuple[dict | None, dict | None]:
    """`paths` is (n_seeds, T). Every seed's mean over each run of `window` months, then their mean
    over seeds and standard error (sample sd over sqrt n). The dip is the window with the lowest
    mean, if below zero; the rebound the window with the highest mean among those starting after
    the dip's last month, if above zero. Each is None or {"start", "mean", "se", "in_se"}."""
    if not window >= 1:
        raise ValueError("window must be at least 1")
    paths = np.asarray(paths, dtype=float)
    n, months = paths.shape
    if months < window:
        return None, None
    means = np.lib.stride_tricks.sliding_window_view(paths, window, axis=1).mean(axis=2)
    m = means.mean(axis=0)
    spread = np.full(m.shape, np.nan)
    if n >= 2:
        spread = means.std(axis=0, ddof=1) / math.sqrt(n)
        spread[np.ptp(means, axis=0) == 0] = 0.0       # seeds that agree exactly: no spread
    finite = np.isfinite(m)
    if not finite.any():
        return None, None
    low = int(np.argmin(np.where(finite, m, np.inf)))
    if not m[low] < 0:
        return None, None
    dip = _window_entry(m, spread, low)
    first_after = low + window
    rebound = None
    if first_after < m.size:
        later = np.where(finite[first_after:], m[first_after:], -np.inf)
        high = first_after + int(np.argmax(later))
        if finite[high] and m[high] > 0:
            rebound = _window_entry(m, spread, high)
    return dip, rebound


def _need_ring(k: int, name: str) -> None:
    if k % 2 != 0 or k < 4:
        raise ValueError(f"{name} must have an even number of markets, at least 4; got {k}")


def _need_fed(fed: int, k: int) -> None:
    if not 0 <= fed < k:
        raise ValueError(f"fed must be a market between 0 and {k - 1}; got {fed}")


def arc_profile(values, fed: int) -> np.ndarray:
    """On a ring whose markets are numbered round it, the mean over the two ways round of `values`
    at 0, 1, ... K/2 steps from market `fed`; length K/2 + 1."""
    values = np.asarray(values, dtype=float)
    k = values.shape[-1]
    _need_ring(k, "values")
    _need_fed(fed, k)
    steps = np.arange(k // 2 + 1)
    return (values[..., (fed + steps) % k] + values[..., (fed - steps) % k]) / 2.0


def fall_per_edge(profile) -> tuple[float, float]:
    """The fall per step and the R^2 of the straight line through the profile without its two
    ends; nan with fewer than two points left."""
    y = np.asarray(profile, dtype=float)[1:-1]
    if y.size < 2:
        return float("nan"), float("nan")
    x = np.arange(1, y.size + 1, dtype=float)
    dx = x - x.mean()
    dy = y - y.mean()
    slope = float(dx @ dy) / float(dx @ dx)
    ss_tot = float(dy @ dy)
    if np.ptp(y) == 0:
        return 0.0, float("nan")
    if np.isnan(ss_tot) or ss_tot == 0:
        return 0.0 - slope, float("nan")
    resid = dy - slope * dx
    return 0.0 - slope, 1.0 - float(resid @ resid) / ss_tot


def arc_flow(flow, fed: int):
    """The mean over a ring's K edges of the net flow (..., K, K) in the direction away from
    `fed`, towards the market opposite."""
    flow = np.asarray(flow, dtype=float)
    k = flow.shape[-1]
    _need_ring(k, "flow")
    _need_fed(fed, k)
    s = np.arange(k // 2)
    ahead = (fed + s) % k
    behind = (fed - s) % k
    forward = flow[..., ahead, (ahead + 1) % k] - flow[..., (ahead + 1) % k, ahead]
    back = flow[..., behind, (behind - 1) % k] - flow[..., (behind - 1) % k, behind]
    return _out((forward.sum(axis=-1) + back.sum(axis=-1)) / k)


def pump_coefficient(edge_flow: float, mean_money: float, fall: float) -> float:
    """edge_flow / (mean_money * fall); nan when `fall` is 0."""
    if fall == 0 or mean_money == 0:
        return float("nan")
    return float(edge_flow / (mean_money * fall))


def lagged_coefficients(flow, pushes) -> np.ndarray:
    """Least-squares slopes, with an intercept, of a month's `flow` (T, E) on each of `pushes`
    ((T, E) arrays) a month earlier, pooled over months and edges. Rows holding a nan are left
    out. All nan when there are too few rows or a push never varies."""
    p = len(pushes)
    bad = np.full(p, np.nan)
    flow = np.asarray(flow, dtype=float)
    y = flow[1:].ravel()
    x = np.column_stack([np.asarray(q, dtype=float)[:-1].ravel() for q in pushes])
    ok = np.isfinite(y) & np.isfinite(x).all(axis=1)
    y, x = y[ok], x[ok]
    if y.size < p + 2:
        return bad
    xc = x - x.mean(axis=0)
    yc = y - y.mean()
    if np.ptp(x, axis=0).min() == 0 or np.linalg.matrix_rank(xc) < p:
        return bad
    return np.linalg.lstsq(xc, yc, rcond=None)[0]


def gap_in_se(a, b, *, paired: bool) -> float:
    """Mean of `a` minus mean of `b`, in standard errors of that gap. Paired: the standard error of
    the differences (same seeds, same order). Otherwise that of two independent means,
    sqrt(var_a / n_a + var_b / n_b), sample variances. nan with fewer than two values on a side,
    or no spread."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if paired and a.size != b.size:
        raise ValueError(f"a and b must pair up, same length; got {a.size} and {b.size}")
    if a.size < 2 or b.size < 2:
        return float("nan")
    if paired:
        d = a - b
        if np.ptp(d) == 0:
            return float("nan")
        gap = float(d.mean())
        se = float(d.std(ddof=1)) / math.sqrt(d.size)
    else:
        gap = float(a.mean() - b.mean())
        if np.ptp(a) == 0 and np.ptp(b) == 0:
            return float("nan")
        var_a = 0.0 if np.ptp(a) == 0 else float(a.var(ddof=1))
        var_b = 0.0 if np.ptp(b) == 0 else float(b.var(ddof=1))
        se = math.sqrt(var_a / a.size + var_b / b.size)
    if not se > 0:
        return float("nan")
    return gap / se


def verdict(flow_gap: float, state_gap: float, overshoot: bool) -> int:
    """Section 8. 1 plain seepage (neither sign, no overshoot); 2 seepage with memory (both signs,
    gaps of opposite sign, no overshoot); 3 memory and overshoot (both signs, overshoot);
    4 undecided, and whenever a gap is nan. A sign is a gap of more than 3 either way."""
    if np.isnan(flow_gap) or np.isnan(state_gap):
        return 4
    flow_sign = abs(flow_gap) > 3
    state_sign = abs(state_gap) > 3
    if flow_sign and state_sign:
        if overshoot:
            return 3
        return 2 if flow_gap * state_gap < 0 else 4
    if not flow_sign and not state_sign and not overshoot:
        return 1
    return 4


# ---- returns (experiment R) ----

def coin_return(agent_home, agent_class, revenue, wages_paid, n_nodes: int, *,
                capitalists_only: bool = True) -> np.ndarray:
    """Per market, the sum over capitalists living there of (revenue - wages paid) over the sum of
    wages paid; inputs are per agent, already summed over the window. nan where no wages were paid.

    `capitalists_only` False sums every agent instead: only an agent who headed a firm has revenue
    or wages paid, so this counts as a capitalist every earner of the revenue, an owner whose firm
    ended before `agent_class` was read included. Inputs may be several months' per-agent arrays
    concatenated, each entry at that month's home and class."""
    home = np.asarray(agent_home).astype(np.int64)
    cap = (np.asarray(agent_class) == CAPITALISTS if capitalists_only
           else np.ones(home.shape, dtype=bool))
    rev = np.bincount(home[cap], weights=np.asarray(revenue, dtype=float)[cap], minlength=n_nodes)
    wag = np.bincount(home[cap], weights=np.asarray(wages_paid, dtype=float)[cap], minlength=n_nodes)
    out = np.full(n_nodes, np.nan)
    np.divide(rev - wag, wag, out=out, where=wag > 0)
    return out


def _from_zero(values) -> float:
    """Mean of `values` over its standard error over seeds (gap_in_se against 0, paired). Seeds that
    agree exactly give 0 if they are 0, else +-inf."""
    v = np.asarray(values, dtype=float)
    g = gap_in_se(v, np.zeros_like(v), paired=True)
    if math.isnan(g) and v.size >= 2 and np.ptp(v) == 0 and not np.isnan(v[0]):
        return 0.0 if v[0] == 0 else math.copysign(math.inf, v[0])
    return g


def read_returns_verdict(rows: dict) -> dict:
    """Spec 7, returns. `rows` has "closed", "default", "shoppers", "movers", each {"x": per-seed
    values}, the default also "return_pattern" per seed. Returns {"number", "name", "routes", "gap",
    "gaps_se", "nan_inputs"}; routes and gap only for numbers 2 and 3. A nan gap is never read as
    "within three": if the control or the default gap the verdict needs is nan, number is None and
    name "undetermined"; a nan return pattern gives gap None, a nan route gap routes None, and
    `nan_inputs` lists the nan gaps that were needed."""
    se = {k: _from_zero(rows[k]["x"]) for k in ("closed", "default", "shoppers", "movers")}
    se["return_pattern"] = _from_zero(rows["default"]["return_pattern"])
    nan = [k for k, v in se.items() if math.isnan(v)]

    def beyond(g, sign=0):
        return abs(g) > 3 if sign == 0 else g * sign > 3

    names = {0: "the control fails", 1: "money does not follow productivity",
             2: "money follows productivity", 3: "money moves away from productivity"}
    routes = gap = None
    needed: list[str] = []

    def result(number, name):
        return {"number": number, "name": name, "routes": routes, "gap": gap, "gaps_se": se,
                "nan_inputs": needed}

    if "closed" in nan:
        needed = ["closed"]
        return result(None, "undetermined")
    if beyond(se["closed"]):
        return result(0, names[0])
    if "default" in nan:
        needed = ["default"]
        return result(None, "undetermined")
    if not beyond(se["default"]):
        return result(1, names[1])
    number = 2 if se["default"] > 0 else 3
    sign = 1 if number == 2 else -1
    needed = [k for k in ("shoppers", "movers", "return_pattern") if k in nan]
    if "shoppers" not in nan and "movers" not in nan:
        sh, mv = beyond(se["shoppers"], sign), beyond(se["movers"], sign)
        routes = "both" if sh and mv else "shoppers" if sh else "movers" if mv else "only together"
    if "return_pattern" not in nan:
        gap = "stays" if beyond(se["return_pattern"]) else "closes"
    return result(number, names[number])


def published_return(revenue, wages, window: int, estimator: str) -> np.ndarray:
    """What a founder could see of each market's return at the end of each month (stage 4d, section 7.0).

    `revenue` and `wages` are `(T, K)`: the owners' revenue and the wages paid per market and month.
    Row t of the result is R-hat from months t - window + 1 .. t. "sums" is (revenue - wages)
    summed over the window, divided by the wages summed; "mean" averages the monthly ratios
    (revenue - wages) / wages over the months in the window where wages were paid. Rows before
    `window - 1` and windows with no wages paid are nan.
    """
    if estimator not in ("sums", "mean"):
        raise ValueError("estimator must be 'sums' or 'mean'")
    if not window >= 1:
        raise ValueError("window must be at least 1")
    revenue = np.asarray(revenue, dtype=float)
    wages = np.asarray(wages, dtype=float)
    out = np.full(revenue.shape, np.nan)
    paid = wages > 0
    safe = np.where(paid, wages, 1.0)
    monthly = np.where(paid, (revenue - wages) / safe, 0.0)
    for t in range(window - 1, revenue.shape[0]):
        w = slice(t - window + 1, t + 1)
        n_paid = paid[w].sum(axis=0)
        has = n_paid > 0
        if estimator == "sums":
            wage_sum = wages[w].sum(axis=0)
            top = (revenue[w] - wages[w]).sum(axis=0)
        else:
            wage_sum = n_paid.astype(float)
            top = monthly[w].sum(axis=0)
        out[t] = np.where(has, top / np.where(has, wage_sum, 1.0), np.nan)
    return out


def aim_rate(r_hat, dial, edges, months: slice, steepest_half: bool = True) -> float:
    """The share of (month, edge) comparisons where R-hat is strictly higher at the end with the higher A.

    `r_hat` is `(T, K)`, `dial` is `(K,)`, `edges` is `(E, 2)`. A missing or tied R-hat, or equal A,
    is a miss. With `steepest_half` only the ceil(E / 2) edges with the largest |A_i - A_j| count
    (ties in |dA| broken by edge order). nan if there is nothing to compare.
    """
    r = np.asarray(r_hat, dtype=float)[months]
    dial = np.asarray(dial, dtype=float)
    edges = np.asarray(edges)
    d_a = dial[edges[:, 1]] - dial[edges[:, 0]]
    if steepest_half:
        keep = np.argsort(-np.abs(d_a), kind="stable")[: math.ceil(len(edges) / 2)]
        edges, d_a = edges[keep], d_a[keep]
    if r.size == 0 or len(edges) == 0:
        return float("nan")
    d_r = r[:, edges[:, 1]] - r[:, edges[:, 0]]
    hit = (np.sign(d_a) * d_r) > 0          # nan compares False, so missing is a miss
    return float(hit.mean())


def pilot_choice(rates: dict, threshold: float = 0.6):
    """The pilot rule: the shortest window W with an estimator at or above `threshold`, and at that W
    the estimator with the higher rate ("sums" on a tie). `rates` is keyed (W, estimator). None if
    no rate reaches the threshold."""
    for w in sorted({k[0] for k in rates}):
        sums = rates.get((w, "sums"), float("-inf"))
        mean = rates.get((w, "mean"), float("-inf"))
        if max(sums, mean) >= threshold:
            return (w, "sums") if sums >= mean else (w, "mean")
    return None
