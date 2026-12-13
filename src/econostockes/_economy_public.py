"""Public finance (UI, means-tested assistance, public employer, purchases) for `Economy`."""

import math
from collections import deque

import numpy as np

from econostockes.money import _exact_fraction
from econostockes.policy import WAGE_TAX, income_tax
from econostockes.public_finance import (
    BUDGET_MONTHS,
    annual_budget,
    assistance,
    budget_release,
    pro_rata,
    public_headcount,
)
from econostockes.record import PublicRecord
from econostockes.survival import posted_wage
from econostockes.system import CAPITALIST, NO_FIRM, PUBLIC


class _PublicFinanceMixin:
    """Unemployment insurance, assistance, public employer hiring/wages, and purchases."""

    def _init_public(self) -> None:
        """Public finance (tasks 2, 3; `policy.public_finance`). Off, draws nothing and spawns
        no generator. Per agent, int64: `_ui_left` the months of unemployment insurance still due,
        `_ui_amount` the monthly benefit and `_ui_base` the lost job's contracted gross wage it
        was set from (preflight S2), all 0 off. `_intake_window` (a deque) holds the last
        `BUDGET_MONTHS` monthly tax intakes, oldest first, pushed at step 16; `_budget()` is
        `annual_budget` of it plus the release of the treasury balance (`_budget_release()`,
        spec Amendment 1). `_pub_assist` is the assistance level fixed at 6c;
        `_entitlements_last` the UI and assistance paid at the last step 16 (for task 3's
        hiring at 6c); `_public_month` this month's figures for `PublicRecord`.

        The public employer (task 3): under the switch `_public_rng` is spawned from the
        economy's generator (which spawning leaves as it was), after every other generator,
        and is the only source of the new draws; off it is None and nothing is drawn. One
        manager per node is drawn uniformly from the node's residents by it
        (`_public_head[node]`, -1 for a node without residents); it heads a firm of type
        `PUBLIC` with no cash and no goods, and is itself a public employee. `_public_wage`
        starts at `posted_wage(1, average_wage)` and is reset each January from
        `_public_wage_window`, the private mean posted wage (`_mean_posted`) pushed at each
        6c (preflight S10).

        Government purchases (task 4): `_purchases_next` the coins set aside at step 16 for the
        next step 9; `_gov_spent` (K,) this month's purchases waiting at each node's market
        (apart from the households' `_spenders`); `_gov_cleared` (K,) those spent at markets
        with goods; `_purchases_month` the coins paid at step 9 and refunded at clearing;
        `_capwage_tax` the wage tax withheld this month on capitalist wages (preflight S7). All
        stay 0 off."""
        n = self.config.n_agents
        k = self.graph.n_nodes
        self._pf_on = self.policy.public_finance
        self._ui_left = np.zeros(n, dtype=np.int64)
        self._ui_amount = np.zeros(n, dtype=np.int64)
        self._ui_base = np.zeros(n, dtype=np.int64)
        # the monthly tax intakes, oldest first (`annual_budget` reads the last 12)
        self._intake_window: deque[int] = deque(maxlen=BUDGET_MONTHS)
        self._pub_assist = 0
        self._entitlements_last = 0
        self._public_month = dict.fromkeys(
            ("ui_paid", "assistance_paid", "shortfall", "ui_recipients", "assist_recipients",
             "intake", "public_wages", "ui_base_paid", "ui_tax", "ui_base_net_paid",
             "budget_release"), 0)
        for key in ("public_wages_by_node", "ui_by_node", "assistance_by_node"):
            self._public_month[key] = np.zeros(k, dtype=np.int64)
        self._public_month["transfers"] = self._public_month["nonowner_taxes"] = 0
        self._public_hires = 0  # hires into public employers this month (fix round 1)
        self._public_head = np.full(k, -1, dtype=np.int64)
        self._public_wage = posted_wage(1.0, self.config.average_wage)
        self._public_wage_window: deque[float] = deque(maxlen=BUDGET_MONTHS)
        # public vacancies per node posted at this month's 6c (for `PublicRecord`)
        self._public_vacancies = np.zeros(k, dtype=np.int64)
        self._public_rng: np.random.Generator | None = None
        self._purchases_next = 0
        self._gov_spent = np.zeros(k, dtype=np.int64)
        self._gov_cleared = np.zeros(k, dtype=np.int64)
        self._purchases_month = {"paid": 0, "refunded": 0}
        self._capwage_tax = 0
        if not self._pf_on:
            return
        self._public_rng = self.rng.spawn(1)[0]
        for node in range(k):
            residents = np.flatnonzero(self.home == node)
            if len(residents) == 0:
                continue
            head = int(residents[self._public_rng.integers(len(residents))])
            self._public_head[node] = head
            self.firm_type[head] = PUBLIC

    def _public_finance_step(self) -> None:
        """Step 16 under `public_finance` (preflight B2, B3), in place of pooled welfare, before
        17c's settlement. One list of dues, one split, then the payments:

        1. the dues: each UI recipient's `_ui_amount` (no job, no firm, `_ui_left` > 0), then
           each assistance recipient's level (`_assist_eligible`, read before any UI month is
           counted down, so no one gets both), then the public payroll (task 3, preflight
           B2/B3): `_public_wage` for each public employee, the manager included, not already
           paid a wage this month by another employer (`_hire`'s mark);
        2. available = max(treasury - `_reserve_target()`, 0). Every due is paid in full when
           they fit, otherwise one joint `pro_rata` split (floors only; the leftover coins stay
           in the treasury, preflight S6); shortfall = dues - paid. The annual budget does not
           cap these entitlements: it governs only the discretionary spending (tasks 3, 4);
        3. each UI recipient's `_ui_left` falls by 1, even when its payment was cut. Public
           wages are paid from the treasury and taxed like any wage (`_pay_public_wages`);
           where a public employer's payroll was cut, its staff above floor(payroll paid /
           `_public_wage`) + its staff not due this month positions (the manager one of
           them, and always kept, even unpaid) are laid off, chosen by `_public_rng` (`_fire`
           kind "layoff": unemployment insurance from the next step 16). A short public wage
           sets no arrears;
        4. UI is taxed as income like a wage (ruling N2: `income_tax`, booked as wage tax at
           the recipient's node), assistance is untaxed; both count in `welfare` and
           `agent_welfare` gross;
        5. this month's tax intake (`_taxes` of every kind, the UI tax just booked included,
           plus the banks' tax, preflight S4) is pushed into `_intake_window`; the payments
           read no budget, so pushing it after them changes only that the UI tax counts;
        6. the entitlements paid are published (`_entitlements_last`);
        7. the purchases for the next step 9 are set aside (task 4, preflight B3; spec
           Amendment 1): `_purchases_next` = min(max(`_budget()` - entitlements paid - public
           wages paid, 0) + the purchases refunded at this month's clearing, max(treasury -
           `_reserve_target()`, 0)). `_budget()` includes the release of the treasury balance
           (`_budget_release()`, read here after the payments); a refunded purchase is an
           unspent appropriation carried forward, so it is spent again and does not pile up in
           the treasury. The coins stay in the treasury until then (`_public_purchases`).
        Draws nothing. The treasury never goes below the reserve target, nor below 0."""
        seekers = (self.employer < 0) & (self.firm_type == NO_FIRM)
        ui_idx = np.flatnonzero(seekers & (self._ui_left > 0))
        as_idx = np.flatnonzero(self._assist_eligible())
        level = int(self._pub_assist)
        positions = self._public_positions()
        pw_idx = np.array([a for _, ps in positions for a in ps], dtype=np.int64)
        wage = int(self._public_wage)
        dues = np.concatenate([self._ui_amount[ui_idx],
                               np.full(len(as_idx), level, dtype=np.int64),
                               np.full(len(pw_idx), wage, dtype=np.int64)])
        available = max(int(self.treasury) - self._reserve_target(), 0)
        paid = pro_rata(dues, available)
        n_ui, n_as = len(ui_idx), len(as_idx)
        ui_paid, as_paid = paid[:n_ui], paid[n_ui:n_ui + n_as]
        pw_paid = paid[n_ui + n_as:]
        self._ui_left[ui_idx] -= 1
        ui_tax = self._income_taxes(ui_paid)
        ui_by_node = self._pay_transfers(ui_idx, ui_paid, ui_tax)
        as_by_node = self._pay_transfers(as_idx, as_paid, np.zeros(len(as_idx), dtype=np.int64))
        pw_tax = self._income_taxes(pw_paid)
        by_node = self._pay_public_wages(pw_idx, pw_paid, pw_tax)
        self._public_layoffs(positions, pw_paid, wage)
        intake = int(self._taxes.sum()) + sum(int(bank.month.bank_tax) for bank in self.banks)
        self._intake_window.append(intake)
        self._entitlements_last = int(ui_paid.sum()) + int(as_paid.sum())
        pw = int(pw_paid.sum())
        release = self._budget_release()
        carried = int(self._purchases_month["refunded"])  # C1: carried forward, spent again
        self._purchases_next = min(
            max(self._budget() - self._entitlements_last - pw, 0) + carried,
            max(int(self.treasury) - self._reserve_target(), 0))
        bases = self._ui_base[ui_idx]  # the recipients' bases (task 6)
        self._public_month = {
            "ui_paid": int(ui_paid.sum()),
            "assistance_paid": int(as_paid.sum()),
            "shortfall": int(dues.sum()) - int(paid.sum()),
            "ui_recipients": len(ui_idx),
            "assist_recipients": len(as_idx),
            "intake": intake,
            "public_wages": pw,
            "public_wages_by_node": by_node,
            "ui_by_node": ui_by_node,
            "assistance_by_node": as_by_node,
            "budget_release": release,
            "transfers": self._entitlements_last,
            "nonowner_taxes": self._capwage_tax + int(ui_tax.sum()) + int(pw_tax.sum()),
            # the recipients' wage bases (task 6, preflight S8): never `_ui_base` of agents
            # without a spell, which a hire leaves stale
            "ui_base_paid": int(bases.sum()),
            "ui_tax": int(ui_tax.sum()),
            "ui_base_net_paid": int(bases.sum()) - int(self._income_taxes(bases).sum()),
        }

    def _public_purchases(self) -> None:
        """Step 9 under `public_finance`, just before clearing (task 4; preflight B3, S6): the
        purchases G = min(`_purchases_next`, max(treasury - `_reserve_target()`, 0)), re-capped
        because bailouts and issuance may have drawn on the treasury since step 16. Node k's
        share is floor(G x residents of k / N) (floors only: the leftover coins, fewer than K,
        stay in the treasury); it is debited from the treasury, posted from the treasury's bank
        to the CB as household spending is, and added to the node's spending (`_spent`) apart
        from the households' (`_gov_spent`, not `_spenders`). Clearing then sets prices and
        appeal shares from the total; at a node without goods the share returns to the
        treasury (`_clear_markets`). Draws nothing."""
        k = self.graph.n_nodes
        self._gov_cleared = np.zeros(k, dtype=np.int64)
        g = min(int(self._purchases_next), max(int(self.treasury) - self._reserve_target(), 0))
        pop = np.bincount(self.home, minlength=k).astype(np.int64)
        shares = g * pop // self.config.n_agents
        paid = int(shares.sum())
        self._purchases_month = {"paid": paid, "refunded": 0}
        self._gov_spent[:] = shares
        if paid == 0:
            return
        self._spent += shares
        self.treasury -= paid
        self._post(self._treasury_bank, self._cb_bank, paid)

    def _income_taxes(self, gross: np.ndarray) -> np.ndarray:
        """`income_tax` of each amount (all 0 without an income tax)."""
        if not self.policy.income_tax_on:
            return np.zeros(len(gross), dtype=np.int64)
        return np.array([income_tax(int(x), self.policy) for x in gross], dtype=np.int64)

    def _public_positions(self) -> list[tuple[int, list[int]]]:
        """Per node with a public employer, (its manager, the public employees due a wage at
        this step 16): the manager first, then its staff not already paid a wage this month by
        another employer (`_payroll_paid`, marked by `_hire`; one month's work, one wage)."""
        out = []
        for head in self._public_head.tolist():
            if head < 0:
                continue
            done = self._payroll_paid.get(head, set())
            out.append((head, [head, *(w for w in self._staff[head] if w not in done)]))
        return out

    def _pay_public_wages(self, idx: np.ndarray, gross: np.ndarray, tax: np.ndarray) -> np.ndarray:
        """The treasury pays the public wage `gross` to each employee of `idx`, less `tax`
        withheld, which stays in the treasury. As for the transfers (`_pay_transfers`), the
        payer is no node's resident, so the per-node identity reads the gross wage as an inflow
        at the employee's home (returned per node, `PublicRecord.public_wages_by_node`) and
        its tax as wage tax leaving that node; no `flows[WAGES]` is booked (fix round 1). A
        public wage is no capitalist wage (not in the pool, `wage_bill` or the manager's
        `agent_wages_paid`); it is the employee's wage income (`agent_wage_income`, gross)."""
        k = self.graph.n_nodes
        keep = gross > 0
        idx, gross, tax = idx[keep], gross[keep], tax[keep]
        if len(idx) == 0:
            return np.zeros(k, dtype=np.int64)
        net = gross - tax
        self.money[idx] += net
        self._agent_wage_income[idx] += gross
        self._paid_month[idx] = True
        self.treasury -= int(net.sum())
        self._post_many(self._treasury_bank, self.deposit_bank[idx], net)
        self._taxes[WAGE_TAX] += np.bincount(self.home[idx], weights=tax,
                                             minlength=k).astype(np.int64)
        return np.bincount(self.home[idx], weights=gross, minlength=k).astype(np.int64)

    def _public_layoffs(self, positions: list[tuple[int, list[int]]], paid: np.ndarray,
                        wage: int) -> None:
        """An unpayable public payroll (preflight B2; fix round 1 ruling; final-review Minor
        1): at each public employer whose payroll was cut (paid less than `wage` x its
        positions due), the payable positions are floor(payroll paid there / `wage`) plus the
        staff not due this month (hired after another employer paid them: they cost nothing
        now), at least 1. Every staff member counts against them, and the staff above them are
        laid off, chosen uniformly among all staff by `_public_rng` (`_fire` kind "layoff").
        So a shortfall of a few coins lays off at most one person per node. The manager is
        always kept, even when its own wage went unpaid (a payroll of 0): it is a public
        employee that can never search, quit or be laid off (preflight S1)."""
        start = 0
        for head, due in positions:
            got = int(paid[start:start + len(due)].sum())
            start += len(due)
            if got >= wage * len(due):
                continue  # paid in full: no layoff, whatever the target (a hiring freeze)
            staff = list(self._staff[head])
            not_due = 1 + len(staff) - len(due)  # positions: the manager and its staff
            u = 1 + len(staff) - max(got // wage + not_due, 1)
            if u <= 0:
                continue
            pick = self._public_rng.choice(len(staff), size=u, replace=False)
            for worker in [staff[i] for i in sorted(pick.tolist())]:
                self._fire(head, worker, "layoff")

    def _pay_transfers(self, idx: np.ndarray, gross: np.ndarray, tax: np.ndarray) -> np.ndarray:
        """The treasury pays `gross` to each agent of `idx`, less `tax` withheld (it stays in
        the treasury, booked as wage tax at the agent's node, which keeps the per-node identity:
        welfare in, tax out). Returns the gross paid per home node, int64 `(K,)`."""
        k = self.graph.n_nodes
        keep = gross > 0
        idx, gross, tax = idx[keep], gross[keep], tax[keep]
        if len(idx) == 0:
            return np.zeros(k, dtype=np.int64)
        net = gross - tax
        self.money[idx] += net
        self._agent_welfare[idx] += gross
        self.treasury -= int(net.sum())
        self._post_many(self._treasury_bank, self.deposit_bank[idx], net)
        by_node = np.bincount(self.home[idx], weights=gross, minlength=k).astype(np.int64)
        self._welfare += by_node
        self._taxes[WAGE_TAX] += np.bincount(self.home[idx], weights=tax,
                                             minlength=k).astype(np.int64)
        return by_node

    def _assist_eligible(self) -> np.ndarray:
        """Per agent, whether it qualifies for assistance now: no job, no firm (a dormant head
        has one), no unemployment insurance left, and money below `assist_asset_test` x the
        level fixed at 6c (`_pub_assist`). The test reads gross money, not money net of
        household debt (preflight N10). None qualifies at a level of 0."""
        return ((self.employer < 0) & (self.firm_type == NO_FIRM) & (self._ui_left == 0)
                & (self.money < self.policy.assist_asset_test * int(self._pub_assist)))

    def _budget(self) -> int:
        """The monthly budget B (spec Amendment 1): `public_finance.annual_budget` of
        `_intake_window`, the floored mean of the monthly tax intakes over the last 12 months
        (fewer early on, 0 before the first push at month 0's step 16), plus the release of
        the treasury balance, `_budget_release()`. It reads the treasury when called: the
        hiring payroll budget at 6c and the purchases set aside at step 16 read it then."""
        return annual_budget(self._intake_window) + self._budget_release()

    def _budget_release(self) -> int:
        """The release term of the budget (spec Amendment 1): floor(max(treasury -
        `_reserve_target()`, 0) x `budget_release`), so a balance above the month's needs is
        spent down (by about 1/36 a month at the default) and the treasury does not hoard."""
        return budget_release(int(self.treasury) - self._reserve_target(),
                              self.policy.budget_release)

    def _wbar_all(self) -> float:
        """The economy-wide staff-weighted mean posted wage the assistance level (and, in task
        5, the outside option) is built from (preflight S5, S10): the staff of capitalist firms
        at their posted wages and the public employees, managers included, at `_public_wage`.
        The spec's "mean posted wage over private and public vacancies" is read as the posted
        wages of both. Not `_mean_posted`, which feeds the private wage rules and the public
        wage itself. NaN with no one employed."""
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & self._firm_owner)
        total = sum(len(self._staff[h]) * self._posted(int(h)) for h in heads.tolist())
        count = sum(len(self._staff[h]) for h in heads.tolist())
        for head in self._public_head.tolist():
            if head >= 0:
                total += (len(self._staff[head]) + 1) * int(self._public_wage)
                count += len(self._staff[head]) + 1
        return total / count if count else math.nan

    def _public_january(self) -> None:
        """Step 2 under `public_finance` (preflight S10, N4): each January from month 12 on
        (step 2's rule) the public wage becomes `posted_wage`(the mean of
        `_public_wage_window` / `average_wage`, `average_wage`), the mean capitalist posted
        wage over the last 12 months (staff-weighted monthly means, averaged); an empty window
        keeps the wage. Before the first January it is ⟨w⟩ rounded, set at init."""
        t = self.month
        if t < 12 or t % 12 or not self._public_wage_window:
            return
        mean = sum(self._public_wage_window) / len(self._public_wage_window)
        avg = self.config.average_wage
        self._public_wage = posted_wage(mean / avg, avg)

    def _public_target(self, node: int) -> int:
        """The public employees `node`'s employer is to have, its manager included (preflight
        B3): the payroll budget `public_wage_share` x max(B - the entitlements paid at the
        last step 16, 0), its share by the node's residents over N (floors only, preflight
        S6), afforded at `_public_wage` (`public_headcount`). 0 while B is 0 (month 0)."""
        free = max(self._budget() - int(self._entitlements_last), 0)
        share = _exact_fraction(self.policy.public_wage_share)
        payroll = share.numerator * free // share.denominator
        residents = int(np.count_nonzero(self.home == node))
        return public_headcount(payroll * residents // self.config.n_agents,
                                int(self._public_wage))

    def _public_vacancy_step(self) -> None:
        """Step 6c under `public_finance`, after the private vacancies (preflight B3, S10): the
        private mean posted wage (`_mean_posted`, skipped with no staffed firm) joins
        `_public_wage_window`; each public employer's target (`_public_target`) becomes its
        `_vacancy_target`, so `_vacancies` gives max(target - manager - staff, 0) and its
        vacancies join the search's tickets at the public wage. Above target nobody is laid
        off (a hiring freeze): staff leave only by their own moves, foundings and deaths.
        Public vacancies are not in `_vacancies_start` (the private record, preflight N14);
        they are kept per node for `PublicRecord`. Draws nothing."""
        w = self._mean_posted()
        if w is not None:
            self._public_wage_window.append(float(w))
        self._public_vacancies[:] = 0
        for node, head in enumerate(self._public_head.tolist()):
            if head < 0:
                continue
            self._vacancy_target[head] = self._public_target(node)
            self._public_vacancies[node] = self._vacancies(head)

    def _publish_assist(self) -> None:
        """Step 6c, after the wage changes and layoffs (preflight S10): the assistance level
        paid at this month's step 16, `assistance` of the net (`_after_tax`) `_wbar_all`, 0
        when it is NaN."""
        w = self._wbar_all()
        net = math.nan if math.isnan(w) else self._after_tax(w)
        self._pub_assist = assistance(net, self.policy.assist_share)

    def _public_record(self) -> PublicRecord:
        """This month's `PublicRecord`: UI, assistance and the public payroll paid at step 16,
        the budget in force after this month's push, the public employees (managers
        included) at month end and the public vacancies posted at 6c; the purchases paid at
        step 9, refunded at clearing and spent per node, and those set aside at step 16 for
        next month (task 4)."""
        k = self.graph.n_nodes
        m = self._public_month
        staff = np.zeros(k, dtype=np.int64)
        for node, head in enumerate(self._public_head.tolist()):
            if head >= 0:
                staff[node] = len(self._staff[head]) + 1
        return PublicRecord(
            ui_paid=m["ui_paid"],
            assistance_paid=m["assistance_paid"],
            public_wages=m["public_wages"],
            purchases_paid=self._purchases_month["paid"],
            purchases_set_aside=int(self._purchases_next),
            shortfall=m["shortfall"],
            budget=self._budget(),
            ui_recipients=m["ui_recipients"],
            assist_recipients=m["assist_recipients"],
            public_employees=int(staff.sum()),
            ui_months_left=self._ui_left.copy(),
            public_staff_by_node=staff,
            purchases_by_node=self._gov_cleared.copy(),
            intake=m["intake"],
            public_vacancies=int(self._public_vacancies.sum()),
            public_vacancies_by_node=self._public_vacancies.copy(),
            public_wages_by_node=m["public_wages_by_node"].copy(),
            public_hires=self._public_hires,
            purchases_refunded=self._purchases_month["refunded"],
            transfers=m["transfers"],
            nonowner_taxes=m["nonowner_taxes"],
            ui_base_paid=m["ui_base_paid"],
            ui_tax=m["ui_tax"],
            ui_base_net_paid=m["ui_base_net_paid"],
            budget_release_paid=m["budget_release"],
            ui_by_node=m["ui_by_node"].copy(),
            assistance_by_node=m["assistance_by_node"].copy(),
        )
