"""Spending, production, goods-market clearing and prices for `Economy`."""

import math

import numpy as np

from econostockes.firm_learning import appeal, weighted_shares
from econostockes.market import clear_market
from econostockes.policy import PROFIT_TAX
from econostockes.record import SPENDING
from econostockes.system import CAPITALIST, COOPERATIVE, PUBLIC, STATE, output_units
from econostockes.window import ring_sum


class _MarketMixin:
    """Spending and destination weights, production, market clearing, prices and revenue."""

    def attractiveness(self) -> np.ndarray:
        """Per node: employed residents (workers + capitalists) / residents / last price.

        0 for a node without residents.
        """
        k = self.graph.n_nodes
        residents = np.bincount(self.home, minlength=k)
        employed = np.bincount(
            self.home[(self.employer >= 0) | self._runs_firm | (self.firm_type == PUBLIC)],
            minlength=k
        )
        out = np.zeros(k)
        live = residents > 0
        out[live] = employed[live] / residents[live] / self.last_price[live]
        return out

    def _spend_cap(self, b: int) -> int:
        """E1's upper bound for consumer b: its money, except that a capitalist owner keeps its
        wage reserve (`_wage_reserve`: with `owner_keeps_payroll` one month's mean wage for each
        member of its staff; under `capital_enabled` the cash buffer's months instead), and with
        `hh_reserve_instalments` a household with loans keeps the next instalment (this month's
        was paid at step 4); both come off before the floor at 0."""
        m = int(self.money[b])
        if self.config.owner_keeps_payroll or self._capital_on:
            m -= self._wage_reserve(b)
        if (self._hh_credit_on and self.money_config.hh_reserve_instalments
                and self._has_hh_loan(b)):
            m -= self._instalments_due(b)
        return max(m, 0)

    def _expenditure_rule(self, a: int) -> None:
        """E1: a consumer b != a spends a uniform amount in [0, cap_b] into the pool."""
        b = int(self.rng.integers(self.config.n_agents - 1))
        if b >= a:
            b += 1
        m = int(self.rng.integers(self._spend_cap(b) + 1))
        self.money[b] -= m
        if self.config.revenue_rule == "wright":
            self.pool += m
            return
        self._post(self.deposit_bank[b], self._cb_bank, m)  # waits at the CB until clearing
        origin = int(self.home[b])
        options = self._destinations[origin]
        if len(options) == 1:
            node = origin
        else:
            cdf = self._destination_cdf[origin]
            node = int(options[cdf.searchsorted(self.rng.random() * cdf[-1], side="right")])
        self._spent[node] += m
        self._spent_from[origin, node] += m
        spenders = self._spenders[node]
        spenders[b] = spenders.get(b, 0) + m
        if self._survival_records:  # the profit pool: who spent, classed now (task 11)
            if self.firm_type[b] == CAPITALIST:
                self._owner_spent[node] += m
            else:
                self._other_spent[node] += m

    def _update_destination_weights(self) -> None:
        """Cumulative weights of each node's destinations.

        The weight is `boost * (1 / last_price) ** price_sensitivity`; the boost term is skipped
        when the boost is all ones.
        """
        log_weight = -self.config.price_sensitivity * np.log(self.last_price)
        if not (self._demand_boost == 1.0).all():  # all ones: skip, so floats stay bit-identical
            log_weight = log_weight + np.log(self._demand_boost)
        self._destination_cdf = []
        for options in self._destinations:
            w = np.exp(log_weight[options] - log_weight[options].max())
            self._destination_cdf.append(np.cumsum(w))

    def _production_rule(self, a: int) -> None:
        """Output mode: a producer adds its share of the firm's output to the firm's stock.

        Producers are the staff, and in a co-op or state firm also the head, as in a capitalist
        firm under `working_owner` (`_producers`; a solo owner produces). A firm of n producers
        and type
        productivity A makes `output_units(n, rho, A)` in all, so an activation adds that
        divided by n. Whole units go on sale; the fraction waits in `firm_carry`. With
        rho == 1 and A == 1 each activation adds exactly one unit by the integer path and the
        carry is not touched.
        """
        if self.capital.monthly_production:
            return  # step 8b (`_monthly_production`) makes the month's output instead
        owner = int(self.employer[a])
        if owner < 0:
            if self.firm_type[a] not in (COOPERATIVE, STATE) and not (
                    self._owner_on and self.firm_type[a] == CAPITALIST):
                return
            owner = a  # a co-op or state head, or a working owner (plan B task 2)
        firm_type = int(self.firm_type[owner])
        if firm_type == PUBLIC:
            return  # public employees make no goods to sell (public finance task 3)
        rho, prod = self.system.scale_exponent, self._productivity(firm_type)
        # The capital bonus (decision 3): a capitalist firm with capital K > 0 makes one more
        # unit with probability capital_bonus x coverage (`_capital_rng`).
        extra = 0
        if (self._capital_on and firm_type == CAPITALIST and self._vintages[owner]
                and self._capital_rng.random()
                < self._capital_bonus(owner, self._producers(owner))):
            extra = 1
        dial = self._market_productivity
        node = int(self.home[owner])
        if dial is not None:
            prod = prod * float(dial[node])
        if rho == 1.0 and prod == 1.0:
            if dial is not None:
                self._dial_expected[node] += 1.0 + extra
                self._dial_units[node] += 1 + extra
            self._add_goods(owner, firm_type, 1 + extra)
            return
        if extra:
            self._add_goods(owner, firm_type, extra)
            if dial is not None:  # the bonus unit is in both accounts, as in `_monthly_production`
                self._dial_expected[node] += extra
                self._dial_units[node] += extra
        n = self._producers(owner)
        share = output_units(n, rho, prod) / n
        total = float(self.firm_carry[owner]) + share
        whole = int(total)
        self.firm_carry[owner] = total - whole
        if dial is not None:
            self._dial_expected[node] += share
            self._dial_units[node] += whole
        if whole:
            self._add_goods(owner, firm_type, whole)

    def _monthly_production(self) -> None:
        """Step 8b, under `capital.monthly_production`: each firm (heads in index order) makes
        its month's output at once (every running firm, `_runs_firm`: a solo firm too). A firm of
        n producers (`_producers`: the staff, and in a co-op or state firm, or a capitalist one
        under `working_owner`, the head too) adds `firm_carry + output_units(n, rho, A)`; whole units go on sale
        and the fraction stays in `firm_carry`. Draws nothing."""
        rho = self.system.scale_exponent
        for head in np.flatnonzero(self._runs_firm).tolist():
            firm_type = int(self.firm_type[head])
            if firm_type == PUBLIC:
                continue  # a public employer makes no goods (public finance task 3)
            n = self._producers(head)
            prod = self._productivity(firm_type)
            node = int(self.home[head])
            if self._market_productivity is not None:
                prod = prod * float(self._market_productivity[node])
            output = output_units(n, rho, prod)
            # The capital bonus (decision 3), steady: capital_bonus x coverage x staff.
            if self._capital_on and firm_type == CAPITALIST and self._vintages[head]:
                output += self._capital_bonus(head, n) * n
            total = float(self.firm_carry[head]) + output
            whole = int(total)
            self.firm_carry[head] = total - whole
            if self._market_productivity is not None:
                # The bonus is in both accounts: its fraction joins the carry.
                self._dial_expected[node] += output
                self._dial_units[node] += whole
            if whole:
                self._add_goods(head, firm_type, whole)

    def _add_goods(self, owner: int, firm_type: int, units: int) -> None:
        self.goods[owner] = self.goods.get(owner, 0) + units
        if firm_type != CAPITALIST:
            by_type = self._goods_by_type.setdefault(owner, {})
            by_type[firm_type] = by_type.get(firm_type, 0) + units

    def _clear_markets(self) -> None:
        """Month end, output mode: price, pay firm owners, refund or perish, reset.

        Government purchases (`_gov_spent`, public finance task 4) are part of each node's
        spending, so they set its price and are booked as revenue like household spending; at a
        node without goods they return to the treasury (Review Focus 2), not to any agent."""
        k = self.graph.n_nodes
        self._month_price = np.full(k, np.nan)
        self._month_spent = np.zeros(k, dtype=np.int64)
        self._month_goods_sold = np.zeros(k, dtype=np.int64)
        if self.config.record_spenders:
            self._month_spender_hhi = np.full(k, np.nan)
        self.firm_share_last[:] = 0.0
        by_node: list[dict[int, int]] = [{} for _ in range(k)]
        for owner, units in self.goods.items():
            by_node[int(self.home[owner])][owner] = units
        for node in range(k):
            spent = int(self._spent[node])
            price, revenue = clear_market(spent, by_node[node])
            if price is not None:
                self.last_price[node] = price
                self._price_known[node] = True
                self._month_price[node] = price
                self._month_spent[node] = spent
                if self.config.record_spenders and spent:
                    self._month_spender_hhi[node] = sum(
                        (c / spent) ** 2 for c in self._spenders[node].values())
                self._month_goods_sold[node] = sum(by_node[node].values())
                total_sold = int(self._month_goods_sold[node])
                for owner, units in by_node[node].items():
                    self._firm_sold[owner] += units
                    if self._customer_on:
                        typed = self._goods_by_type.get(owner, {})
                        self._cap_units[owner] += units - sum(typed.values())
                    if total_sold:
                        self.firm_share_last[owner] = units / total_sold
            if self._types_on:
                self._book_by_appeal(revenue, node)
            else:
                for owner, coins in revenue.items():
                    self._revenue += coins
                    for firm_type, part in self._revenue_by_type(owner, coins):
                        self._book_revenue(owner, firm_type, part, node)
            if by_node[node]:  # goods were on sale: the spending is final
                self._flows[SPENDING, :, node] += self._spent_from[:, node]
                if self._pf_on:
                    self._gov_cleared[node] = self._gov_spent[node]
                if self._survival_records:
                    pool = self._pool
                    pool["final_spending"] += spent
                    pool["owner_spending"] += int(self._owner_spent[node])
                    pool["other_spending"] += int(self._other_spent[node])
                    pool["investment"] += sum(self._capital_orders[node].values())
                    if self._pf_on:
                        pool["government_spending"] += int(self._gov_spent[node])
                if self._capital_orders[node]:
                    self._buy_capital(node, sum(by_node[node].values()), spent)
            else:  # no goods: refund every spender exactly what it spent here
                for b, coins in self._spenders[node].items():
                    self.money[b] += coins
                    self._post(self._cb_bank, self.deposit_bank[b], coins)
                for b, coins in self._capital_orders[node].items():  # capital orders too
                    if self._books_firm(b):  # back to the firm cash that paid it
                        self.firm_cash[b] += coins
                        self._post(self._cb_bank, self.cash_bank[b], coins)
                        self._cash_flow("refunds", coins)
                        continue
                    self.money[b] += coins
                    self._post(self._cb_bank, self.deposit_bank[b], coins)
                if self._pf_on and self._gov_spent[node]:  # purchases: back to the treasury
                    coins = int(self._gov_spent[node])
                    self.treasury += coins
                    self._post(self._cb_bank, self._treasury_bank, coins)
                    self._purchases_month["refunded"] += coins
        self._spent[:] = 0
        if self._pf_on:
            self._gov_spent[:] = 0
        self._spent_from[:] = 0
        self._spenders = [{} for _ in range(k)]
        if self._survival_records:
            self._owner_spent[:] = 0
            self._other_spent[:] = 0
        if self._capital_on:
            self._capital_orders = [{} for _ in range(k)]
            self._install_pending()
        self.goods = {}
        self._goods_by_type = {}

    def _book_by_appeal(self, revenue: dict[int, int], node: int) -> None:
        """Book a node's revenue under `firm_types` (plan B task 3, ruling B3): `clear_market`'s
        split of each owner's coins over its goods' types (`_revenue_by_type`); the
        non-capitalist parts are booked as they are, so co-op and state goods keep their unit
        share exactly; the capitalist parts, summed to C, are given out by
        `weighted_shares`(C, capitalist units x `_appeal`) (largest remainder) and each owner's
        share is booked in one `_book_revenue` call (the profit tax deducts the month's wages
        once, N13). Owners with goods of several types take part with their capitalist units
        only (N15). With every appeal equal this is the unit-proportional largest-remainder
        split, within one coin per firm of `clear_market`'s (N10)."""
        pot = 0
        weights: dict[int, float] = {}
        for owner, coins in revenue.items():
            self._revenue += coins
            for firm_type, part in self._revenue_by_type(owner, coins):
                if firm_type == CAPITALIST:
                    pot += part
                else:
                    self._book_revenue(owner, firm_type, part, node)
            typed = self._goods_by_type.get(owner, {})
            units = self.goods[owner] - sum(typed.values())
            if units > 0:
                weights[owner] = units * self._appeal(owner)
        if not weights:
            return
        for owner, share in weighted_shares(pot, weights).items():
            self._book_revenue(owner, CAPITALIST, share, node)

    def _appeal(self, head: int) -> float:
        """A firm's appeal at its node (spec layer 3): theta = exp(log theta) under
        `firm_types`; 1 for a head with no type (no capitalist firm now: goods made by a firm
        that has since ended) and with the switch off."""
        x = float(self._log_theta[head])
        if math.isnan(x):
            return 1.0
        theta = math.exp(x)
        if not self._customer_on:
            return theta
        node = int(self.home[head])
        return appeal(theta, float(self._customer_stock[head]), float(self._z_bar[node]),
                      float(self._g_bar[node]), self._walk_in, self.survival.appeal_elasticity)

    def _own_window(self, head: int) -> tuple[int, int, int]:
        """The firm's window revenue, window units and the k months they cover
        (`_firm_revenue_window`, `_firm_units_window` over `_firm_months`); (0, 0, 0) with
        `firm_types` off or without firm windows."""
        if not self._types_on or not self._firm_windows_on:
            return 0, 0, 0
        # `_firm_months` for one head: its age, + 1 after this month's push
        months = self.month - int(self._founded_month[head]) + self._firm_pushed
        units, k = self._firm_units_window.sum_at(head, months)
        coins, _ = self._firm_revenue_window.sum_at(head, months)
        return coins, units, k

    def _own_price(self, head: int) -> float:
        """The firm's own revenue per unit sold over the months of its windows (S8): window
        revenue / window units (`_own_window`); NaN with no unit sold (a firm founded this
        month among them) or with `firm_types` off."""
        coins, units, _ = self._own_window(head)
        return coins / units if units > 0 else math.nan

    def _node_price_over(self, node: int, k: int) -> float:
        """The node's window spending / window units over its last k month ends (the node
        windows, pushed at 10b with the firm windows); NaN with no unit sold in them."""
        if k <= 0:
            return math.nan
        if k > len(self._node_prices):  # more months than the window holds: its rows repeat
            rows = (self._node_price_next - 1 - np.arange(k)) % len(self._node_prices)
            units = int(self._node_units[rows, node].sum())
            return int(self._node_spent[rows, node].sum()) / units if units > 0 else math.nan
        units = ring_sum(self._node_units[:, node], self._node_price_next, k)
        if units <= 0:
            return math.nan
        return ring_sum(self._node_spent[:, node], self._node_price_next, k) / units

    def _rel_price(self, head: int) -> float:
        """a_hat (plan B task 3): `_own_price` over the node's price measured over exactly the
        same months (`_node_price_over` the k months of `_own_window`; ruling T3 I1: p_hat's
        full window would bias a young firm's a_hat when prices trend), the firm's own price
        relative to its node's, which carries its hidden type into its hiring rules; 1 where
        either is missing (a founder, a firm that has not sold, a node with no sale in those
        months) and with `firm_types` off. p_hat itself (`_price_estimate`) is unchanged."""
        coins, units, k = self._own_window(head)
        if units <= 0 or not self._search_on:
            return 1.0
        node = self._node_price_over(int(self.home[head]), k)
        if math.isnan(node) or not node > 0:
            return 1.0
        return (coins / units) / node

    def _revenue_by_type(self, owner: int, coins: int) -> list[tuple[int, int]]:
        """Split an owner's revenue over the firm types its goods were made under.

        In proportion to the units, rounded down; the leftover coins go to the type with the
        most units (the first such). Almost always the goods have one type.
        """
        typed = self._goods_by_type.get(owner)
        if typed is None:
            return [(CAPITALIST, coins)]
        total = self.goods[owner]
        units = {CAPITALIST: total - sum(typed.values()), **typed}
        units = {t: u for t, u in units.items() if u > 0}
        if len(units) == 1:
            return [(next(iter(units)), coins)]
        parts = {t: coins * u // total for t, u in units.items()}
        parts[max(units, key=units.get)] += coins - sum(parts.values())
        return list(parts.items())

    def _book_revenue(self, owner: int, firm_type: int, coins: int, node: int) -> None:
        """Pay revenue for goods made under `firm_type` by the firm headed by `owner`.

        Co-op and state goods pay the firm's cash, untaxed, or the treasury if the firm has
        ended (asset lock). Capitalist goods pay the owner, less profit tax; under `firm_books`
        they pay the capitalist firm's cash (survival task 8).
        """
        cb = self._cb_bank
        if self._survival_records:  # the profit pool (task 11)
            term = "capitalist_revenue" if firm_type == CAPITALIST else "noncapitalist_revenue"
            self._pool[term] += coins
        if firm_type in (COOPERATIVE, STATE):
            if self.firm_type[owner] == firm_type:
                self.firm_cash[owner] += coins
                self._post(cb, self.cash_bank[owner], coins)
                if firm_type == COOPERATIVE:
                    self._coop_revenue[owner] += coins
                else:
                    self._state_revenue[owner] += coins
            else:
                self.treasury += coins
                self._post(cb, self._treasury_bank, coins)
            return
        tax = self._profit_tax(owner, coins)
        if self._books_firm(owner):  # firm books: the firm's cash, not the owner's money
            self.firm_cash[owner] += coins - tax
            self._post(cb, self.cash_bank[owner], coins - tax)
            self._cash_flow("revenue", coins - tax)
            self._undrawn[owner] += coins - tax  # the owner's claim (task 9)
        else:
            self.money[owner] += coins - tax
            self._post(cb, self.deposit_bank[owner], coins - tax)
        self.treasury += tax
        self._post(cb, self._treasury_bank, tax)
        self._taxes[PROFIT_TAX, node] += tax
        self._agent_revenue[owner] += coins

    def _market_sample_rule(self, a: int) -> None:
        """M1: if a works in a firm, its owner receives a uniform amount in [0, V]."""
        if self.employer[a] >= 0:
            owner = int(self.employer[a])
        elif self._staff[a]:
            owner = a
        else:
            return
        m = int(self.rng.integers(self.pool + 1))
        self.pool -= m
        self.money[owner] += m
        self._revenue += m
        self._agent_revenue[owner] += m
