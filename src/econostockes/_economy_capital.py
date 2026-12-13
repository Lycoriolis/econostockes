"""Capital stock, depreciation, used-capital lots, and investment for `Economy`."""

import math

import numpy as np

from econostockes.bank import pro_rata_cuts
from econostockes.capital import (
    allocate_units,
    capital_target,
    capital_wanted,
    expected_unit_return,
    vintage_book,
)
from econostockes.system import CAPITALIST


class _CapitalMixin:
    """Productive capital vintages, used-capital resale, and investment decisions."""

    def _init_capital(self) -> None:
        """Installed capital (capital plan A, task 6; decisions 3-4). Always allocated; under
        `capital_enabled` `_capital_rng` is spawned from the economy's generator (which
        spawning leaves as it was), after the banks' generator, and is the only source of the
        capital draws (unit failures and the output bonus).

        Per head, `_vintages[head]` lists [units, unit cost in milli-coins, step month
        installed], oldest first. The capital identity's terms are whole units: units
        `_capital_pending` bought and not yet installed (Task 7) and `_used_lots` on the used
        market (Task 8; [seller, node, units, unit price, months listed]), against the cumulative
        `_capital_start` (units given outside the market), `_capital_bought`,
        `_capital_failed` and `_capital_scrapped`. This month's failed and scrapped units are
        `_failed_month` and `_scrapped_month`; last month's firm interest per head, deducted
        from this month's taxable profit, is `_firm_interest_last`. Investment (task 7): the
        month's orders per node `_capital_orders`, the coins behind each head's pending units
        `_pending_cost`, and per head this month's `_invested_units` and `_invested_coins`."""
        n = self.config.n_agents
        self._capital_on = self.capital.capital_enabled
        self._capital_rng: np.random.Generator | None = None
        if self._capital_on:
            self._capital_rng = self.rng.spawn(1)[0]
        self._vintages: list[list[list[int]]] = [[] for _ in range(n)]
        self._capital_pending = np.zeros(n, dtype=np.int64)
        self._used_lots: list[list[int]] = []
        self._capital_start = 0
        self._capital_bought = 0
        self._capital_failed = 0
        self._capital_scrapped = 0
        self._failed_month = 0
        self._scrapped_month = 0
        self._firm_interest_last = np.zeros(n, dtype=np.int64)
        # Investment (task 7): per node, this month's capital orders {head: coins}, kept apart
        # from `_spenders` (ruling N15); per head, this month's units installed and coins spent
        # on orders that were final at clearing.
        self._capital_orders: list[dict[int, int]] = [{} for _ in range(self.graph.n_nodes)]
        self._invested_units = np.zeros(n, dtype=np.int64)
        self._invested_coins = np.zeros(n, dtype=np.int64)
        self._pending_cost: dict[int, int] = {}  # per head, coins behind its pending units
        # The used market (task 8; spec 4b-b): lots [seller, node, units, unit price in coins,
        # months listed], in listing order; the first `_lots_offered` were on offer at this
        # month's step 7b (the later ones were listed since and do not age at 10b). Heads whose
        # firm ended with an order or pending units this month (their units are listed at
        # clearing). This month's used units listed and sold.
        self._lots_offered = 0
        self._orphaned: set[int] = set()
        # per node, the nodes whose lots its residents can buy: itself and its neighbours
        self._reach = [frozenset(d.tolist()) for d in self._destinations]
        self._listed_month = 0
        self._used_sold_month = 0
        self._orphan_listed_month = 0  # of `_listed_month`: units listed on arrival at clearing
        # per node, whether it has ever cleared at a price (`last_price` holds it since)
        self._price_known = np.zeros(self.graph.n_nodes, dtype=bool)

    def capital_units(self, head: int) -> int:
        """The units installed at `head`'s firm."""
        return sum(v[0] for v in self._vintages[head])

    def capital_identity_gap(self) -> int:
        """Installed + pending + listed units - (start + bought - failed - scrapped); 0 every
        month."""
        installed = sum(v[0] for vintages in self._vintages for v in vintages)
        pending = int(self._capital_pending.sum())
        listed = sum(lot[2] for lot in self._used_lots)
        return (installed + pending + listed
                - (self._capital_start + self._capital_bought - self._capital_failed
                   - self._capital_scrapped))

    def _endow_capital(self, head: int, units: int, unit_cost_milli: int,
                       month_installed: int | None = None) -> None:
        """Install `units` at `head`'s firm outside the market (tests, an endowment): a new
        vintage (installed this month unless given), counted in `_capital_start`."""
        month = self.month if month_installed is None else month_installed
        self._vintages[head].append([int(units), int(unit_cost_milli), int(month)])
        self._capital_start += int(units)

    def _book_milli(self, head: int, month: int | None = None) -> int:
        """The book value of `head`'s installed capital in milli-coins at step `month`
        (this month unless given): each vintage at age month - month installed."""
        t = self.month if month is None else month
        life = self.capital.book_life
        return sum(vintage_book(u, cost, t - installed, life)
                   for u, cost, installed in self._vintages[head])

    def _wear_step(self) -> None:
        """Step 1c (`capital_enabled`): heads with capital in index order, vintages oldest
        first, each vintage loses binomial(units, `depreciation`) units (`_capital_rng`); a
        vintage left with no unit goes. The month's wear per head is its book at the last month
        end (age one month less) minus its book now, after the failures (amortisation plus the
        failed units' book), plus the milli-coins it carries (`_wear_milli`): the whole coins
        go into `_wear_month` and the rest carries on, so over a vintage's life the wear
        booked is its cost. A head with a carry and no vintage (its only order bought no
        unit) books its carry the same way."""
        p = self.capital.depreciation
        life = self.capital.book_life
        t = self.month
        carries = self._wear_milli
        for head, vintages in enumerate(self._vintages):
            if not vintages:
                if carries[head]:
                    self._wear_month[head], carries[head] = divmod(int(carries[head]), 1000)
                continue
            before = after = 0
            kept = []
            for units, cost, installed in vintages:
                before += vintage_book(units, cost, t - 1 - installed, life)
                failed = int(self._capital_rng.binomial(units, p))
                self._failed_month += failed
                self._capital_failed += failed
                units -= failed
                if units:
                    after += vintage_book(units, cost, t - installed, life)
                    kept.append([units, cost, installed])
            self._vintages[head] = kept
            self._wear_month[head], carries[head] = divmod(
                int(carries[head]) + before - after, 1000)

    def _capital_bonus(self, owner: int, producers: int) -> float:
        """capital_bonus x coverage, coverage = min(1, K / (`capital_per_worker` x producers)),
        producers `_producers` (the staff, and the working owner under `working_owner`)."""
        cap = self.capital
        k = self.capital_units(owner)
        return cap.capital_bonus * min(1.0, k / (cap.capital_per_worker * producers))

    def _retire_capital(self, head: int) -> None:
        """A firm holding capital ends (`_end_firm`): its vintages are listed on the used market
        as one lot of the former owner (`_list_lot`) and cleared, so a firm the head founds
        again starts without capital (it may buy the lot like anyone else)."""
        self._list_lot(head, self._vintages[head])
        self._vintages[head] = []

    def _list_lot(self, seller: int, vintages: list[list[int]]) -> None:
        """List `vintages` (each [units, unit cost milli, month installed]) as one used lot of
        `seller` at its home node (spec 4b-b): unit price max(1, floor(`fire_sale_haircut` x
        book / units)) coins, the book at this step month, in integers; 0 months listed."""
        units = sum(v[0] for v in vintages)
        if units <= 0:
            return
        life = self.capital.book_life
        book = sum(vintage_book(u, cost, self.month - installed, life)
                   for u, cost, installed in vintages)
        num, den = self._fire_sale
        price = max(1, num * book // (den * units * 1000))
        self._used_lots.append([int(seller), int(self.home[seller]), int(units), int(price), 0])
        self._listed_month += units

    def _buy_used_lots(self, wanted: dict[int, int], budgets: dict[int, int]) -> None:
        """Step 7b, before the market orders (spec 4b-b, ruling S7): the lots, oldest first
        (most months listed, ties to the lower seller), each split over the investing heads
        whose home is the lot's node or a neighbour, other than the lot's seller (a seller
        never buys its own lot), and only while the lot's unit price is below the most recent
        market price at the buyer's node, what it expects to pay for new units (a node that
        has never cleared at a price offers no comparison, so its residents take no used
        units). The split rations effective demand (controller ruling): a buyer's demand is its
        wanted units still unmet, at most what its budget still buys at the lot's price, and the
        lot's units (at most the demand in all) go pro rata to that demand by `allocate_units`'
        largest remainder (exact ties to the lower head). Bought units are pending at the price paid
        (`_pending_cost`) and are final spending (`_invested_coins`); `wanted` and `budgets` are cut
        in place. Payment goes at once to the seller (`_pay_lot`). A lot sold out leaves the market,
        and
        lot claims of a seller with no lot left are dropped (`_drop_lot_claims`). Draws
        nothing."""
        lots = self._used_lots
        for i in sorted(range(len(lots)), key=lambda j: (-lots[j][4], lots[j][0])):
            seller, node, units, price, _ = lots[i]
            demand = {}
            for head, want in wanted.items():
                home = int(self.home[head])
                if (want > 0 and head != seller and node in self._reach[home]
                        and self._price_known[home] and price < self.last_price[home]):
                    d = min(want, budgets[head] // price)
                    if d > 0:
                        demand[head] = d
            if not demand:
                continue
            total = sum(demand.values())
            for head, got in allocate_units(min(units, total), total, demand).items():
                if not got:
                    continue
                coins = got * price
                self._pay_lot(head, seller, coins)
                self._capital_pending[head] += got
                self._pending_cost[head] = self._pending_cost.get(head, 0) + coins
                self._invested_coins[head] += coins
                self._used_sold_month += got
                wanted[head] -= got
                budgets[head] -= coins
                lots[i][2] -= got
        self._used_lots = [lot for lot in lots if lot[2] > 0]
        self._drop_lot_claims()

    def _pay_lot(self, buyer: int, seller: int, coins: int) -> None:
        """A used-lot payment (spec 4b-b, Review Focus 4, ruling S8): `coins` go at once from the
        buyer's money (its firm's cash under `firm_books`) to the former owner's account. While the
        former owner owes on its line at any bank, the proceeds pay its lenders first, pari passu by
        claim (suspense + debt,
        `pro_rata_cuts`), each part in the order interest (none is due between step 10s: it
        accrues there), suspense, principal (`_repay_firm`); only the rest stays with the
        owner. Step 10 keeps its timing and collects what is still owed from the owner. Under
        `firm_books` the seller is a closed firm's owner, not liable for its debt: the proceeds
        pay the lot's claims first (`_pay_lot_claims`), the rest goes to the seller."""
        if self._books_firm(buyer):  # firm books: bought from firm cash
            self.firm_cash[buyer] -= coins
            payer = int(self.cash_bank[buyer])
            self._cash_flow("invested", coins)
        else:
            self.money[buyer] -= coins
            payer = int(self.deposit_bank[buyer])
        if self._books_on:  # limited liability: the lot's claims, then the seller (task 10)
            self._pay_lot_claims(payer, seller, coins)
            return
        self._post(payer, self.deposit_bank[seller], coins)
        self.money[seller] += coins
        lenders = [b for b, bank in enumerate(self.banks)
                   if bank.firm_debt[seller] > 0 or bank.firm_suspense[seller] > 0]
        if not lenders:
            return
        claims = np.array([int(self.banks[b].firm_suspense[seller])
                           + int(self.banks[b].firm_debt[seller]) for b in lenders],
                          dtype=np.int64)
        parts = pro_rata_cuts(min(coins, int(claims.sum())), claims)
        for b, part in zip(lenders, parts.tolist()):
            self._repay_firm(seller, False, part, 0, b, cash=False)
            bank = self.banks[b]
            if bank.firm_debt[seller] == 0 and bank.firm_suspense[seller] == 0:
                bank.firm_milli[seller] = 0  # a fraction of a coin of interest is dropped
        if not any(bank.firm_debt[seller] > 0 for bank in self.banks):
            self._owner_debt[seller] = False

    def _pay_lot_claims(self, payer: int, seller: int, coins: int) -> None:
        """Under `firm_books` (task 10): a used-lot payment of `coins` from bank `payer` pays the
        seller's lot claims (`_lot_claims`: principal written off when its firm closed) pari
        passu by claim (`pro_rata_cuts`, lenders in index order), each part a recovery at that
        lender (`Bank.recover`); the rest goes to the seller's money."""
        claims = self._lot_claims.get(seller, {})
        lenders = sorted(b for b, c in claims.items() if c > 0)
        rest = coins
        if lenders:
            owed = np.array([claims[b] for b in lenders], dtype=np.int64)
            parts = pro_rata_cuts(min(coins, int(owed.sum())), owed)
            for b, part in zip(lenders, parts.tolist()):
                if part <= 0:
                    continue
                self._post(payer, b, part)
                self.banks[b].recover(part)
                claims[b] -= part
                rest -= part
            if not any(c > 0 for c in claims.values()):
                del self._lot_claims[seller]
        if rest:
            self._post(payer, self.deposit_bank[seller], rest)
            self.money[seller] += rest

    def _drop_lot_claims(self) -> None:
        """Claims of a seller with no lot left on the market (and none still to be listed,
        `_orphaned`) are dropped: nothing is left to recover them from (task 10)."""
        if not self._lot_claims:
            return
        sellers = {lot[0] for lot in self._used_lots} | self._orphaned
        for seller in [s for s in self._lot_claims if s not in sellers]:
            del self._lot_claims[seller]

    def _age_used_lots(self) -> None:
        """Step 10b (`capital_enabled`; spec 4b-b): each lot that was on offer at this month's
        step 7b (the first `_lots_offered`) ages a month; a lot unsold for
        `used_unsold_months` is scrapped, recovering nothing (`_capital_scrapped`,
        `_scrapped_month`). Lots listed since (this month's closures) start at 0. Lot claims of
        a seller left with no lot are dropped (`_drop_lot_claims`)."""
        limit = self.capital.used_unsold_months
        kept = []
        for i, lot in enumerate(self._used_lots):
            if i < self._lots_offered:
                lot[4] += 1
                if lot[4] >= limit:
                    self._capital_scrapped += lot[2]
                    self._scrapped_month += lot[2]
                    continue
            kept.append(lot)
        self._used_lots = kept
        self._lots_offered = 0
        self._drop_lot_claims()

    def _wage_reserve(self, head: int) -> int:
        """Coins a capitalist owner keeps for its payroll: `owner_keeps_payroll`'s one month
        of the mean wage per staff member, or under `capital_enabled` max(`cash_buffer_months`,
        that month) months of it, replacing it (spec 4b-c, ruling S13); 0 for any other head,
        and for every head under `firm_books`. The spending cap and the investment budget use
        the same reserve."""
        if self.firm_type[head] != CAPITALIST or self._books_on:
            return 0  # under firm books the firm holds its buffer (spec layer 2)
        keeps = 1 if self.config.owner_keeps_payroll else 0
        months = max(self.capital.cash_buffer_months, keeps) if self._capital_on else keeps
        return months * len(self._staff[head]) * self._two_avg_wage // 2

    def _investment_budget(self, head: int) -> int:
        """Internal funds for investment (spec "Financing"): money - household debt - the wage
        reserve (`_wage_reserve`), at least 0. Under `firm_books` (spec layer 2, ruling S8):
        firm cash - the buffer (`_buffer`, last 10b's; under posted wages at least the payroll
        still due this month, `_payroll_owed`, since a hire or raise after 10b raises the bill
        above it, plus the posted wage of each open vacancy, `_vacancies`, the hires it has
        committed to: task 10 fix rounds 2-3) - step 10's due (`_firm_due`: interest, suspense and
        instalment at each lender, task 8 review M3), at least 0, so the firm's cash never goes
        below 0."""
        if self._books_firm(head):
            keep = int(self._buffer[head])
            if self._posted_on:  # wages owed this month and of the open vacancies (task 10
                # fix rounds 2-3): a firm that posted vacancies at 6c has committed that payroll
                keep = max(keep, self._payroll_owed(head)
                           + self._posted(head) * self._vacancies(head))
            return max(int(self.firm_cash[head]) - keep - self._firm_due(head), 0)
        return max(int(self.money[head]) - self._household_debt(head)
                   - self._wage_reserve(head), 0)

    def _payroll_owed(self, head: int) -> int:
        """Posted wages: the payroll `head` still owes this month, its posted wage (`_posted`)
        times its staff not yet paid a wage this month (`_payroll_paid`, which holds the
        workers it paid and those another employer paid this month: one wage a month)."""
        paid = self._payroll_paid.get(head, set())
        return self._posted(head) * sum(w not in paid for w in self._staff[head])

    def _investment_units(self, head: int) -> int:
        """Units the capitalist firm `head` wants at step 7b (`_wanted_units` on its staff
        window over the months the firm has existed)."""
        avail = int(self._firm_months()[head])
        s, k = self._firm_staff_window.sum_at(head, avail)
        return self._wanted_units(head, s, k)

    def _wanted_units(self, head: int, staff_sum: int, k: int) -> int:
        """Spec "Investment", 4b-a, j: the target K* = ceil(`capital_per_worker` x expected
        staff), expected staff the exact mean staff_sum / k of the staff window over the months
        the firm has existed (`full=False`; k = 0 in its founding month, so K* = 0; ruling S6);
        then `capital_wanted` of the installed and pending units. 0 when the return gate
        (`return_gate`) fails: `expected_unit_return` with the firm's share of last month's
        goods at its market and `depreciation` as the wear term (physical wear, not
        1 / `book_life`; ruling N4) must exceed the monthly loan rate (policy rate +
        `firm_spread`) / 12."""
        cap = self.capital
        if self._owner_on:  # K* = ceil(cpw x (mean staff + 1)), still 0 at k = 0 (ruling S9)
            staff_sum += k
        target = capital_target(staff_sum, k, cap.capital_per_worker)
        wanted = capital_wanted(self.capital_units(head), int(self._capital_pending[head]),
                                target, cap.investment_band, cap.max_capital_growth)
        if wanted <= 0:
            return 0
        if cap.return_gate:
            gain = expected_unit_return(cap.capital_bonus, cap.capital_per_worker,
                                        float(self.firm_share_last[head]), cap.depreciation)
            if gain <= (self.policy_rate + self.money_config.firm_spread) / 12:
                return 0
        return wanted

    def _investment_step(self) -> None:
        """Step 7b (`capital_enabled`; spec "Investment", "Financing"): capitalist heads with
        staff, in index order, order the units `_wanted_units` gives at their home market:
        coins = min(ceil(units x last price there), `_investment_budget`), no order below one
        unit's price. The coins leave the owner's money (the firm's cash under `firm_books`) and
        wait at the CB as spending at the home node (`_spent`, `_spent_from`), booked in
        `_capital_orders`, not `_spenders` (ruling N15). Heads share no resource here (each budget
        is the head's own, prices are last month's), so the index order is neutral. Draws nothing.

        Used lots first (task 8, ruling S7): every head's wanted units and budget are taken
        before any purchase, the lots are split over them (`_buy_used_lots`), and the market
        order is for the units still wanted, within the budget still left (proceeds a seller
        receives this month do not enlarge its budget until next month). Every lot listed now
        has been on offer this month (`_lots_offered`)."""
        producers = np.fromiter((len(s) for s in self._staff), dtype=np.int64,
                                count=self.config.n_agents)
        if self._owner_on:  # the working owner produces (preflight B1)
            producers = producers + (self.firm_type == CAPITALIST)
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & (producers > 0)).tolist()
        wanted: dict[int, int] = {}
        if heads:
            sums, ks = self._firm_staff_window.sums(self._firm_months())
            for head in heads:
                units = self._wanted_units(head, int(sums[head]), int(ks[head]))
                if units > 0:
                    wanted[head] = units
        budgets = {head: self._investment_budget(head) for head in wanted}
        if self._used_lots and wanted:
            self._buy_used_lots(wanted, budgets)
        self._lots_offered = len(self._used_lots)
        for head, units in wanted.items():
            if units <= 0:
                continue
            node = int(self.home[head])
            price = float(self.last_price[node])
            coins = min(math.ceil(units * price), budgets[head])
            if coins < price:
                continue
            if self._books_firm(head):
                self.firm_cash[head] -= coins
                self._post(self.cash_bank[head], self._cb_bank, coins)
                self._cash_flow("invested", coins)
            else:
                self.money[head] -= coins
                self._post(self.deposit_bank[head], self._cb_bank, coins)
            self._spent[node] += coins
            self._spent_from[node, node] += coins
            orders = self._capital_orders[node]
            orders[head] = orders.get(head, 0) + coins

    def _buy_capital(self, node: int, goods: int, spent: int) -> None:
        """Clearing (step 9) at a market with `goods` units on sale: the capital orders there
        buy `allocate_units` units, counted as bought and pending; their coins are final
        spending like any other (0 units: revenue to the sellers, nothing installed). An order
        that buys no unit is a cost of the firm that placed it: its coins join the firm's wear
        carry (`_wear_milli`), so they are next month's wear, unless the firm has ended since
        (`_orphaned`)."""
        orders = self._capital_orders[node]
        for head, units in allocate_units(goods, spent, orders).items():
            self._invested_coins[head] += orders[head]
            if units:
                self._capital_pending[head] += units
                self._capital_bought += units
                self._pending_cost[head] = self._pending_cost.get(head, 0) + orders[head]
            elif head not in self._orphaned and self.firm_type[head] == CAPITALIST:
                self._wear_milli[head] += 1000 * orders[head]

    def _install_pending(self) -> None:
        """End of step 9: each head's pending units (market and used ones) become a vintage
        installed this month at unit cost floor(1000 x coins / units) milli-coins; they produce
        from next month. The units of a firm that ended since its order (`_orphaned`, even if
        the head has founded a firm again) belong to the former owner: they are listed as its
        lot at once (`_list_lot`, priced as at closure), never installed (controller ruling);
        they are counted in `_orphan_listed_month`, and their coins leave `_invested_coins`, so
        the month's investment is the units installed and the coins behind them."""
        for head, coins in sorted(self._pending_cost.items()):
            units = int(self._capital_pending[head])
            self._capital_pending[head] = 0
            vintage = [units, 1000 * coins // units, self.month]
            if head in self._orphaned or self.firm_type[head] != CAPITALIST:
                self._list_lot(head, [vintage])
                self._orphan_listed_month += units
                self._invested_coins[head] -= coins
                continue
            self._vintages[head].append(vintage)
            self._invested_units[head] += units
        self._pending_cost = {}
        self._orphaned = set()
