"""Hiring, firing, separations, wages and payroll, and migration for `Economy`."""

import math

import numpy as np

from econostockes._economy_constants import _AGENT_ACCOUNT, SEPARATION_KINDS, UI_KINDS
from econostockes.policy import WAGE_TAX, income_tax
from econostockes.public_finance import ui_benefit
from econostockes.record import MIGRATION, WAGES
from econostockes.system import (
    CAPITALIST,
    COOPERATIVE,
    NO_FIRM,
    PUBLIC,
    STATE,
    output_units,
)


class _LabourMixin:
    """Hiring and firing rules, separations and UI claims, wage draws and payroll, migration."""

    def _hire(self, employer: int, worker: int) -> None:
        """`worker` joins `employer`'s firm; the firm's type (set at founding) is kept. Under
        posted wages a worker already paid a wage this month (a final pay, or a former
        employer's payday) counts as paid by its new capitalist, state or public employer: one
        month's work earns one month's wage, so it is not owed (nor in arrears) until the next
        payday (a public employer pays at step 16 only those not so marked)."""
        if (self._posted_on and self._paid_month[worker]
                and self.firm_type[employer] in (CAPITALIST, STATE, PUBLIC)):
            self._payroll_paid.setdefault(employer, set()).add(worker)
        self.employer[worker] = employer
        self._staff[employer].append(worker)
        self._firm_owner[employer] = True
        self._ui_left[worker] = 0  # a hire ends unemployment insurance (preflight S3)

    def _fire(self, employer: int, worker: int, kind: str | None = None) -> None:
        """`worker` leaves. A firm left without staff ends, except that under the exit rule a
        capitalist firm stays dormant: no staff (`_firm_owner` False), its type, founding
        month, windows, line debt and capital kept, and no exit; it closes at step 10b. Under
        `working_owner` the same firm is solo (`_solo`), not dormant: it keeps producing. A
        public employer never ends: it only has no staff (public finance task 3).
        `kind` is the separation's kind (`SEPARATION_KINDS`, `_separation`); every call in this
        module names one, None (a test's direct call) changes no unemployment insurance."""
        if kind is not None:
            self._separation(worker, kind)
        if self._search_on:
            self._reservation[worker] = self._last_wage(employer)
        self.employer[worker] = -1
        self._staff[employer].remove(worker)
        if not self._staff[employer]:
            if self.firm_type[employer] == PUBLIC or (
                    self._exit_rule_on and self.firm_type[employer] == CAPITALIST):
                self._firm_owner[employer] = False
            else:
                self._end_firm(employer)

    def _separation(self, worker: int, kind: str) -> None:
        """`worker` is leaving its employer (still `employer[worker]`) for `kind`, one of
        `SEPARATION_KINDS`. Under `public_finance` a layoff, a closure or a distress exit
        (`UI_KINDS`) sets unemployment insurance: the base is the lost job's contracted gross
        wage, `_last_wage` (the posted or the state wage; NaN counts as 0; preflight S2), the
        benefit `ui_benefit(base, ui_replacement)` for `ui_months` months, restarting from this
        job with full months whatever was left. A benefit of 0 gives no months. Every other
        kind changes nothing: a hire has already ended any earlier spell. An owner of its own
        firm is never a separating worker, so it gets nothing."""
        if kind not in SEPARATION_KINDS:
            raise ValueError(f"kind must be one of {SEPARATION_KINDS}, got {kind!r}")
        if not self._pf_on or kind not in UI_KINDS:
            return
        employer = int(self.employer[worker])
        if employer < 0 or employer == worker or self.firm_type[worker] != NO_FIRM:
            return
        wage = self._last_wage(employer)
        base = 0 if math.isnan(wage) else int(wage)
        amount = ui_benefit(base, self.policy.ui_replacement)
        self._ui_base[worker] = base
        self._ui_amount[worker] = amount
        self._ui_left[worker] = self.policy.ui_months if amount > 0 else 0

    def _end_ui(self, agent: int) -> None:
        """`agent` founds or is drawn to head a firm: its unemployment insurance ends
        (preflight S3)."""
        self._ui_left[agent] = 0

    def _hiring_rule(self, a: int) -> None:
        """H1: an unemployed a is hired by a wealth-weighted non-worker with m_c > <w>.

        Candidates live at a's node (weight m_c * q) or a neighbouring node (m_c * p). The
        head of a co-op or state firm weighs its own money plus its firm's cash, as does a
        capitalist head under `firm_books`. Under `firm_books` a founder's cash condition is
        its own money net of household debt against one wage (`_h1_may_found`), and a
        capitalist founder then moves its equity into firm cash (`_found_equity`); a firm's
        own condition (a dormant rehire, a further hire) is its credit money, firm cash plus
        unused line.
        """
        if self.employer[a] >= 0 or self._runs(a):
            return
        per_node = self._hire_weight[self.home[a]]
        # Only co-op and state heads (and capitalist ones under firm books) hold firm cash, so
        # adding it changes nothing else; with every firm capitalist and no firm books it is all
        # zeros and is skipped.
        capital = (self.money if self.system.all_capitalist and not self._books_on
                   else self.money + self.firm_cash)
        # a public manager is never drawn: it hires through its vacancies (task 3)
        free = (self.employer < 0) & (self.firm_type != PUBLIC)
        weights = np.where(free, capital * per_node[self.home], 0).cumsum()
        total = int(weights[-1])
        if total == 0:
            return
        c = int(weights.searchsorted(self.rng.integers(total), side="right"))
        if c == a:
            return
        if self.firm_type[c] == COOPERATIVE:  # a co-op admits members with no cash condition
            if self._coop_admits(c):
                self._hire(c, a)
            return
        if self.firm_type[c] == STATE:  # a state firm hires on last month's revenue
            if self._state_may_hire(c):
                self._hire(c, a)
            return
        founder_wage = None
        if self._books_on and self.firm_type[c] == NO_FIRM:
            # firm books: a founder's own money net of household debt against one wage
            passes, founder_wage = self._h1_may_found(c)
        else:
            passes = 2 * self._credit_money(c) > self._two_avg_wage
        if passes:
            if not self._staff[c] and self.firm_type[c] == CAPITALIST:
                # a dormant firm (exit rule) rehires as the same firm: no type draw, no
                # founding, a payroll slot as at founding
                if self._solo(c) and self.money_config.price_response_enabled:
                    self._solo_rehire_index(c)  # review I1: the founder's wage index
                if self.config.monthly_payroll:
                    self._assign_founding_slot(c)
            elif not self._staff[c]:
                firm_type = self._founding_type()
                if firm_type == STATE:
                    self._found_state_firm(a)
                    return
                self.firm_type[c] = firm_type
                self._end_ui(c)
                if self._money_on:
                    self._firm_founded(c)
                elif self._capital_records:
                    self._founded_month[c] = self.month  # state only, no draw
                if self._books_firm(c):
                    self._found_equity(c, founder_wage)
                if self.config.monthly_payroll and firm_type == CAPITALIST:
                    self._assign_founding_slot(c)
            elif not self._worth_hiring(c):
                return
            self._hire(c, a)

    def _worth_hiring(self, c: int) -> bool:
        """Marginal-revenue rule (capitalist firms only): one more worker must pay the average
        wage at last month's price, net of the share of the market the firm already supplies.
        Always True under the cash rule."""
        if self.system.hire_rule != "marginal_revenue" or self.firm_type[c] != CAPITALIST:
            return True
        n = len(self._staff[c])
        rho, prod = self.system.scale_exponent, self._productivity(CAPITALIST)
        extra = output_units(n + 1, rho, prod) - output_units(n, rho, prod)
        price = self.last_price[self.home[c]]
        return bool(price * (1.0 - self.firm_share_last[c]) * extra > self._avg_wage)

    def _migration_rule(self, a: int) -> None:
        """An unemployed a without stock may move to a more attractive neighbour node."""
        if self.config.mobility == 0.0 or self.config.revenue_rule == "wright":
            return
        if self.employer[a] >= 0 or self._firm_owner[a] or a in self.goods:
            return
        if self._exit_rule_on and self.firm_type[a] == CAPITALIST:
            return  # the head of a dormant firm stays with its firm
        if self.firm_type[a] == PUBLIC:
            return  # the public manager stays with its node's employer (task 3)
        here = int(self.home[a])
        near = self.graph.neighbors[here]
        if len(near) == 0 or self.rng.random() >= self.config.mobility:
            return
        there = int(near[self.rng.integers(len(near))])
        attract = self.attractiveness()
        if attract[there] > attract[here]:
            self.home[a] = there
            self._flows[MIGRATION, here, there] += int(self.money[a])
            self._set_trigger(_AGENT_ACCOUNT, "moved", a)

    def _firing_rule(self, a: int) -> None:
        """F1: a capitalist fires uniformly chosen staff until floor(m_a / <w>) remain.

        Under `capital.smooth_firing` (spec 4b-d) it keeps floor(2 (R + credit money) / 2<w>),
        R the firm's trailing revenue (sum / k of `_firm_revenue_sum` and `_firm_revenue_k`, not
        floored; 0 in the founding month)."""
        staff = self._staff[a]
        # Co-ops never fire; state firms fire after their wage payment (`_state_wages_rule`);
        # a public employer only for an unpayable payroll, at step 16 (public finance task 3).
        if not staff or self.firm_type[a] in (COOPERATIVE, STATE, PUBLIC):
            return
        means = self._credit_money(a)
        if self._search_on:
            # survival task 4: at once down to n* (n_MR at p_hat, amendment R1, R2), by the
            # affordability rule of step 6c; n* also caps this month's vacancy target, so a
            # place just fired is not reopened
            paid_set = self._payroll_paid.get(a, set())
            paid = sum(w in paid_set for w in staff)  # staff still here, paid this month
            target = self._firing_target(a, self._affordable_staff(a, means, paid))
            self._vacancy_target[a] = min(int(self._vacancy_target[a]), target)
            if self._vacancies_start[a] > 0 and self._vacancies(a) == 0:
                self._vacancy_withdrawn[a] = True  # F1 withdrew this month's vacancies (task 6 m3)
            u = len(staff) - target
            if u > 0:
                self._fire_chosen(a, staff, u)
            return
        k = 0
        if self.capital.smooth_firing and self._founded_month[a] != self.month:
            # a firm founded this month has no row yet; the month-start sums may hold an
            # earlier firm of the same head
            k = int(self._firm_revenue_k[a])
        if k:
            # floor(2 (S / k + credit money) / 2<w>) exactly, the mean not floored first
            affordable = max(2 * (int(self._firm_revenue_sum[a]) + means * k)
                             // (k * self._two_avg_wage), 0)
        else:
            # Consumer debt can make the credit money negative: then no one can be kept.
            affordable = max(2 * means // self._two_avg_wage, 0)
        u = len(staff) - affordable
        if u <= 0:
            return
        self._fire_chosen(a, staff, u)

    def _fire_chosen(self, a: int, staff: list[int], u: int) -> None:
        """F1's layoff: `u` of `staff` chosen uniformly (economy generator), each paid its final
        pay under monthly payroll, then fired."""
        chosen = [staff[i] for i in self.rng.choice(len(staff), size=u, replace=False)]
        for worker in chosen:
            if self.config.monthly_payroll:
                self._final_pay(a, worker)
            self._fire(a, worker, "layoff")

    def _wage_draw_terms(self, a: int) -> tuple[int, int, float | None]:
        """W1's wage range and a's wage index (None without the price response)."""
        # With the price response the draw is scaled by the firm's wage index (the draw stream
        # is unchanged; at index 1 the wage is the draw).
        index = float(self.wage_index[a]) if self.money_config.price_response_enabled else None
        return self.config.wage_min, self.config.wage_max, index

    def _pay_one(self, a: int, worker: int, lo: int, hi: int, index: float | None) -> None:
        """W1 for one employee: a uniform wage in [lo, hi] (scaled by the index), borrowed if
        short and the line allows (not for a books firm that is closing, `_closing`), else under
        `firm_books` an injection of the rest (`_inject`), else a uniform wage in [0, m_a] (m_a
        the firm's funds, `_firm_funds`: firm cash under `firm_books`)."""
        w = int(self.rng.integers(lo, hi + 1))
        if index is not None:
            w = round(index * w)
        funds = self._firm_funds(a)  # the owner's money, or firm cash under firm books
        # a closing books firm does not borrow (task 10 review I-1): limited liability
        frozen = self._books_on and a == self._closing
        if funds < w and not (
            self._firm_credit_on and not frozen and self._borrow_for_wage(a, w - funds)
        ):
            self._inject(a, w - funds)  # under firm books (task 9)
            if self._firm_funds(a) < w:
                w = int(self.rng.integers(self._firm_funds(a) + 1))
        self._pay_wage(a, worker, w)

    def _pay_wage(self, head: int, worker: int, w: int) -> None:
        """Move a wage of w coins from the firm (the head's money, a state firm's cash, or a
        capitalist firm's cash under `firm_books`) to the worker, less wage tax."""
        if self._posted_on:
            self._paid_month[worker] = True
        tax = income_tax(w, self.policy) if self.policy.income_tax_on else 0
        # The employer pays w; the worker gets w - tax; the tax leaves the employer's
        # node, so it is counted there (keeps the per-node accounting identity exact).
        state = self.firm_type[head] == STATE
        books = self._books_firm(head)
        if self._survival_records and not state:
            self._pool["capitalist_wages"] += w  # the profit pool (task 11)
        if self._pf_on and not state:
            self._capwage_tax += tax  # the non-owners' taxes (public finance, preflight S7)
        if state:
            self.firm_cash[head] -= w
            self._state_wages[head] += w
        elif books:  # firm books: from the capitalist firm's cash
            self.firm_cash[head] -= w
            self._cash_flow("wages", w)
        else:
            self.money[head] -= w
        self.money[worker] += w - tax
        self.treasury += tax
        payer = self._cash_or_deposit_bank(head, state or books)
        self._post(payer, self.deposit_bank[worker], w - tax)
        self._post(payer, self._treasury_bank, tax)
        self._taxes[WAGE_TAX, self.home[head]] += tax
        self._wage_bill += w
        self._agent_wages_paid[head] += w
        self._agent_wage_income[worker] += w
        self._flows[WAGES, self.home[head], self.home[worker]] += w - tax

    def _draw_payroll_slots(self) -> None:
        """Monthly payroll, step 8 after the activation sequence: every head with staff of a
        capitalist or state firm, in index order, draws its payroll bucket in [0, N - 1]."""
        n = self.config.n_agents
        self._payroll_slot[:] = -1
        for bucket in self._payroll_due:
            bucket.clear()
        self._payroll_paid.clear()
        if self._posted_on:
            self._paid_month[:] = False
        heads = np.flatnonzero(self._firm_owner & np.isin(self.firm_type, (CAPITALIST, STATE)))
        slots = self.rng.integers(n, size=len(heads))
        self._payroll_slot[heads] = slots
        for head, slot in zip(heads.tolist(), slots.tolist()):
            self._payroll_due[slot].append(head)

    def _assign_founding_slot(self, head: int, rng: np.random.Generator | None = None) -> None:
        """A firm founded at activation t gets a payroll bucket among the activations left,
        t + 1 + integers(N - t - 1), or N (after the last activation) when none is left. It
        replaces any earlier slot of the head. The draw is the economy generator's unless `rng`
        is given (a search hire into a dormant firm: `_survival_rng`, ruling S6)."""
        rng = self.rng if rng is None else rng
        n, t = self.config.n_agents, self._activation_pos
        slot = t + 1 + int(rng.integers(n - t - 1)) if t < n - 1 else n
        self._payroll_slot[head] = slot
        self._payroll_due[slot].append(head)

    def _run_payroll(self, bucket: int) -> None:
        """Payroll bucket `bucket`: each head still holding this slot pays its staff (a
        capitalist by W1, a state firm by the state wage rule; a co-op pays nothing). The slot
        is then cleared, so a head appended twice to the bucket pays once."""
        for head in self._payroll_due[bucket]:
            if self._payroll_slot[head] != bucket:
                continue
            self._payroll_slot[head] = -1
            if not self._staff[head]:
                continue
            if self.firm_type[head] == CAPITALIST:
                self._pay_staff(head)
            elif self.firm_type[head] == STATE:
                self._state_wages_rule(head)
