"""Firm survival, vacancies, wage search, occupational founding, books, and learning."""

import math
from collections import deque

import numpy as np

from econostockes._economy_constants import POOL_TERMS, _CASH_IN, _CASH_OUT, _DISTRESS_CAUSES
from econostockes.bank import pro_rata_cuts
from econostockes.firm_learning import (
    drift_var,
    kalman_step,
    type_step,
    walk_in_months,
)
from econostockes.money import price_level
from econostockes.policy import income_tax
from econostockes.survival import (
    affordable_staff,
    founding_equity,
    live_vacancies,
    owner_draw,
    posted_wage,
    taylor_unemployment,
    wanted_staff,
)
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, PUBLIC, STATE
from econostockes.window import Trailing


class _SurvivalMixin:
    """Posted wages, vacancies, wage-directed search, firm books, learning, and exits."""

    def _init_survival(self) -> None:
        """Firm survival (survival plan A, task 1). Runs after `_init_capital`; under
        `survival.draws` (`wage_search` or `vacancy_wages`) `_survival_rng` is spawned from the
        economy's generator (which spawning leaves as it was), after `_capital_rng`, and is the
        only source of the survival draws. Otherwise it is None and nothing is drawn."""
        self._survival_rng: np.random.Generator | None = None
        if self.survival.draws:
            self._survival_rng = self.rng.spawn(1)[0]
        n = self.config.n_agents
        # Task 3 (posted wages): a worker paid less than its posted wage is in arrears (until its
        # next search, task 5); a head that paid any wage short this month has `_wage_unpaid`
        # (reset each month, ruling N1).
        self._posted_on = self.survival.posted_wage
        self._arrears = np.zeros(n, dtype=np.bool_)
        self._wage_unpaid = np.zeros(n, dtype=np.bool_)
        # the workers paid short this month (reset each month), for the record: a mover's
        # flag clears at its move, its short final pay still counts
        self._arrears_month = np.zeros(n, dtype=np.bool_)
        # the agents paid a wage this month (reset with the payroll slots): one month's work
        # earns one month's wage, so a new employer does not pay them again this month
        self._paid_month = np.zeros(n, dtype=np.bool_)
        # Task 4 (vacancies): last month's units sold per head (step 1); n*_v and the vacancies
        # posted at step 6c per head (0 for a head that is not a capitalist firm then). Under
        # `wage_search` the node price window (spec amendment R2): per node its `last_price` at
        # each of the last `firing_window` month ends, NaN before it first cleared.
        self._search_on = self.survival.wage_search
        self._sold_last = np.zeros(n, dtype=np.int64)
        self._vacancy_target = np.zeros(n, dtype=np.int64)
        self._vacancies_start = np.zeros(n, dtype=np.int64)
        # step 6c's n_MR at the node's trailing price, exact up to `_mr_cap` (-1: none), reused
        # by F1 this month
        self._mr_wanted = np.zeros(n, dtype=np.int64)
        self._mr_cap = np.full(n, -1, dtype=np.int64)
        # per head, whether F1 withdrew the vacancies it posted at this month's step 6c
        self._vacancy_withdrawn = np.zeros(n, dtype=np.bool_)
        if self._search_on:
            self._node_prices = np.full((self.capital.firing_window, self.graph.n_nodes),
                                        np.nan)
            # and per node the coins spent and units sold there at each of those month ends
            # (0 where it did not clear): p_hat is their ratio over the window
            self._node_spent = np.zeros((self.capital.firing_window, self.graph.n_nodes),
                                        dtype=np.int64)
            self._node_units = np.zeros_like(self._node_spent)
            self._node_price_next = 0  # ring position of the next push
        # Task 5 (search): the reservation wage per agent (NaN until set: at a separation, or
        # at a never-employed agent's first search); whether an agent searches on the job at
        # its first activation this month (step 1d's draw below phi); hires through vacancies
        # per head and the month's job-to-job moves, arrears quits and fallback foundings.
        self._reservation = np.full(n, np.nan)
        self._otj_pending = np.zeros(n, dtype=np.bool_)
        self._hires = np.zeros(n, dtype=np.int64)
        self._job_to_job = 0
        self._arrears_quits = 0
        self._foundings = 0
        # Task 6 (vacancy raises, rigidity, reset): per head, whether last month's vacancies
        # went unfilled and the months in a row without a vacancy (step 1d), the revenue per
        # worker at the last reset (NaN until the first), and this month's raises and cuts.
        self._vacancy_wages_on = self.survival.vacancy_wages
        self._unfilled = np.zeros(n, dtype=np.bool_)
        self._full_months = np.zeros(n, dtype=np.int64)
        self._rpw_at_reset = np.full(n, np.nan)
        self._raises = 0
        self._cuts = 0
        # The outlay window (`firing_window` months; wages + interest and suspense + principal
        # paid this month), pushed at 10b under `vacancy_wages` or `firm_books`, and the
        # buffer computed from it there (ruling S2), with the window mean it came from.
        self._outlays_on = self.survival.vacancy_wages or self.survival.firm_books
        self._outlay_month = np.zeros(n, dtype=np.int64)
        self._buffer = np.zeros(n, dtype=np.int64)
        self._outlays_mean = np.zeros(n, dtype=np.int64)
        if self._outlays_on:
            self._firm_outlay_window = Trailing(self.capital.firing_window, n)
        # Task 7 (Taylor rule on searching unemployment): trailing histories of the searching
        # share (and under "vu" of theta = live vacancies / seekers), step 17; only built when
        # u* is not fixed, so the fixed rule is untouched
        self._u_rule = self.survival.u_star_rule
        self._vu_now = math.nan
        if self._u_rule != "fixed":
            self._u_hist: deque[float] = deque(maxlen=self.survival.u_star_months)
            self._theta_hist: deque[float] = deque(maxlen=self.survival.u_star_months)
        # Task 8 (firm books): per head, this month's owner draws and injections (filled by
        # task 9; reset at month start after step 1, which reads last month's draws), the
        # profit not yet drawn (a stock; task 9) and the founding equity of the current firm,
        # all int64, cleared at closure and kept by an heir (ruling S1). The firm-cash
        # identity: the capitalist firms' cash at the month's start and this month's booked
        # flows into and out of it (`firm_cash_gap`).
        self._draws = np.zeros(n, dtype=np.int64)
        self._undrawn = np.zeros(n, dtype=np.int64)
        self._injected = np.zeros(n, dtype=np.int64)
        self._equity = np.zeros(n, dtype=np.int64)  # the step-4 debt draw can take it below 0
        self._cash_start = 0
        self._cash_flows = dict.fromkeys(_CASH_IN + _CASH_OUT, 0)
        # Task 10: principal written off this month per head and lender ({head: {bank:
        # coins}}, reset at month start), which becomes a claim on the used lot a closing firm
        # lists (`_lot_claims`, recovered from its sale); the head whose closure is paying its
        # staff (no injection then), -1 otherwise.
        self._written_month: dict[int, dict[int, int]] = {}
        self._lot_claims: dict[int, dict[int, int]] = {}
        self._closing = -1
        # Task 11 (profit pool, spec section 6), kept only when the survival config records:
        # this month's E1 spending per node by capitalist heads (dormant included) and by
        # everyone else, classed at spend time, and the month's pool sums (`_pool`, reset at
        # month start, read by step 18).
        k = self.graph.n_nodes
        self._owner_spent = np.zeros(k, dtype=np.int64)
        self._other_spent = np.zeros(k, dtype=np.int64)
        self._pool = dict.fromkeys(POOL_TERMS, 0)
        self._init_types()

    def _init_types(self) -> None:
        """Firm types (survival plan B, task 3; spec layer 3 "Type"). Under `firm_types` or
        `occupational_founding` `_firm_rng` is spawned from the economy's generator (which
        spawning leaves as it was), after every other generator (`_bank_rng`, `_capital_rng`,
        `_survival_rng`), and is the only source of plan B's draws; otherwise it is None and
        nothing is drawn. `_log_theta` (always allocated) is each capitalist head's log type
        under `firm_types` (NaN without a firm): drawn at founding, drifting at 10b, cleared at
        closure, kept by an heir. `_firm_units_window` (under `firm_types`, `firing_window`
        months, pushed at 10b with the revenue window) holds units sold per capitalist head,
        for `_own_price`."""
        sv = self.survival
        n = self.config.n_agents
        self._types_on = sv.firm_types
        self._firm_rng: np.random.Generator | None = None
        if sv.firm_types or sv.occupational_founding:
            self._firm_rng = self.rng.spawn(1)[0]
        self._log_theta = np.full(n, np.nan)
        if self._types_on:
            self._firm_units_window = Trailing(self.capital.firing_window, n)
        self._init_founding()
        self._init_customers()
        self._init_learning()

    def _init_founding(self) -> None:
        """Founding as occupational choice (survival plan B, task 6; spec layer 5, preflight
        S10, S11, N9). Under `occupational_founding` every agent's h_i (`_owner_h`) is drawn
        here, the first draws on `_firm_rng` (N9): exp(ln `outside_h` + `h_dispersion` x a
        normal), lognormal with median `outside_h`; NaN off. `_first_activation` (reset at step
        1d) marks the agents not yet activated this month; the month's statistics published at
        step 6c (Amendment 3): per node the prior expected profit of one producer after the profit
        tax (`_found_profit`, under `occupational_founding`) and the mean posted wage (`_pub_wage`),
        u over the labour force (`_pub_u`, Amendment 4) and last month's welfare per recipient
        (`_pub_b`, from `_welfare_share`); `_occupational_month` counts this month's foundings."""
        sv = self.survival
        n = self.config.n_agents
        k = self.graph.n_nodes
        self._occupational_on = sv.occupational_founding
        self._owner_h = np.full(n, np.nan)
        if self._occupational_on:
            self._owner_h = np.exp(math.log(sv.outside_h)
                                   + sv.h_dispersion * self._firm_rng.standard_normal(n))
        self._first_activation = np.ones(n, dtype=np.bool_)
        self._found_profit = np.full(k, np.nan)
        self._pub_wage = np.full(k, np.nan)
        self._pub_u = math.nan
        self._pub_b = 0
        self._welfare_share = 0  # the share each recipient got at the last welfare step
        self._occupational_month = 0

    def _init_customers(self) -> None:
        """Customer capital (survival plan B, task 5; spec layer 4). Under `customer_capital`
        (which needs `firm_types`): `_customer_stock` Z per head (float, 0 without a firm, lost
        at closure, kept by an heir), `_cap_units` the capitalist units each head sold this
        month (reset at month start), and last month's node means `_g_bar` (units sold per
        selling capitalist firm) and `_z_bar` (their mean post-update Z), both read at this
        month's clearing (preflight S13); `_walk_in` is b, computed once. Off, never read."""
        sv = self.survival
        n = self.config.n_agents
        k = self.graph.n_nodes
        self._customer_on = sv.customer_capital
        self._customer_stock = np.zeros(n)
        self._cap_units = np.zeros(n, dtype=np.int64)
        self._g_bar = np.zeros(k)
        self._z_bar = np.zeros(k)
        self._walk_in = (walk_in_months(sv.customer_decay, sv.appeal_elasticity, sv.entrant_appeal)
                         if self._customer_on else math.nan)

    def _init_learning(self) -> None:
        """The owners' learning (survival plan B, task 4; spec layer 3 "Belief", Amendment 2).
        Per head, always allocated: `_belief_mean` and `_belief_var` (the owner's belief about
        its firm's real value added per producer, NaN without a firm under `learning_exit`),
        `_prior_var` (the prior variance at founding) and `_drift_var` (its monthly drift
        variance, `drift_var(prior sd, type_rho)`), `_resid_sq_sum` and `_resid_n` (the sum of
        producers x one-step residual^2 over its observations, and their count), `_obs_month`
        (this month's observation, NaN without one). Fixed at 10b for next month: `_r0` (the
        cross-firm observation variance, NaN with fewer than two observers) and the prior means
        `_prior_near` (per node, young firms at the node and its neighbours), `_prior_young`,
        `_prior_all` (NaN when none)."""
        n = self.config.n_agents
        self._learning_on = self.survival.learning_exit
        self._belief_mean = np.full(n, np.nan)
        self._belief_var = np.full(n, np.nan)
        self._prior_var = np.full(n, np.nan)
        self._drift_var = np.full(n, np.nan)
        self._resid_sq_sum = np.zeros(n)
        self._resid_n = np.zeros(n, dtype=np.int64)
        self._obs_month = np.full(n, np.nan)
        self._r0 = math.nan
        self._prior_near = np.full(self.graph.n_nodes, np.nan)
        self._prior_young = math.nan
        self._prior_all = math.nan
        self._learning_month = 0
        # `_learning_deflator`'s last level and the month's prices and units it came from (their
        # bytes), so a level asked for by every firm is worked out once while they stand
        self._deflator_seen: tuple[bytes, bytes] | None = None
        self._deflator_level = math.nan

    def _push_node_prices(self) -> None:
        """Step 10b (`wage_search`): push each node's `last_price` (NaN where it has never
        cleared) and this month's spending and units sold there (0 where it did not clear) into
        the node windows, dropping the row `firing_window` months old."""
        row = self._node_price_next
        self._node_prices[row] = np.where(self._price_known, self.last_price, np.nan)
        self._node_spent[row] = self._month_spent
        self._node_units[row] = self._month_goods_sold
        self._node_price_next = (self._node_price_next + 1) % len(self._node_prices)

    def _price_estimate(self, head: int) -> float | None:
        """p_hat (spec amendment R2): the revenue per unit sold at `head`'s home node over the
        last `firing_window` month ends, window spending / window units (a thin month weighs by
        its units, not as much as a full one), the same for every firm at the node, young or
        old, and for a founder. Where no unit sold in the window, the mean `last_price` over it
        (months before the node first cleared left out); None (the n_MR test skipped, Review
        Focus 1) where the node has never cleared."""
        return self._node_price_estimate(int(self.home[head]))

    def _node_price_estimate(self, node: int) -> float | None:
        """`_price_estimate` at `node`."""
        units = sum(self._node_units[:, node].tolist())  # whole numbers, a short window
        if units:
            return sum(self._node_spent[:, node].tolist()) / units
        prices = self._node_prices[:, node]
        known = prices[~np.isnan(prices)]
        return float(known.mean()) if len(known) else None

    def _affordable_staff(self, head: int, credit_money: int, paid: int,
                          wage: int | None = None) -> int:
        """The one affordability rule of step 6c and F1 (survival task 4, controller ruling on
        the task 4 review; spec amendment R4), `survival.affordable_staff`: the largest n with
        credit_money >= D(n) and credit_money - D(n) + R(n) >= n w, w the posted wage, D(n) =
        w max(n - paid, 0) the wages of the n kept still due this month, `paid` the staff
        already paid (0 at step 6c), and R(n) = p_hat x q(n) the revenue the n kept will earn
        (`_price_estimate`, `survival.firm_units` with the head's capital; 0 where the node has
        never cleared). 0 when credit_money < 0. `wage` replaces the posted wage (a raise tried
        at step 6, task 6). Under `firm_types` R(n) = a_hat x p_hat x q(n) (`_rel_price`, plan B
        task 3)."""
        cap = self.capital
        w = self._posted(head) if wage is None else wage
        units = self.capital_units(head) if self._capital_on else 0
        return affordable_staff(credit_money, paid, w, self._price_estimate(head), units,
                                cap.capital_per_worker, cap.capital_bonus,
                                self.system.scale_exponent, self._owner_units(head),
                                self._rel_price(head))

    def _staff_wanted_at(self, head: int, n_cash: int, wage: int | None = None) -> int:
        """`survival.wanted_staff` for `head`: min(n_MR, n_cash) at p_hat (`_price_estimate`),
        its posted wage (or `wage`) and installed capital (0 without capital), against last
        month's units sold at its node (`_month_goods_sold`) of which its own (`_sold_last`; 0
        for a firm founded this month, whose head's last month's sales were another firm's).
        Under `firm_types` the firm's units weigh a_hat q (`_rel_price`, plan B task 3; 1 for a
        firm founded this month)."""
        cap = self.capital
        units = self.capital_units(head) if self._capital_on else 0
        w = self._posted(head) if wage is None else wage
        own = 0 if self._founded_month[head] == self.month else int(self._sold_last[head])
        return wanted_staff(self._price_estimate(head),
                            int(self._month_goods_sold[int(self.home[head])]), own, w, n_cash,
                            units, cap.capital_per_worker, cap.capital_bonus,
                            self.system.scale_exponent, self._owner_units(head),
                            self._rel_price(head))

    def _firing_target(self, head: int, affordable: int) -> int:
        """F1's n* = min(n_MR, `affordable`). It reuses step 6c's scan (`_mr_wanted`, exact up
        to `_mr_cap`), which reads only month-start data; it scans afresh for a firm founded
        this month or past the cached cap."""
        if self._founded_month[head] != self.month and self._mr_cap[head] >= affordable:
            return min(int(self._mr_wanted[head]), affordable)
        return self._staff_wanted_at(head, affordable)

    def _vacancy_step(self) -> None:
        """Step 6c (`wage_search`): each capitalist head, staffed or dormant, in index order (each
        reads only its own cash, staff and month-start data) fixes n*_v = min(n_MR at p_hat, the
        affordable staff of `_affordable_staff` with its credit money now and no one paid yet)
        and posts `_vacancies_start` = max(n*_v - staff, 0); the same rule F1 fires by (spec
        amendment R2: no min with last month's revenue). Under `firm_books` a head with staff
        above n*_v lays the rest off at once (`_lay_off`, amendment R5; its only draw). Every
        other head posts none. It keeps the n_MR scan, exact up to max(affordable, staff), for
        F1. Otherwise draws nothing.
        (A head whose firm closes and is founded again later in the month keeps this
        `_vacancies_start` in the record; `_vacancies` gives the new firm none.) Under
        `public_finance` the public employers then post theirs (`_public_vacancy_step`).
        Under `learning_exit` the month's statistics are then published (`_publish_stats`)."""
        self._vacancy_target[:] = 0
        self._vacancies_start[:] = 0
        self._vacancy_withdrawn[:] = False
        self._mr_cap[:] = -1
        layoffs: list[tuple[int, int]] = []
        # A solo head's index is the same for every solo head at its node: it reads the posted
        # wages of the staffed firms and the seekers around the node, which this loop leaves
        # as they are (it writes solo heads' indices only, and a head is no seeker). So it is
        # worked out once per node, not once per head.
        solo_index: dict[int, float] = {}
        for head in np.flatnonzero(self.firm_type == CAPITALIST).tolist():
            if self._solo(head):
                # review I1: a solo firm posts the founder's cap, the local mean posted wage
                # (R3); its hire then sets the wage (`_vacancy_hire`); under
                # `occupational_founding` the going asking wage, again each month (S10,
                # Amendment 3)
                node = int(self.home[head])
                if node not in solo_index:
                    solo_index[node] = (self._solo_founder_wage(head)[0]
                                        if self._occupational_on
                                        else self._founding_wage(head, math.nan)[0])
                self.wage_index[head] = solo_index[node]
            affordable = self._affordable_staff(head, self._credit_money(head), 0)
            n = len(self._staff[head])
            cap = max(affordable, n)
            self._mr_wanted[head] = self._staff_wanted_at(head, cap)
            self._mr_cap[head] = cap
            target = min(int(self._mr_wanted[head]), affordable)
            self._vacancy_target[head] = target
            self._vacancies_start[head] = max(target - n, 0)
            if self._books_on and n > target:
                layoffs.append((head, n - target))
        for head, u in layoffs:
            self._lay_off(head, u)
        if self._pf_on:
            self._public_vacancy_step()
        if self._learning_on:
            self._publish_stats()
        if self._pf_on:
            self._publish_assist()

    def _lay_off(self, head: int, u: int) -> None:
        """Step 6c under `firm_books` (spec amendment R5): the layoff the firm has just decided
        takes effect at once, before the month's work, so it owes no final pay for a month not
        worked (no one has been paid yet this month, so who goes never decides whether a final
        pay is owed). `u` of its staff go, chosen uniformly as F1 chooses (economy generator),
        each as by `_fire` (reservation wage its posted wage; a firm left without staff goes
        dormant)."""
        staff = self._staff[head]
        chosen = [staff[i] for i in self.rng.choice(len(staff), size=u, replace=False)]
        for worker in chosen:
            self._fire(head, worker, "layoff")

    def _vacancies(self, head: int) -> int:
        """`head`'s live vacancies: n*_v less its current staff, at least 0; none for a firm
        founded this month or a head that is not a capitalist firm now. A public employer's
        (task 3): its 6c target (`_public_target`, the manager counted as one of its
        positions) less the manager and its staff, at least 0. The rule is
        `survival.live_vacancies`."""
        return live_vacancies(int(self.firm_type[head]), int(self._vacancy_target[head]),
                              len(self._staff[head]),
                              bool(self._founded_month[head] == self.month))

    def _survival_month_start(self) -> None:
        """Step 1d (`wage_search`): each unemployed seeker's reservation wage (no employer, no
        firm; NaN stays NaN) decays by `reservation_decay`; one `_survival_rng.random(N)`
        decides who searches on the job at its first activation this month (below
        `otj_search`); the month's hire counters reset. Under `vacancy_wages` last month's
        unfilled flags and months without a vacancy are set first (`_vacancy_history`)."""
        if self._vacancy_wages_on:
            self._vacancy_history()
        seekers = (self.employer < 0) & (self.firm_type == NO_FIRM)
        self._reservation[seekers] *= 1.0 - self.survival.reservation_decay
        n = self.config.n_agents
        self._otj_pending = self._survival_rng.random(n) < self.survival.otj_search
        self._hires[:] = 0
        self._public_hires = 0
        self._job_to_job = 0
        self._arrears_quits = 0
        self._foundings = 0
        if self._occupational_on:
            self._first_activation[:] = True  # preflight S11
            self._occupational_month = 0

    def _last_wage(self, employer: int) -> float:
        """A leaving worker's reservation wage: its employer's posted wage (a state firm's: the
        state wage; a co-op's: last month's income per member). A last wage of 0 (a new co-op's
        share) is no wage history: NaN, so the first search uses the fallback chain
        (`_local_mean_wage`)."""
        kind = self.firm_type[employer]
        if kind == CAPITALIST:
            wage = float(self._posted(employer))
        elif kind == PUBLIC:
            wage = float(self._public_wage)
        elif kind == STATE:
            wage = float(self._state_wage)
        else:
            wage = float(self._coop_last_share[employer])
        return wage if wage > 0 else math.nan

    def _local_mean_wage(self, nodes: list[int]) -> float:
        """The staff-weighted mean posted wage at `nodes`, else the economy's (`_mean_posted`),
        else <w> (`_two_avg_wage / 2`; ruling S5)."""
        w = self._mean_posted(nodes)
        if w is None:
            w = self._mean_posted()
        return self._two_avg_wage / 2 if w is None else w

    def _search_rule(self, a: int) -> None:
        """H1 under `wage_search` (spec "Search", 5b-c). A seeker is an unemployed agent with no
        firm (a dormant head, or any firm's head, does not search), or a worker of a
        capitalist firm or a public employer (public finance task 3: no final pay from it) at
        its first activation this month if step 1d's draw was below phi, or
        in arrears (with certainty; the flag clears at this search). It samples live vacancies
        (`_best_offer`, never its own employer's). The unemployed take the best at or above
        their reservation wage (a never-employed agent's is first set to the mean posted wage
        at its node, `_local_mean_wage`), else fall back to H1's draw (`_search_fallback`). A
        worker moves for a posted wage above its own (at or above it in arrears): final pay,
        then it leaves as by `_fire` (a firm left without staff goes dormant) and is hired."""
        otj = bool(self._otj_pending[a])
        self._otj_pending[a] = False  # its first activation this month
        employer = int(self.employer[a])
        if employer >= 0:
            public = self.firm_type[employer] == PUBLIC
            if self.firm_type[employer] != CAPITALIST and not public:
                return  # co-op and state workers do not search on the job
            arrears = bool(self._arrears[a])
            if not (otj or arrears):
                return
            best = self._best_offer(a, employer)
            if best is not None:
                offer, own = self._posted(best), self._posted(employer)
                if offer > own or (arrears and offer >= own):
                    if self.config.monthly_payroll and not public:
                        # a public employee leaving mid-month is not paid by the public
                        # employer this month (preflight N22)
                        self._final_pay(employer, a)
                    self._fire(employer, a, "move")
                    self._vacancy_hire(best, a, move=True)
                    self._job_to_job += 1
                    self._arrears_quits += arrears
            # cleared after the move: a short final pay from the job left does not send the
            # worker searching again
            self._arrears[a] = False
            return
        if self.firm_type[a] != NO_FIRM or self._firm_owner[a]:
            return
        self._arrears[a] = False
        r = float(self._reservation[a])
        if math.isnan(r):  # never employed (Review Focus 4)
            r = self._local_mean_wage([int(self.home[a])])
            self._reservation[a] = r
        best = self._best_offer(a, -1)
        if best is not None and self._posted(best) >= r:
            self._vacancy_hire(best, a)
            return
        self._search_fallback(a, r)

    def _best_offer(self, a: int, exclude: int) -> int | None:
        """The head of the best of `search_sample` (beta) tickets a samples: one ticket per live
        vacancy (`_vacancies`) of a capitalist firm or a public employer (task 3, at the
        public wage) at a's node (weight q) or a neighbour
        (weight p), `exclude` (a's employer) left out. With more than beta tickets each is
        drawn without replacement by one `_survival_rng.integers` on the integer cumulative
        weights, and the best is the highest posted wage, ties to the first drawn. With at most
        beta all are taken without a draw, and a tie for the highest wage between firms is
        broken by one `_survival_rng.integers` over the tied tickets (ruling S11). None with no
        ticket."""
        per_node = self._hire_weight[self.home[a]]
        hiring = self.firm_type == CAPITALIST
        if self._pf_on:
            hiring = hiring | (self.firm_type == PUBLIC)
        heads = np.flatnonzero(hiring & (self._vacancy_target > 0) & (per_node[self.home] > 0))
        tickets = []
        # each head's `_vacancies`, on values read in one pass (the same rule, `live_vacancies`)
        month, staff = self.month, self._staff
        for h, kind, target, founded in zip(heads.tolist(), self.firm_type[heads].tolist(),
                                            self._vacancy_target[heads].tolist(),
                                            self._founded_month[heads].tolist()):
            if h != exclude and h != a:
                tickets.extend([h] * live_vacancies(kind, target, len(staff[h]),
                                                    founded == month))
        if not tickets:
            return None
        beta = self.survival.search_sample
        if len(tickets) <= beta:
            wages = [self._posted(h) for h in tickets]
            top = max(wages)
            tied = [h for h, w in zip(tickets, wages) if w == top]
            if len(set(tied)) > 1:
                return tied[int(self._survival_rng.integers(len(tied)))]
            return tied[0]
        weights = per_node[self.home[np.array(tickets)]].astype(np.int64)
        drawn = []
        for _ in range(beta):
            cum = weights.cumsum()
            j = int(cum.searchsorted(self._survival_rng.integers(int(cum[-1])), side="right"))
            drawn.append(tickets[j])
            weights[j] = 0
        return max(drawn, key=self._posted)  # the first drawn of the highest wage

    def _vacancy_hire(self, head: int, worker: int, move: bool = False) -> None:
        """A hire through a vacancy; a first hire into a dormant firm gets a payroll slot drawn from
        `_survival_rng` (ruling S6). A solo firm's first hire is such a hire too, so under
        `working_owner` or `occupational_founding` every solo firm that hires draws its slot from
        `_survival_rng`, not `_firm_rng` (final-review minor 4: S6's slot rule covers it; off, there
        are no solo firms and nothing changes). A solo firm's hire (`_solo`; review I1) sets its
        posted wage by R3 as at founding (`_founding_wage`: the hire's reservation wage rounded up,
        capped at the local mean) unless it is a job-to-job move (which keeps the offered wage),
        and indexation resumes from the price index now; under `occupational_founding` the hire is
        paid the posted wage, the going asking wage (task 6, S10)."""
        if self._solo(head):
            if not self._occupational_on and not move:
                self.wage_index[head] = self._founding_wage(
                    head, float(self._reservation[worker]))[0]
            self._price_at_reset[head] = self.price_index
        if (not self._staff[head] and self.config.monthly_payroll
                and self.firm_type[head] != PUBLIC):  # the treasury pays at step 16 (task 3)
            self._assign_founding_slot(head, self._survival_rng)
        self._hire(head, worker)
        if self.firm_type[head] == PUBLIC:
            self._public_hires += 1  # in `PublicRecord`, not the private record (N14)
        else:
            self._hires[head] += 1

    def _founding_wage(self, c: int, reservation: float) -> tuple[float, int]:
        """The wage index and posted wage w_f of a firm c founds to hire a seeker with
        `reservation` (spec amendment R3): what that first hire asks, its reservation wage
        rounded up to a whole coin, at most the staff-weighted mean posted wage at c's node and
        neighbours (`_local_mean_wage`, rounded as a posted wage, `posted_wage`); at least 1.
        Founding always comes with this hire (`_search_fallback`), so a founder never posts
        before it knows what its first worker asks. index = w_f / `average_wage`."""
        mean = self._local_mean_wage(self._destinations[int(self.home[c])].tolist())
        wage = posted_wage(mean / self.config.average_wage, self.config.average_wage)
        if not math.isnan(reservation):
            wage = max(min(wage, math.ceil(reservation)), 1)
        # the stored index reproduces the posted wage w_f, not the unrounded mean
        return wage / self.config.average_wage, wage

    def _solo_rehire_index(self, head: int) -> None:
        """H1 without search: a solo firm hires at the wage index a firm founded now would
        start at (`_firm_founded`'s rule: 1, or the mean index), indexed from now (review I1)."""
        index = 1.0
        if self.money_config.new_firm_wage_index == "mean":
            index = self._mean_index()
        self.wage_index[head] = index
        self._price_at_reset[head] = self.price_index

    def _may_found(self, c: int, wage: int, reservation: float) -> bool:
        """c founds at posted wage `wage` (w_f) for a seeker with `reservation`: c's own money
        net of household debt is above w_f (one month's payroll; ruling S7, the condition Task 8
        keeps), a first hire pays (`survival.wanted_staff` at m = 1 at p_hat, `_price_estimate`,
        with no units of its own last month and no capital; spec amendment R2; skipped where
        the node has never cleared, Review Focus 1), and w_f >= the seeker's reservation
        wage."""
        if self._owner_net_money(c) <= wage:
            return False
        cap = self.capital
        price = self._price_estimate(c)
        node_units = int(self._month_goods_sold[int(self.home[c])])
        # a new firm: no units of its own last month and no capital
        # under `working_owner` the owner's unit is inframarginal: q(2) against q(1) (S9)
        if wanted_staff(price, node_units, 0, wage, 1, 0, cap.capital_per_worker,
                        cap.capital_bonus, self.system.scale_exponent,
                        int(self._owner_on)) < 1:
            return False
        return wage >= reservation

    def _search_fallback(self, a: int, reservation: float) -> None:
        """An unemployed seeker with no acceptable vacancy: H1's draw as today (economy
        generator, weights m_c x node weight) over the agents with no employer, capitalist
        heads (staffed or dormant) excluded. A drawn co-op or state head keeps today's rule (a
        deviation from the spec's "no firm", preflight N8: co-ops gain members only here). A
        drawn c with no firm founds if `_may_found` passes (a type draw as today); a capitalist
        firm's index is w_f / `average_wage` and its payroll slot comes from the economy
        generator, as in H1. c hires a. Under `occupational_founding` (plan B task 6) the draw
        never founds: only a drawn co-op or state head hires."""
        per_node = self._hire_weight[self.home[a]]
        capital = (self.money if self.system.all_capitalist and not self._books_on
                   else self.money + self.firm_cash)
        # a public manager is never drawn (public finance task 3)
        free = (self.employer < 0) & (self.firm_type != CAPITALIST) & (self.firm_type != PUBLIC)
        weights = np.where(free, capital * per_node[self.home], 0).cumsum()
        total = int(weights[-1])
        if total == 0:
            return
        c = int(weights.searchsorted(self.rng.integers(total), side="right"))
        if c == a:
            return
        if self.firm_type[c] == COOPERATIVE:
            if self._coop_admits(c):
                self._hire(c, a)
            return
        if self.firm_type[c] == STATE:
            if self._state_may_hire(c):
                self._hire(c, a)
            return
        if self._occupational_on:
            return  # task 6: H1's founding draw is retired (co-op and state foundings too, N17)
        index, wage = self._founding_wage(c, reservation)
        if not self._may_found(c, wage, reservation):
            return
        firm_type = self._founding_type()
        if firm_type == STATE:
            self._found_state_firm(a)
            if self.employer[a] >= 0:
                self._foundings += 1
            return
        self._foundings += 1
        self.firm_type[c] = firm_type
        self._end_ui(c)
        self._firm_founded(c)
        if firm_type == CAPITALIST:
            self.wage_index[c] = index
            self._index_at_found[c] = index
            if self._books_on:
                self._found_equity(c, wage)  # firm books: equity at w_f (task 8)
            if self.config.monthly_payroll:
                self._assign_founding_slot(c)
        self._hire(c, a)

    def _publish_stats(self) -> None:
        """Step 6c, after the wage changes and the layoffs (`learning_exit`; preflight S11,
        Amendment 3): the month's statistics both the founding and the exit test read. Per
        node the mean posted wage at the node (`_local_mean_wage`; under `public_finance`
        `_local_mean_wage_all`, the posted wages of both kinds of employer, public employees
        included at `_public_wage`, preflight S5) and, under
        `occupational_founding`, the prior expected profit of a solo founder there, the
        pre-tax prior mean it gets (`_prior_mean`, as `_set_prior`) x P (`_founding_level`)
        less the profit tax on it (`_after_profit_tax`, Amendment 4); u over the labour force
        (`_labour_force_u`, Amendment 4); b, last month's welfare per recipient
        (`_welfare_share`) when welfare goes to the unemployed, else 0 (an owner keeps it).
        O(N) a month."""
        for node in range(self.graph.n_nodes):
            self._pub_wage[node] = (self._local_mean_wage_all([node]) if self._pf_on
                                    else self._local_mean_wage([node]))
            if self._occupational_on:
                self._found_profit[node] = self._after_profit_tax(
                    self._prior_mean(node) * self._founding_level(node))
        self._pub_u = self._labour_force_u()
        self._pub_b = self._welfare_share if self.policy.welfare_target == "unemployed" else 0

    def _local_mean_wage_all(self, nodes: list[int]) -> float:
        """w-bar at `nodes` under `public_finance` (public finance task 5, preflight S5): the
        staff-weighted mean posted wage of both kinds of employer there, read as the posted
        wages of the staffed capitalist firms (their staff at `_posted`, as `_mean_posted`)
        and of the public employers (their staff, managers included, at `_public_wage`). A
        node with public staff only has the public wage; with neither the fallback is
        `_local_mean_wage`'s (the economy's private mean, else <w>). Only the outside option
        reads it: `_local_mean_wage` and `_mean_posted` stay private, since they feed the
        private wage rules, the founders' wage cap and the public wage itself."""
        mask = (self.firm_type == CAPITALIST) & self._firm_owner & np.isin(self.home, nodes)
        heads = np.flatnonzero(mask).tolist()
        total = sum(len(self._staff[h]) * self._posted(int(h)) for h in heads)
        count = sum(len(self._staff[h]) for h in heads)
        for node in nodes:
            head = int(self._public_head[node])
            if head >= 0:
                staff = len(self._staff[head]) + 1
                total += staff * int(self._public_wage)
                count += staff
        return total / count if count else self._local_mean_wage(nodes)

    def _after_profit_tax(self, profit: float) -> float:
        """An expected monthly profit of `profit` coins less the profit tax on it when positive
        (Amendment 4): the economy's profit tax is `income_tax` on the month's profit
        (`_profit_tax`), so the same bands (`_after_tax`); a loss is not taxed."""
        return self._after_tax(profit)

    def _after_tax(self, amount: float) -> float:
        """A wage of `amount` coins net of the income tax it bears (`policy.income_tax`; on a
        fractional mean the same bands without the floor)."""
        policy = self.policy
        if not policy.income_tax_on or amount <= 0:
            return float(amount)
        if float(amount).is_integer():
            return float(amount - income_tax(int(amount), policy))
        t = policy.income_tax_threshold
        if t is None:
            return amount - policy.income_tax_rate * amount
        return amount - (policy.income_tax_rate * min(amount, t)
                         + policy.income_tax_high_rate * max(amount - t, 0))

    def _jobless_income(self, node: int) -> float:
        """Not owning, without a job (Amendment 3): w (1 - u) + u x b, w the published mean
        posted wage at `node` net of tax, u and b published at 6c."""
        u = self._pub_u
        return self._after_tax(float(self._pub_wage[node])) * (1 - u) + u * self._pub_b

    def _jobless_income_own(self, a: int) -> float:
        """Not owning, without a job, under `public_finance` (public finance task 5): w (1 - u)
        + u x E, w and u as in `_jobless_income`, E a's own entitlement read live (preflight
        N11): its UI (`_ui_amount`) net of the tax it bears (`_after_tax`, N2) while
        `_ui_left` > 0; else the assistance level `_pub_assist` (untaxed) if its gross money
        passes the asset test (< `assist_asset_test` x the level, N10); else 0."""
        u = self._pub_u
        level = int(self._pub_assist)
        if self._ui_left[a] > 0:
            entitled = self._after_tax(float(self._ui_amount[a]))
        elif self.money[a] < self.policy.assist_asset_test * level:
            entitled = float(level)
        else:
            entitled = 0.0
        return self._after_tax(float(self._pub_wage[int(self.home[a])])) * (1 - u) + u * entitled

    def _closing_income(self, head: int, liquidation: int | None = None) -> float:
        """Not owning, for an owner deciding to close (public finance task 5): pooled, its
        node's `_jobless_income`. Under `public_finance` w (1 - u) + u x A, w and u as in
        `_jobless_income`, A the assistance level `_pub_assist` if its gross money after
        closing (money + max(L, 0), L `_book_liquidation` unless given) would pass the asset
        test (< `assist_asset_test` x the level, preflight N10), else 0. Never UI: an owner
        closing its own firm is not eligible."""
        node = int(self.home[head])
        if not self._pf_on:
            return self._jobless_income(node)
        if liquidation is None:
            liquidation = self._book_liquidation(head)
        level = int(self._pub_assist)
        after = int(self.money[head]) + max(int(liquidation), 0)
        entitled = level if after < self.policy.assist_asset_test * level else 0
        u = self._pub_u
        return self._after_tax(float(self._pub_wage[node])) * (1 - u) + u * entitled

    def _owning_value(self, profit: float, h: float, node: int) -> float:
        """Owning (Amendment 3): expected monthly profit + h x w (1 - u), w and u as in
        `_jobless_income`."""
        return profit + h * self._after_tax(float(self._pub_wage[node])) * (1 - self._pub_u)

    def _founding_level(self, node: int) -> float:
        """P for the founding test: `_learning_deflator`, as in the exit test; before any price
        level one real unit is worth its own price (`_node_price_scale` is then 1), p_hat at
        `node` or <w> / 2 before the node clears (preflight N18: no special case)."""
        p = self._learning_deflator()
        if not math.isnan(p) and p > 0:
            return p
        p_hat = self._node_price_estimate(node)
        return self._two_avg_wage / 2 if p_hat is None else p_hat

    def _solo_founder_wage(self, a: int) -> tuple[float, int]:
        """The wage index and posted wage of a solo firm a founds (preflight S10, Review Focus
        5): min(the local mean posted wage at a's node and neighbours, rounded as a posted
        wage, `_founding_wage`; ceil(the median reservation wage of the searching seekers
        there)), at least 1. Seekers are the unemployed agents with no firm at those nodes now,
        a itself and NaN reservations left out; an even count takes the lower middle value.
        With no seeker the local mean. index = wage / `average_wage`."""
        mean_index, mean_wage = self._founding_wage(a, math.nan)
        seekers = ((self.employer < 0) & (self.firm_type == NO_FIRM)
                   & self._reachable[int(self.home[a]), self.home]
                   & ~np.isnan(self._reservation))
        seekers[a] = False
        asks = np.sort(self._reservation[seekers])
        if len(asks) == 0:
            return mean_index, mean_wage
        wage = max(min(mean_wage, math.ceil(float(asks[(len(asks) - 1) // 2]))), 1)
        return wage / self.config.average_wage, wage

    def _outside_income(self, a: int) -> float:
        """Not owning (spec layer 5, Amendment 3): its posted wage if a capitalist firm employs
        it, its last wage if a co-op or state worker (`_last_wage`, 0 without one), both net of
        tax (`_after_tax`; a public employee's is `_public_wage`); else `_jobless_income` at
        its node, under `public_finance` its own `_jobless_income_own`."""
        employer = int(self.employer[a])
        if employer >= 0:
            if self.firm_type[employer] == CAPITALIST:
                return self._after_tax(self._posted(employer))
            wage = self._last_wage(employer)
            return 0.0 if math.isnan(wage) else self._after_tax(wage)
        if self._pf_on:
            return self._jobless_income_own(a)
        return self._jobless_income(int(self.home[a]))

    def _considers_founding(self, a: int) -> bool:
        """Whether a, heading no firm (employed or not, any employer), founds a capitalist firm
        (spec layer 5, Amendments 2 and 3): its money net of household debt > one month's
        payroll at the firm's posted wage w_f (`_solo_founder_wage`), and owning
        (`_owning_value` of the prior expected profit of one producer at its node,
        `_found_profit`, at its h_i) > not owning (`_outside_income`) + r x its stake
        (`founding_equity` at w_f of its net money with the final pay it is still owed,
        `_final_pay_owed`, as `_occupational_found` moves it after that pay; final-review
        minor 6), r its deposit bank's deposit rate / 12."""
        if not self._occupational_on or self.firm_type[a] != NO_FIRM:
            return False
        wage = self._solo_founder_wage(a)[1]
        net = self._owner_net_money(a)
        if net <= wage:
            return False
        node = int(self.home[a])
        stake = founding_equity(net + self._final_pay_owed(a), wage, self.survival.equity_months)
        rate = self.banks[int(self.deposit_bank[a])].deposit_rate / 12
        own = self._owning_value(float(self._found_profit[node]), float(self._owner_h[a]), node)
        return own > self._outside_income(a) + rate * stake

    def _final_pay_owed(self, a: int) -> int:
        """The final pay an employee `a` would get on quitting this month (`_final_pay` under
        posted wages): its capitalist employer's posted wage less the wage tax, if not yet paid
        this month; else 0. What the employer can pay is not checked (a shortfall would leave
        a in arrears)."""
        employer = int(self.employer[a])
        if (employer < 0 or self.firm_type[employer] != CAPITALIST
                or not self.config.monthly_payroll or not self._posted_on
                or a in self._payroll_paid.get(employer, ())):
            return 0
        w = self._posted(employer)
        return w - (income_tax(w, self.policy) if self.policy.income_tax_on else 0)

    def _occupational_found(self, a: int) -> None:
        """a founds a solo capitalist firm (preflight S11). Its posted wage is read first
        (`_solo_founder_wage`); an employed founder then quits: a capitalist employer's final
        pay (as a move), then it leaves by `_fire` (its employer may become solo). Then the
        firm type, `_firm_founded` (theta from `_firm_rng`, the prior), the wage index, the
        equity at that wage (`_found_equity`), Z = 0; no payroll slot, no hire."""
        index, wage = self._solo_founder_wage(a)
        employer = int(self.employer[a])
        if employer >= 0:
            if self.firm_type[employer] == CAPITALIST and self.config.monthly_payroll:
                self._final_pay(employer, a)
            self._fire(employer, a, "founder")
        self._arrears[a] = False
        self._otj_pending[a] = False
        self._end_ui(a)
        self.firm_type[a] = CAPITALIST
        self._firm_founded(a)
        self.wage_index[a] = index
        self._index_at_found[a] = index
        self._found_equity(a, wage)
        self._customer_stock[a] = 0.0
        self._occupational_month += 1

    def _final_pay(self, a: int, worker: int) -> None:
        """Monthly payroll: a capitalist firing a worker it has not paid this month pays that
        worker's wage now, by W1's draw and shortfall rule (under `posted_wage` by `_pay_posted`:
        its posted wage, line first, then what is held, no draw), before or after its payday (a
        worker hired after payday and fired in the same month is paid too). (A state firm fires only
        at its slot, after paying everyone, so it never needs this.)"""
        paid = self._payroll_paid.setdefault(a, set())
        if worker in paid:
            return
        if self._posted_on:
            self._pay_posted(a, [worker])
            return
        paid.add(worker)
        self._pay_one(a, worker, *self._wage_draw_terms(a))

    def _wage_payment_rule(self, a: int) -> None:
        """W1 at an activation of a. Under `monthly_payroll` it does nothing (W1 runs at the
        payroll slot, `_run_payroll`)."""
        if self.config.monthly_payroll:
            return
        if self.firm_type[a] in (COOPERATIVE, PUBLIC):
            return  # co-op members share the surplus; the treasury pays public staff (step 16)
        if self.firm_type[a] == STATE:
            self._state_wages_rule(a)
            return
        self._pay_staff(a)

    def _pay_staff(self, a: int) -> None:
        """W1: a pays each employee a uniform wage in [w_a, w_b], or in [0, m_a] if short.

        Under `monthly_payroll` a worker a has already paid this month is skipped (paid once
        a month)."""
        paid = self._payroll_paid.setdefault(a, set()) if self.config.monthly_payroll else None
        if self._posted_on:  # a non-default survival config needs monthly payroll
            self._pay_posted(a, [w for w in self._staff[a] if w not in paid])
            return
        terms = self._wage_draw_terms(a)
        for worker in self._staff[a]:
            if paid is not None:
                if worker in paid:
                    continue
                paid.add(worker)
            self._pay_one(a, worker, *terms)

    def _posted(self, head: int) -> int:
        """The head's posted wage: round(wage index x `average_wage`), at least 1 (survival
        task 3; `survival.posted_wage`). The index is kept as a float; only the wage rounds.
        A public employer posts the public wage (public finance task 3)."""
        if self._pf_on and self.firm_type[head] == PUBLIC:
            return self._public_wage
        return posted_wage(float(self.wage_index[head]), self.config.average_wage)

    def _owner_net_money(self, head: int) -> int:
        """The owner's own money net of household debt (ruling N4; debt only under household
        credit): founding's cash condition and, without firm books, the funds of task 6's
        distress cut."""
        net = int(self.money[head])
        if self._hh_credit_on:
            net -= self._household_debt(head)
        return net

    def _firm_funds(self, head: int) -> int:
        """What a capitalist firm pays wages from: the owner's money, gross of household debt
        (ruling N4); under `firm_books` its firm cash (task 8)."""
        if self._books_firm(head):
            return int(self.firm_cash[head])
        return int(self.money[head])

    def _books_firm(self, head: int) -> bool:
        """`head` heads a capitalist firm (staffed or dormant) under `firm_books`: the firm's
        money is its `firm_cash` at its `cash_bank`, apart from the owner's."""
        return self._books_on and self.firm_type[head] == CAPITALIST

    def _cash_accounts(self) -> np.ndarray:
        """Per head, a firm's cash that is a business deposit: a co-op's, and under
        `firm_books` a capitalist firm's (ruling N17). Such cash reviews its bank, takes the
        firm's triggers and is insured as a co-op's cash is; state cash is public."""
        cash = self.firm_type == COOPERATIVE
        if self._books_on:
            cash = cash | (self.firm_type == CAPITALIST)
        return cash

    def _cash_flow(self, term: str, coins: int) -> None:
        """Book `coins` of this month's flow `term` (`_CASH_IN`, `_CASH_OUT`) into or out of
        the capitalist firms' cash, for `firm_cash_gap`."""
        self._cash_flows[term] += int(coins)

    def _capitalist_cash(self) -> int:
        return int(self.firm_cash[self.firm_type == CAPITALIST].sum())

    def firm_cash_gap(self) -> int:
        """The firm-cash identity under `firm_books` (survival task 8): Σ cash of the capitalist
        firms now - (Σ at the month's start + revenue net of profit tax + borrowed + founding
        equity + injected + refunds + deposit interest + bank payouts - wages - repaid -
        invested - draws - creditors paid - paid to the owner at closure - bail-in cuts
        - equity returned to the owner by a step-4 debt draw), the
        terms this month's (`_cash_flows`); 0 when exact, at any point of the month. Wealth and
        estate taxes never touch firm cash (5b-j). 0 without firm books."""
        if not self._books_on:
            return 0
        return self._capitalist_cash() - self._booked_cash()

    def _booked_cash(self) -> int:
        """The capitalist firms' cash the books account for: the month's start plus this
        month's booked flows in, less those out."""
        flows = self._cash_flows
        return (self._cash_start + sum(flows[t] for t in _CASH_IN)
                - sum(flows[t] for t in _CASH_OUT))

    def _start_cash_month(self) -> None:
        """Month start under `firm_books`, after step 1 has read last month's draws: the
        firm-cash identity starts from last month's booked end (`_booked_cash`, task 8 review M1:
        carried, not re-read, so a change to firm cash booked nowhere between two months shows
        in the gap), and this month's flows, draws and injections are reset."""
        self._cash_start = self._booked_cash()
        for term in self._cash_flows:
            self._cash_flows[term] = 0
        self._draws[:] = 0
        self._injected[:] = 0
        self._written_month = {}

    def _found_equity(self, head: int, wage: int | None) -> None:
        """Founding equity (spec "Equity at founding"): a founder of a capitalist books firm
        moves `founding_equity(own money net of household debt, w_f, equity_months)` from its
        money into the firm's cash (`_equity[head]`); w_f is `wage`, or without posted wages
        one wage <w>, the whole coins `_two_avg_wage // 2` (task 8 review M2)."""
        net = self._owner_net_money(head)
        months = self.survival.equity_months
        coins = founding_equity(net, self._two_avg_wage // 2 if wage is None else wage, months)
        self.money[head] -= coins
        self.firm_cash[head] += coins
        self._post(self.deposit_bank[head], self.cash_bank[head], coins)
        self._equity[head] = coins
        self._cash_flow("equity", coins)

    def _owner_continues(self, head: int) -> bool:
        """The owner's continuation test (spec layer 2 "Injections"): fewer than
        `exit_patience` loss months and dormant at most `dormancy_max` months. Under
        `learning_exit` the same belief test as the exit (preflight S2): it continues unless
        `_learning_exit`."""
        if self._learning_on:
            return not self._learning_exit(head)
        cap = self.capital
        return (int(self._loss_months[head]) < cap.exit_patience
                and int(self._dormant_months[head]) <= cap.dormancy_max)

    def _inject(self, head: int, shortfall: int) -> int:
        """Under `firm_books`, when firm cash and the unused line cannot meet a payroll bill or
        step 10's due, the owner of capitalist `head` injects min(`shortfall`, its money net of
        household debt, `_owner_net_money`, at least 0) into the firm's cash (deposit_bank ->
        cash_bank), only if its continuation test (`_owner_continues`) passes; counted in
        `_injected` and booked "injected". Returns the coins injected (0 off books). Rulings
        N3, N4, S3. A closing owner does not inject (`_closing`, task 10): the decision to close
        is the decision to stop funding, so the staff's final pay comes from what is held."""
        if (shortfall <= 0 or head == self._closing or not self._books_firm(head)
                or not self._owner_continues(head)):
            return 0
        coins = min(shortfall, max(self._owner_net_money(head), 0))
        if coins <= 0:
            return 0
        self.money[head] -= coins
        self.firm_cash[head] += coins
        self._post(self.deposit_bank[head], self.cash_bank[head], coins)
        self._injected[head] += coins
        self._cash_flow("injected", coins)
        return coins

    def _book_undrawn(self) -> None:
        """Step 10b (`firm_books`): each capitalist firm's undrawn profit `_undrawn`, which
        took its revenue less profit tax at clearing (`_book_revenue`), loses this month's
        wages paid, capital wear and interest (and suspense) paid on its line. It may go
        negative: losses since founding are made good before the owner draws again."""
        cost = self._agent_wages_paid + self._wear_month + self._firm_interest_paid
        capitalist = self.firm_type == CAPITALIST
        self._undrawn[capitalist] -= cost[capitalist]

    def _retention(self, head: int) -> int:
        """Cash a books firm keeps for the capital it wants (`_investment_units`): ceil(units x
        last price at its home market) under `capital_enabled` when it wants any, else 0. It is
        projected at 10b from this month's windows, policy rate and share, so it approximates
        what next month's step 7b, on next month's values, will order (task 9 review M4)."""
        if not self._capital_on:
            return 0
        units = self._investment_units(head)
        if units <= 0:
            return 0
        return math.ceil(units * float(self.last_price[int(self.home[head])]))

    def _owner_draws(self) -> None:
        """Step 10b after the closures (`firm_books`, spec layer 2 "Draws"): each surviving
        capitalist firm, staffed or dormant, pays its owner `owner_draw(cash, _buffer,
        _retention + _firm_due, _undrawn)` from its cash (the owner keeps next month's debt
        payment in the firm, task 9 review M3) to the owner's money (cash_bank ->
        deposit_bank), untaxed; `_draws` += it, `_undrawn` -= it, booked "draws". Each firm
        draws only from its own cash, so the index order is neutral. Draws nothing."""
        for head in np.flatnonzero(self.firm_type == CAPITALIST).tolist():
            kept = self._retention(head) + self._firm_due(head)  # next step 10 (review M3)
            coins = owner_draw(int(self.firm_cash[head]), int(self._buffer[head]), kept,
                               int(self._undrawn[head]))
            if coins <= 0:
                continue
            self.firm_cash[head] -= coins
            self.money[head] += coins
            self._post(self.cash_bank[head], self.deposit_bank[head], coins)
            self._draws[head] += coins
            self._undrawn[head] -= coins
            self._cash_flow("draws", coins)

    def _h1_may_found(self, c: int) -> tuple[bool, int | None]:
        """H1's cash condition for a founder under `firm_books` and w_f: own money net of
        household debt above one wage, the posted wage a capitalist firm founded now would post
        (its index from `_firm_founded`) under posted wages, else <w> (today's strict
        inequality, 2 m > `_two_avg_wage`). Returns (passes, w_f or None for <w>)."""
        net = self._owner_net_money(c)
        if not self._posted_on:
            return 2 * net > self._two_avg_wage, None
        index = 1.0
        if self.money_config.new_firm_wage_index == "mean":
            index = self._mean_index()
        wage = posted_wage(index, self.config.average_wage)
        return net > wage, wage

    def _pay_posted(self, head: int, workers: list[int]) -> None:
        """Posted wages (survival task 3): capitalist `head` pays each of `workers` (none paid
        this month) its posted wage, with no draw. If its funds (`_firm_funds`) fall short of the
        bill it borrows what it can of the shortfall on its line (`_borrow_part_for_wage`: up to
        the unused line, the bank's room and the exposure cap; controller ruling, task 3 review),
        unless it is closing (`_closing`: no bank lends to a firm winding up, task 10 review);
        still short, under `firm_books` the owner may inject (`_inject`); still short, it splits
        what it holds pro rata (`bank.pro_rata_cuts` over the posted wages). The few remainder
        coins go to the workers in an order drawn from `_survival_rng` (final review m1), so
        which hires are in arrears, and search because of it, does not follow the hire order;
        without that generator (no search: arrears move no one, and posted wages add no draw)
        they go to the earlier hires.
        A worker paid less is in arrears (the rest is lost) and the head's wage is unpaid this
        month. Used by W1, a final pay (F1, a move) and a closure, which pays the unpaid staff
        together (ruling S4), so no worker is paid ahead of another."""
        if not workers:
            return
        self._payroll_paid.setdefault(head, set()).update(workers)
        w = self._posted(head)
        bill = w * len(workers)
        funds = self._firm_funds(head)
        if funds < bill and self._firm_credit_on and head != self._closing:
            # a bank does not lend to a firm winding up (task 10 review I-1)
            self._borrow_part_for_wage(head, bill - funds)
            funds = self._firm_funds(head)
        if funds < bill and self._inject(head, bill - funds):
            funds = self._firm_funds(head)  # the owner injected (task 9)
        if funds >= bill:
            pays = [w] * len(workers)
        else:
            pays = pro_rata_cuts(funds, np.full(len(workers), w, dtype=np.int64)).tolist()
            if funds % len(workers) and self._survival_rng is not None:
                # final review m1: every wage is the same, so the remainder coins of the split
                # go to a drawn order of the workers, not to the earlier hires
                order = self._survival_rng.permutation(len(workers)).tolist()
                drawn = [0] * len(workers)
                for position, i in enumerate(order):
                    drawn[i] = pays[position]
                pays = drawn
        for worker, pay in zip(workers, pays):
            self._pay_wage(head, worker, int(pay))
            if pay < w:
                self._arrears[worker] = True
                self._arrears_month[worker] = True
                self._wage_unpaid[head] = True

    def _mean_posted(self, nodes: list[int] | None = None) -> float | None:
        """Staff-weighted mean posted wage of the staffed capitalist firms (at `nodes` when
        given: the local form of ruling S5); None with no such firm."""
        mask = (self.firm_type == CAPITALIST) & self._firm_owner
        if nodes is not None:
            if len(nodes) == 0:
                return None
            in_nodes = np.zeros(self.graph.n_nodes, dtype=bool)
            in_nodes[nodes] = True
            mask &= in_nodes[self.home]
        heads = np.flatnonzero(mask).tolist()
        if not heads:
            return None
        total = count = 0
        for head in heads:
            n = len(self._staff[head])
            total += n * self._posted(head)
            count += n
        return total / count

    def _type_drift(self) -> None:
        """Step 10b, after the closures (`firm_types`, plan B task 3): each live capitalist
        firm, in index order (none reads another's type), moves its log type one month,
        `firm_learning.type_step` with one `_firm_rng` normal. A firm founded this month drew
        its type from the stationary law and does not also drift (ruling N8)."""
        sv = self.survival
        live = (self.firm_type == CAPITALIST) & (self._founded_month != self.month)
        for head in np.flatnonzero(live).tolist():
            self._log_theta[head] = type_step(float(self._log_theta[head]), sv.type_rho,
                                              sv.type_sd, float(self._firm_rng.standard_normal()))

    def _customer_step(self) -> None:
        """Step 10b, after the closures (`customer_capital`, plan B task 5; preflight S13):
        every live capitalist firm's stock becomes Z <- (1 - decay)(Z + capitalist units sold
        this month); then, per node, g_bar is the mean units sold and z_bar the mean post-update
        Z over the live capitalist firms that sold this month. Both are read at next month's
        clearing (a node with no such firm has g_bar 0: appeal = theta). Pure bookkeeping, no
        draw, no flow; no decision rule reads Z."""
        d = self.survival.customer_decay
        live = self.firm_type == CAPITALIST
        z = np.where(live, (1.0 - d) * (self._customer_stock + self._cap_units), 0.0)
        self._customer_stock = z
        sold = live & (self._cap_units > 0)
        k = self.graph.n_nodes
        count = np.bincount(self.home[sold], minlength=k).astype(float)
        units = np.bincount(self.home[sold], weights=self._cap_units[sold], minlength=k)
        zsum = np.bincount(self.home[sold], weights=z[sold], minlength=k)
        has = count > 0
        self._g_bar = np.where(has, units / np.where(has, count, 1.0), 0.0)
        self._z_bar = np.where(has, zsum / np.where(has, count, 1.0), 0.0)

    def _learning_deflator(self) -> float:
        """P, the price level the owner deflates by (ruling T4 deflator): this month's level,
        `price_level(_month_price, _month_goods_sold)` as step 17 computes it (clearing is
        done before 10b, so the owner knows this month's prices); the trailing price index
        when this month has no priced sale; NaN before any price index. One helper for the
        observation, the exit test and the prior's scale. The level is recomputed only when
        the month's prices or units have changed since the last call."""
        seen = (self._month_price.tobytes(), self._month_goods_sold.tobytes())
        if seen != self._deflator_seen:
            self._deflator_level = price_level(self._month_price, self._month_goods_sold)
            self._deflator_seen = seen
        level = self._deflator_level
        if not math.isnan(level) and level > 0:
            return level
        return float(self.price_index)

    def _price_scale(self, head: int) -> float:
        """One real unit at `head`'s node: p_hat / P (`_price_estimate`; <w> / 2 before the
        node clears), and 1 before any price level (a coin amount is never deflated by a
        missing level)."""
        return self._node_price_scale(int(self.home[head]))

    def _node_price_scale(self, node: int) -> float:
        """`_price_scale` at `node`."""
        p = self._learning_deflator()
        if math.isnan(p) or p <= 0:
            return 1.0
        p_hat = self._node_price_estimate(node)
        return (self._two_avg_wage / 2 if p_hat is None else p_hat) / p

    def _prior_mean(self, node: int) -> float:
        """The prior mean of a founder at `node` (`_set_prior`): the young firms' v near it,
        else young firms anywhere, else every observer, else one real unit."""
        for value in (float(self._prior_near[node]), self._prior_young, self._prior_all):
            if not math.isnan(value):
                return value
        return self._node_price_scale(node)

    def _real_value_added(self, head: int) -> float | None:
        """This month's observation of capitalist `head` (spec Amendments 2 and 4, preflight
        B4): real value added per producer before the profit tax, (revenue - wear - interest
        paid) / P / producers (`_producers` at 10b: the staff, and the working owner), P this
        month's price level (`_learning_deflator`). Pre-tax because the profit tax deducts
        wages: after it v would carry a wage tax shield growing with staff x wage (Amendment
        4). None in the founding month, with no producer or without any price level."""
        producers = self._producers(head)
        p = self._learning_deflator()
        if (self._founded_month[head] == self.month or producers <= 0 or math.isnan(p)
                or p <= 0):
            return None
        coins = (int(self._agent_revenue[head]) - int(self._wear_month[head])
                 - int(self._firm_interest_paid[head]))
        return coins / p / producers

    def _learn(self, head: int, v: float, producers: int) -> None:
        """One Kalman step (local level) of `head`'s belief on observation `v` from `producers`
        (preflight S5): per-producer variance sigma^2 = R0 (`_r0`, last month's cross-firm
        value; when NaN, ruling T4 R0 fallback, `_price_scale` squared: the Poisson variance of
        one producer's monthly output in real terms) for its first two observations, after that the
        mean of producers x residual^2 over its earlier observations (this one left out); the
        update uses sigma^2 / producers. The residual is v less the belief before the update."""
        n = int(self._resid_n[head])
        if n < 2:  # R0, or with no R0 the Poisson variance of one producer's real output
            sigma2 = self._r0 if not math.isnan(self._r0) else self._price_scale(head) ** 2
        else:
            sigma2 = float(self._resid_sq_sum[head]) / n
        mean = float(self._belief_mean[head])
        var = float(self._belief_var[head])
        drift = float(self._drift_var[head])
        if var + drift + sigma2 / producers > 0:
            mean, var = kalman_step(mean, var, v, sigma2 / producers, drift)
        else:  # no uncertainty left anywhere (a constructed case): the belief stays
            var = var + drift
        self._resid_sq_sum[head] += producers * (v - float(self._belief_mean[head])) ** 2
        self._resid_n[head] = n + 1
        self._belief_mean[head] = mean
        self._belief_var[head] = var

    def _update_beliefs(self) -> None:
        """Step 10b after `_book_undrawn`, before the exit tests (`learning_exit`): each
        capitalist firm with a belief observes `_real_value_added` and updates (`_learn`); a
        month without an observation (the founding month excepted) is a predict step only (the
        variance grows by the drift). `_obs_month` holds this month's observations. Each firm
        reads only its own books and last month's R0, so the index order is neutral."""
        self._obs_month[:] = np.nan
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & np.isfinite(self._belief_mean))
        for head in heads.tolist():
            if self._founded_month[head] == self.month:
                continue  # the founding month gives no observation, nor drift
            v = self._real_value_added(head)
            if v is None:
                self._belief_var[head] += self._drift_var[head]
                continue
            self._obs_month[head] = v
            self._learn(head, v, self._producers(head))

    def _learning_stats(self) -> None:
        """Step 10b after `_update_beliefs`: what next month's founders and filters read
        (preflight B5, S5, N19). Over the capitalist firms that observed this month: R0 = the
        mean of producers x (v - mean v)^2 (NaN with fewer than two); the prior means: per node
        the mean v of the firms aged 0-12 at the node and its neighbours (`_prior_near`), of the
        firms aged 0-12 anywhere (`_prior_young`), of every observer (`_prior_all`); NaN when
        none."""
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & np.isfinite(self._obs_month))
        obs = self._obs_month[heads]
        self._prior_near[:] = np.nan
        self._prior_young = math.nan
        self._prior_all = math.nan
        self._r0 = math.nan
        if len(heads) == 0:
            return
        self._prior_all = float(obs.mean())
        if len(heads) >= 2:
            producers = np.array([self._producers(h) for h in heads.tolist()], dtype=float)
            self._r0 = float(np.mean(producers * (obs - obs.mean()) ** 2))
        young = (self.month - self._founded_month[heads]) <= 12
        if not young.any():
            return
        self._prior_young = float(obs[young].mean())
        homes = self.home[heads][young]
        values = obs[young]
        for node in range(self.graph.n_nodes):
            near = np.isin(homes, self._destinations[node])  # the node and its neighbours
            if near.any():
                self._prior_near[node] = float(values[near].mean())

    def _set_prior(self, head: int) -> None:
        """The owner's prior at founding (preflight B5, rulings T4 prior fallback, amended):
        with one real unit u = `_price_scale` (p_hat / P), mean the young firms' v near its
        node (`_prior_near`), else young firms anywhere, else every observer, else u; sd =
        type_sd x u; drift variance `drift_var(sd, type_rho)`. The residual record starts
        empty."""
        sv = self.survival
        node = int(self.home[head])
        scale = self._node_price_scale(node)
        mean = self._prior_mean(node)
        sd = sv.type_sd * scale
        self._belief_mean[head] = mean
        self._belief_var[head] = sd * sd
        self._prior_var[head] = sd * sd
        self._drift_var[head] = drift_var(sd, sv.type_rho)
        self._resid_sq_sum[head] = 0.0
        self._resid_n[head] = 0

    def _clear_belief(self, head: int) -> None:
        """A firm's closure clears its owner's belief (an heir keeps it: `_die` leaves it)."""
        self._belief_mean[head] = math.nan
        self._belief_var[head] = math.nan
        self._prior_var[head] = math.nan
        self._drift_var[head] = math.nan
        self._resid_sq_sum[head] = 0.0
        self._resid_n[head] = 0

    def _expected_profit(self, head: int) -> float:
        """Expected monthly profit after the profit tax (Amendments 2 and 4): the pre-tax
        belief x P (`_learning_deflator`) x producers - posted wage x staff (producers and
        staff as they stand, N2), less the profit tax on it when positive
        (`_after_profit_tax`)."""
        staff = len(self._staff[head])
        wage = self._posted(head) if self._posted_on else self._two_avg_wage // 2
        p = self._learning_deflator()
        return self._after_profit_tax(
            float(self._belief_mean[head]) * p * self._producers(head) - wage * staff)

    def _book_liquidation(self, head: int) -> int:
        """The firm's net liquidation value to its owner (preflight S1): firm cash +
        floor(`fire_sale_haircut` x book) - what it owes, at least 0."""
        num, den = self._fire_sale
        return max(int(self.firm_cash[head]) + num * self._book_coins(head) // den
                   - self._firm_owed(head), 0)

    def _learning_exit(self, head: int) -> bool:
        """The owner's exit test (`learning_exit`; spec layer 3 "Exit", Amendment 2, preflight
        S1, S4; Amendment 3): from the month after founding, close when owning
        (`_owning_value` of `_expected_profit` at h = `outside_h`) < not owning without a job
        (`_closing_income`: `_jobless_income` pooled, assistance by the asset test and never UI
        under `public_finance`) + r x L, r the owner's deposit bank's annual deposit rate / 12
        and L `_book_liquidation`; w, u and b are 6c's published values (`_publish_stats`). Before the first observation the belief is the prior. False with
        no belief or no price level. Under `occupational_founding` h is the owner's own h_i
        (task 6; an heir's is its own)."""
        if (not self._learning_on or self._founded_month[head] >= self.month
                or math.isnan(self._belief_mean[head]) or math.isnan(self._learning_deflator())):
            return False
        h = float(self._owner_h[head]) if self._occupational_on else self.survival.outside_h
        node = int(self.home[head])
        own = self._owning_value(self._expected_profit(head), h, node)
        rate = self.banks[int(self.deposit_bank[head])].deposit_rate / 12
        liquidation = self._book_liquidation(head)
        return own < self._closing_income(head, liquidation) + rate * liquidation

    def _exit_step(self) -> None:
        """Step 10b, after the push (exit rule; decision 1, spec 4b-c, e, f). Per capitalist
        head: `_dormant_months` + 1 while the firm is dormant, else 0; `_loss_months` + 1
        while its mean profit over the months it has existed (the founding month included,
        ruling S2; under "books" left out, `_profit_sums`, ruling N6) is negative, else 0.
        Every other head counts 0. Then each capitalist head, in index order, closes for the
        first cause that applies (`_exit_cause`). Every cause is
        judged before any firm closes, so a closure (its final pay may reach a worker who
        heads a dormant firm) never changes another firm's test. Draws nothing new."""
        capitalist = self.firm_type == CAPITALIST
        dormant = capitalist & ~self._runs_firm  # a solo firm is not dormant (preflight B1)
        self._dormant_months = np.where(dormant, self._dormant_months + 1, 0)
        if self.capital.exit_rule == "books":  # the founding month left out (ruling N6)
            losing = capitalist & (self._profit_sums() < 0)
        else:
            losing = capitalist & (self._firm_profit_window.mean(self._firm_months()) < 0)
        self._loss_months = np.where(losing, self._loss_months + 1, 0)
        closing = [(head, cause) for head in np.flatnonzero(capitalist).tolist()
                   if (cause := self._exit_cause(head)) is not None]
        for head, cause in closing:
            self._close_firm(head, cause)

    def _exit_cause(self, head: int) -> str | None:
        """The first exit cause of a capitalist firm that applies at 10b, None if none:
        "default" (a line default this month), "bankrupt" (`_net_worth` below
        `net_worth_floor`), "voluntary" (`exit_patience` loss months or more and a positive
        `_liquidation_value`), "dormant" (dormant more than `dormancy_max` months). Under
        `exit_rule="books"` (`capital.BOOK_EXIT_CAUSES`, survival task 10) judged on the firm's
        own books: "distress_loan" (a line default this month), "distress_wage" (a posted wage
        paid short this month, `_wage_unpaid`), then, only while its assets cover what it owes
        (`_assets_cover`), "solvent_loss" (`exit_patience` loss months or more) or
        "solvent_dormant" (dormant more than `dormancy_max` months). An insolvent firm keeps
        running until a distress closes it; net worth and household debt close no firm. Under
        `learning_exit` (plan B task 4, preflight S3) the solvent causes are replaced by
        "outside_option" (`capital.LEARNING_EXIT_CAUSES`, `_learning_exit`), judged after the
        distress causes and only while the assets cover the debt."""
        cap = self.capital
        if cap.exit_rule == "books":
            if self._defaulted[head]:
                return "distress_loan"
            if self._wage_unpaid[head]:
                return "distress_wage"
            if not self._assets_cover(head):
                return None
            if self._learning_on:  # the belief replaces the trailing tests (plan B task 4)
                return "outside_option" if self._learning_exit(head) else None
            if self._loss_months[head] >= cap.exit_patience:
                return "solvent_loss"
            if self._dormant_months[head] > cap.dormancy_max:
                return "solvent_dormant"
            return None
        if self._defaulted[head]:
            return "default"
        if self._net_worth(head) < cap.net_worth_floor:
            return "bankrupt"
        if self._loss_months[head] >= cap.exit_patience and self._liquidation_value(head) > 0:
            return "voluntary"
        if self._dormant_months[head] > cap.dormancy_max:
            return "dormant"
        return None

    def _assets_cover(self, head: int) -> bool:
        """Under firm books: the firm's cash plus floor(`fire_sale_haircut` x book) at least
        what it owes at every bank (debt plus suspense)."""
        num, den = self._fire_sale
        return (int(self.firm_cash[head]) + num * self._book_coins(head) // den
                >= self._firm_owed(head))

    def _book_coins(self, head: int, month: int | None = None) -> int:
        """The book value of the firm's capital in whole coins (floor of the milli-coin
        value) at step `month`, this month unless given; 0 without capital."""
        return self._book_milli(head, month) // 1000

    def _net_worth(self, head: int) -> int:
        """The owner's net worth (spec 4b-c): money - household debt + book value of
        capital - what the firm owes at every bank (debt plus suspense)."""
        return (int(self.money[head]) - self._household_debt(head) + self._book_coins(head)
                - self._firm_owed(head))

    def _liquidation_value(self, head: int) -> int:
        """Net worth with capital at fire-sale value: money - household debt +
        floor(`fire_sale_haircut` x book) - what the firm owes."""
        num, den = self._fire_sale
        return (int(self.money[head]) - self._household_debt(head)
                + num * self._book_coins(head) // den - self._firm_owed(head))

    def _close_firm(self, head: int, cause: str) -> None:
        """A capitalist firm closes at 10b for `cause`: its staff are fired (under
        `monthly_payroll` each one not paid this month gets `_final_pay`, W1's draw: nothing new is
        drawn; under `posted_wage` the unpaid staff are paid together by `_pay_posted`, pro rata if
        short, with no draw, ruling S4), then `_end_firm` records the exit and retires the firm's
        capital (`_retire_capital`: listed on the used market). The owner stays liable for what the
        firm owes on its line: lot proceeds pay it first, and step 10 collects from the owner. Under
        `firm_books` the owner does not inject and the firm does not borrow for the final pay
        (a bank does not lend to a firm winding up), and the firm's creditors are
        paid at `_end_firm` (`_end_books_firm`): limited liability, unless `guarantee`."""
        self._closing = head  # the closing owner does not inject (task 10)
        if self._posted_on:  # the unpaid staff are paid together, pro rata (ruling S4)
            paid = self._payroll_paid.setdefault(head, set())
            self._pay_posted(head, [w for w in self._staff[head] if w not in paid])
        kind = "distress" if cause in _DISTRESS_CAUSES else "closure"
        for worker in list(self._staff[head]):
            if self.config.monthly_payroll:
                self._final_pay(head, worker)
            self._separation(worker, kind)  # the head, not staff, gets none
            if self._search_on:
                self._reservation[worker] = self._last_wage(head)
            self.employer[worker] = -1
        self._closing = -1
        self._staff[head] = []
        self._end_firm(head, cause)

    def _seekers(self) -> int:
        """Job seekers: no employer and no firm of their own (spec 5b-d); a dormant head is not
        one."""
        return int(np.count_nonzero((self.employer < 0) & (self.firm_type == NO_FIRM)))

    def _searching_share(self) -> float:
        """Job seekers (`_seekers`) over N."""
        return self._seekers() / self.config.n_agents

    def _labour_force_u(self) -> float:
        """The u of the outside option (Amendment 4), published at 6c: job seekers
        (`_seekers`) over the labour force, the seekers plus the employees (agents with an
        employer and no firm of their own); every head, working or dormant, is out of it, as
        spec 5 excludes working owners. Economy-wide, as `_searching_share` (which the Taylor
        rule and the records keep). 0 with no labour force. Public managers are public
        employees (task 3): in the labour force, employed."""
        seekers = self._seekers()
        employees = int(np.count_nonzero((self.employer >= 0) & (self.firm_type == NO_FIRM)))
        employees += int(np.count_nonzero(self.firm_type == PUBLIC))
        labour = seekers + employees
        return seekers / labour if labour else 0.0

    def _vacancy_total_live(self) -> int:
        """The live vacancies (`_vacancies`) summed over the capitalist heads."""
        return sum(self._vacancies(int(h)) for h in np.flatnonzero(self.firm_type == CAPITALIST))

    def _taylor_unemployment(self) -> float:
        """The unemployment argument of step 17's rate. Under "adaptive" or "vu" the searching
        share joins its history every month (under "vu" only in a month with a seeker, with
        theta, so the two windows cover the same months, ruling N11); u* is the trailing mean.
        `_vu_now` is this month's theta, live vacancies over the whole number of seekers, NaN
        in a month with none (task 7 review)."""
        self._vu_now = math.nan
        seekers = self._seekers()
        u = seekers / self.config.n_agents
        if self._u_rule == "adaptive" or seekers > 0:
            self._u_hist.append(u)
            if self._u_rule == "vu":
                self._vu_now = self._vacancy_total_live() / seekers
                self._theta_hist.append(self._vu_now)
        u_star = self.money_config.u_star
        if not self._u_hist:
            return u_star
        return taylor_unemployment(self._u_rule, self._u_hist, self._theta_hist, u_star)

    def _unemployed_share(self) -> float:
        unemployed = np.count_nonzero((self.employer < 0) & ~self._runs_firm
                                      & (self.firm_type != PUBLIC))  # a public manager works
        return unemployed / self.config.n_agents
