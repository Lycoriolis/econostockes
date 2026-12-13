"""Co-ops, the state firm, productivity by firm type and the founding type for `Economy`."""

import numpy as np

from econostockes.policy import WAGE_TAX, income_tax
from econostockes.record import WAGES
from econostockes.system import (
    CAPITALIST,
    COOPERATIVE,
    NO_FIRM,
    PUBLIC,
    STATE,
    output_units,
)


class _SystemsMixin:
    """Co-op admissions, quits and month end; the state firm's founding, staff, wages and month end."""

    def _found_state_firm(self, a: int) -> None:
        """The state founds a firm to employ a: its manager is drawn uniformly from the agents
        with no employer and no staff, a excluded, and hires a with no cash condition. Under
        the exit rule the head of a dormant firm is not drawn (ruling S11)."""
        free = (self.employer < 0) & ~self._firm_owner & (self.firm_type != PUBLIC)
        if self._exit_rule_on:
            free &= self.firm_type == NO_FIRM
        free = np.flatnonzero(free)
        free = free[free != a]
        if len(free) == 0:
            return
        manager = int(free[self.rng.integers(len(free))])
        self.firm_type[manager] = STATE
        self._end_ui(manager)
        if self._money_on:
            self._firm_founded(manager)
        elif self._capital_records:
            self._founded_month[manager] = self.month  # state only, no draw
        if self.config.monthly_payroll:
            self._assign_founding_slot(manager)
        self._hire(manager, a)

    def _state_staff_cap(self, c: int) -> int:
        """People a state firm keeps on its pay roll, the manager one of them:
        floor((1 + excess_employment) * floor(cash / wage))."""
        num, den = self._state_staffing
        return num * (int(self.firm_cash[c]) // self._state_wage) // den

    def _state_may_hire(self, head: int) -> bool:
        """A state firm of n staff and its manager hires while n + 2 <= floor((1 + excess) *
        last month's revenue / state wage)."""
        num, den = self._state_staffing
        cap = num * (int(self.state_revenue_last[head]) // self._state_wage) // den
        return len(self._staff[head]) + 2 <= cap

    def _coop_admits(self, c: int) -> bool:
        """Admission to co-op c: always when open; under "ward" only if the new member's
        marginal revenue at last month's price, net of the co-op's market share, exceeds last
        month's income per member."""
        if self.system.coop_admission == "open":
            return True
        n = len(self._staff[c]) + 1  # members, the head included
        rho, prod = self.system.scale_exponent, self._productivity(COOPERATIVE)
        extra = output_units(n + 1, rho, prod) - output_units(n, rho, prod)
        price = self.last_price[self.home[c]]
        return bool(
            price * (1.0 - self.firm_share_last[c]) * extra > int(self._coop_last_share[c])
        )

    def _productivity(self, firm_type: int) -> float:
        if firm_type == COOPERATIVE:
            return self.system.coop_productivity
        if firm_type == STATE:
            return self.system.state_productivity
        return 1.0

    def _founding_type(self) -> int:
        """The type of a new firm: drawn from the weights, with no draw if all are capitalist."""
        if self.system.all_capitalist:
            return CAPITALIST
        weights = self.system.firm_type_weights
        t = int(np.searchsorted(self._type_cdf, self.rng.random(), side="right"))
        if t >= len(weights):  # the weights' float sum fell just short of 1: the last real type
            t = max(i for i, w in enumerate(weights) if w > 0)
        return t

    def _coop_month_end(self) -> None:
        """Month end, after clearing: each co-op keeps a reserve and splits the rest equally.

        With R this month's revenue, `floor(coop_retention_rate * R)` stays in `firm_cash`. If
        the rest is under the income floor a member, the remaining cash tops it up as far as
        it goes. Members (staff and head) get equal whole shares, taxed as income and booked
        as wage tax at the co-op's market; the leftover coins stay. A co-op whose share is
        below the floor (its reserve then spent but for under a coin a member) for
        `coop_exit_patience` months in a row dissolves.
        """
        num, den = self._coop_retention
        floor = self._coop_floor
        for c in np.flatnonzero(self.firm_type == COOPERATIVE):
            c = int(c)
            members = [c, *self._staff[c]]
            m = len(members)
            revenue = int(self._coop_revenue[c])
            cash = int(self.firm_cash[c])
            pay = revenue - num * max(revenue, 0) // den
            if self._firm_credit_on:
                # A repayment at step 10 may have taken part of this month's revenue: share out
                # no more than the cash left (without credit, cash >= revenue >= pay already).
                pay = min(pay, cash)
            if pay < floor * m:
                # The reserve is short of the floor: the co-op borrows the gap if its line allows.
                if floor * m > cash and self._firm_credit_on and self._borrow_for_wage(
                    c, floor * m - cash
                ):
                    cash = int(self.firm_cash[c])
                pay += min(floor * m - pay, cash - pay)
            share = pay // m
            self.firm_cash[c] = cash - share * m
            self._coop_paid[c] = share * m
            node = int(self.home[c])
            tax = income_tax(share, self.policy) if self.policy.income_tax_on else 0
            for member in members:
                self.money[member] += share - tax
                self.treasury += tax
                self._post(self.cash_bank[c], self.deposit_bank[member], share - tax)
                self._post(self.cash_bank[c], self._treasury_bank, tax)
                self._taxes[WAGE_TAX, node] += tax
                self._agent_member_income[member] += share
                self._flows[WAGES, node, self.home[member]] += share - tax
            self._coop_last_share[c] = share
            if share >= floor:
                self._coop_bad_months[c] = 0
            else:
                self._coop_bad_months[c] += 1
                if self._coop_bad_months[c] >= self.system.coop_exit_patience:
                    self._dissolve(c)
                    continue
            self._coop_quits(c)

    def _coop_quits(self, c: int) -> None:
        """Each member of co-op c but the head quits with probability `coop_quit_rate` (one
        uniform number per member, none at rate 0) and becomes unemployed. A co-op left with
        its head alone carries on."""
        staff = self._staff[c]
        if self._coop_quit_rate == 0.0 or not staff:
            return
        draws = self.rng.random(len(staff))
        leaving = [m for m, u in zip(staff, draws) if u < self._coop_quit_rate]
        for member in leaving:
            self._separation(member, "coop")  # members own their firm: no UI
            if self._search_on:
                self._reservation[member] = self._last_wage(c)
            self.employer[member] = -1
            staff.remove(member)

    def _state_month_end(self) -> None:
        """Month end, after clearing: each state firm with a surplus this month (revenue minus
        wages paid) sends floor(`state_payout_rate` * surplus) of its cash to the treasury."""
        num, den = self._state_payout
        for c in np.flatnonzero(self.firm_type == STATE):
            c = int(c)
            surplus = int(self._state_revenue[c]) - int(self._state_wages[c])
            if surplus <= 0:
                continue
            # Guard only: cash >= this month's revenue - wages = surplus.
            payout = min(num * surplus // den, int(self.firm_cash[c]))
            self.firm_cash[c] -= payout
            self.treasury += payout
            self._post(self.cash_bank[c], self._treasury_bank, payout)

    def _dissolve(self, head: int) -> None:
        """A co-op dissolves: every member is unemployed and its cash goes to the treasury."""
        for member in self._staff[head]:
            self._separation(member, "coop")  # members own their firm: no UI
            if self._search_on:
                self._reservation[member] = self._last_wage(head)
            self.employer[member] = -1
        self._staff[head] = []
        self._end_firm(head, "dissolved")

    def _state_wages_rule(self, a: int) -> None:
        """State firm a pays each employee the state wage from its cash, then may fire.

        At the month's first shortfall one uniform number decides the bailout: below
        `bailout_prob`, the treasury tops up every shortfall this month as far as it holds;
        otherwise none. A granted bailout counts as refused if the treasury has no coin at the
        first shortfall it is asked to cover (once some coins came, it stays a bailout). A wage
        still short is paid with the cash left (possibly 0). Then, only if this month's bailout
        was refused, staff above `_state_staff_cap` are fired, chosen uniformly. Under
        `monthly_payroll` it runs at the payroll slot and skips anyone a has already paid this
        month.
        """
        wage = self._state_wage
        paid = self._payroll_paid.setdefault(a, set()) if self.config.monthly_payroll else None
        for worker in [a, *self._staff[a]]:  # the manager first, then the staff
            if paid is not None:
                if worker in paid:
                    continue
                paid.add(worker)
            cash = int(self.firm_cash[a])
            if cash < wage:
                if self._bailout[a] == 0:
                    bailed = self.rng.random() < self.system.bailout_prob
                    self._bailout[a] = 1 if bailed else -1
                if self._bailout[a] > 0:
                    top_up = min(wage - cash, self.treasury)
                    self.treasury -= top_up
                    self.firm_cash[a] += top_up
                    self._post(self._treasury_bank, self.cash_bank[a], top_up)
                    self._bailouts += top_up
                    cash += top_up
                    if top_up:
                        self._bailout[a] = 2
                    elif self._bailout[a] == 1:  # granted, but no coin came: refused
                        self._bailout[a] = -1
            self._pay_wage(a, worker, min(wage, cash))
        if self._bailout[a] != -1:
            return
        staff = self._staff[a]
        u = len(staff) - max(self._state_staff_cap(a) - 1, 0)  # the manager stays
        if u <= 0:
            return
        chosen = [staff[i] for i in self.rng.choice(len(staff), size=u, replace=False)]
        for worker in chosen:
            self._fire(a, worker, "layoff")
