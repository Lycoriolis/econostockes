"""Profit and wealth taxes, death and inheritance, and pooled welfare for `Economy`."""

import math

import numpy as np

from econostockes.policy import (
    ESTATE_TAX,
    WEALTH_TAX,
    estate_tax,
    income_tax,
    wealth_tax,
    welfare_share,
)
from econostockes.system import COOPERATIVE


class _PolicyMixin:
    """Profit and wealth taxes, deaths with the estate tax, the reserve target and welfare."""

    def _profit_tax(self, owner: int, revenue: int) -> int:
        """Tax on this month's profit (revenue minus wages paid), capped at the revenue.
        Under `capital_enabled` (spec 4b-k) profit also deducts this month's wear (step 1c)
        and the firm interest the head paid last month (step 10 runs after clearing)."""
        if not self.policy.income_tax_on:
            return 0
        profit = revenue - int(self._agent_wages_paid[owner])
        if self._capital_on:
            profit -= int(self._wear_month[owner]) + int(self._firm_interest_last[owner])
        # Guard only: profit <= revenue and rates are at most 1, so the cap cannot bind.
        return min(income_tax(max(profit, 0), self.policy), revenue)

    def _wealth_tax_step(self) -> None:
        """Month end: each agent pays the wealth tax on its money to the treasury."""
        tax = wealth_tax(self.money, self.policy)
        self.money -= tax
        self.treasury += int(tax.sum())
        self._post_many(self.deposit_bank, self._treasury_bank, tax)
        self._taxes[WEALTH_TAX] += np.bincount(
            self.home, weights=tax, minlength=self.graph.n_nodes
        ).astype(np.int64)
        if self._coops_on:  # co-op reserves are wealth too; state cash is public, untaxed
            coops = np.flatnonzero(self.firm_type == COOPERATIVE)
            coop_tax = wealth_tax(self.firm_cash[coops], self.policy)
            self.firm_cash[coops] -= coop_tax
            self.treasury += int(coop_tax.sum())
            self._post_many(self.cash_bank[coops], self._treasury_bank, coop_tax)
            self._taxes[WEALTH_TAX] += np.bincount(
                self.home[coops], weights=coop_tax, minlength=self.graph.n_nodes
            ).astype(np.int64)

    def _die(self, agent: int) -> None:
        """One death: the bank's claim first (household credit on), then the estate tax to the
        treasury; a worker's job ends, the heir takes the slot.

        The heir keeps the home, the money left after tax and any employees, and so the firm,
        its type and its cash (and under `firm_types` its log type and its own-price window:
        they are the firm's, so nothing here touches them; plan B task 3; so does the
        owner's belief under `learning_exit`, task 4). Deaths run after clearing, so there are no goods on sale to
        inherit. With a bank the heir starts with no missed instalments and no ban. Under
        `occupational_founding` the heir draws its own h_i (`_firm_rng`; task 6).
        """
        if self._hh_credit_on:
            self._bank_claim_at_death(agent)
        for bank in self.banks:
            bank.hh_missed[agent] = 0
            bank.ban_until[agent] = 0
        tax = estate_tax(int(self.money[agent]), self.policy)
        self.money[agent] -= tax
        self.treasury += tax
        self._post(self.deposit_bank[agent], self._treasury_bank, tax)
        self._taxes[ESTATE_TAX, self.home[agent]] += tax
        if self.employer[agent] >= 0:
            self._fire(int(self.employer[agent]), agent, "death")
        # the heir is a new person: no unemployment insurance (preflight S3)
        self._ui_left[agent] = 0
        self._ui_amount[agent] = 0
        self._ui_base[agent] = 0
        self._arrears[agent] = False  # an unpaid wage dies with the worker
        self._paid_month[agent] = False  # the heir has been paid nothing
        if self._search_on:  # the heir has never been employed
            self._reservation[agent] = np.nan
            self._otj_pending[agent] = False
        if self._occupational_on:  # the heir's own h_i (task 6)
            self._owner_h[agent] = math.exp(math.log(self.survival.outside_h)
                                            + self.survival.h_dispersion
                                            * float(self._firm_rng.standard_normal()))
        self.generation[agent] += 1
        self._income_start[agent] = self.month + 1
        self._deaths += 1

    def _death_step(self) -> None:
        """Month end: each agent dies with probability `death_rate` (one draw per agent)."""
        dead = np.flatnonzero(self.rng.random(self.config.n_agents) < self.policy.death_rate)
        for agent in dead:
            self._die(int(agent))

    def _reserve_target(self) -> int:
        """Coins the treasury keeps back from welfare for bailouts: floor(state_reserve_share
        * total money); 0 when no state firm can exist."""
        if not self._state_on:
            return 0
        num, den = self._state_reserve
        return num * self.total_money() // den

    def _pay_welfare(self, eligible: np.ndarray) -> int:
        """Pay each eligible agent an equal whole share of the treasury above the reserve
        target; return coins paid."""
        n_eligible = int(np.count_nonzero(eligible))
        share, _ = welfare_share(max(self.treasury - self._reserve_target(), 0), n_eligible)
        self._welfare_share = share  # b, published at next month's 6c (Amendment 3)
        if share == 0:
            return 0
        self.money[eligible] += share
        self._agent_welfare[eligible] += share
        paid = share * n_eligible
        self.treasury -= paid
        self._post_many(self._treasury_bank, self.deposit_bank[eligible], share)
        self._welfare += np.bincount(
            self.home[eligible], minlength=self.graph.n_nodes
        ).astype(np.int64) * share
        return paid

    def _welfare_step(self) -> None:
        """Month end: the treasury pays out to everyone, or to those unemployed right now.
        Under `public_finance` unemployment insurance and assistance replace it
        (`_public_finance_step`)."""
        if self._pf_on:
            self._public_finance_step()
            return
        if self.policy.welfare_target == "all":
            eligible = np.ones(self.config.n_agents, dtype=bool)
        else:
            eligible = (self.employer < 0) & ~self._runs_firm
        self._pay_welfare(eligible)
