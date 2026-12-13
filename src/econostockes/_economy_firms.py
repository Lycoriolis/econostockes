"""Firm endings (closure, books, claims) and the small firm queries for `Economy`."""

import math

import numpy as np

from econostockes.bank import pro_rata_cuts
from econostockes.record import CAPITALISTS, UNEMPLOYED, WORKERS
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, PUBLIC, STATE


class _FirmsMixin:
    """Ends firms, pays their claims, and answers who runs, staffs and owns a firm."""

    def employees_of(self, agent: int) -> list[int]:
        return list(self._staff[agent])

    def class_of(self) -> np.ndarray:
        cls = np.full(self.config.n_agents, UNEMPLOYED, dtype=np.int64)
        cls[self.employer >= 0] = WORKERS
        cls[self._runs_firm] = CAPITALISTS  # a solo owner is a capitalist (preflight B1)
        # the public manager is a public employee, staffed or not (public finance task 3)
        cls[self.firm_type == PUBLIC] = WORKERS
        return cls

    @property
    def _runs_firm(self) -> np.ndarray:
        """Per agent: heads a firm that runs (preflight B1). `_firm_owner` ("has staff"), and
        under `working_owner` every capitalist head too, solo or not. Off, `_firm_owner`
        itself."""
        if not self._owner_on:
            return self._firm_owner
        return self._firm_owner | (self.firm_type == CAPITALIST)

    def _runs(self, head: int) -> bool:
        """`_runs_firm` for one head."""
        return bool(self._firm_owner[head]) or self._solo(head)

    def _solo(self, head: int) -> bool:
        """A solo (nonemployer) firm: a capitalist head with no staff under `working_owner`."""
        return (self._owner_on and self.firm_type[head] == CAPITALIST
                and not self._staff[head])

    def _producers(self, head: int) -> int:
        """The producers of `head`'s firm: its staff, plus the head in a co-op or state firm,
        and under `working_owner` in a capitalist firm (the working owner); 0 for no firm."""
        firm_type = int(self.firm_type[head])
        if firm_type in (NO_FIRM, PUBLIC):  # a public employer makes no goods (task 3)
            return 0
        head_works = firm_type in (COOPERATIVE, STATE) or (
            self._owner_on and firm_type == CAPITALIST)
        return len(self._staff[head]) + head_works

    def _owner_units(self, head: int) -> int:
        """Producers of capitalist `head` who are not hired: 1 for the working owner, else 0
        (`survival.wanted_staff`'s and `affordable_staff`'s `owner`)."""
        return int(self._owner_on and self.firm_type[head] == CAPITALIST)

    def _end_firm(self, head: int, cause: str = "last_worker") -> None:
        """The firm headed by `head`, now without staff, ends; its cash goes to the treasury,
        except a capitalist firm's under `firm_books`, which goes to its owner
        (`_end_books_firm`). When the capital config records, the exit is noted with its
        `cause` (`capital.EXIT_CAUSES`, or `capital.BOOK_EXIT_CAUSES` under
        `exit_rule="books"`) and the firm's founding month."""
        if self._capital_records:
            self._exits.append((head, int(self._founded_month[head]), self.month, cause,
                                int(self.firm_type[head])))
        if self._firm_credit_on and self._is_coop_debt(head):
            self._recover_coop_debt(head)
        lists = bool(self._vintages[head])
        if lists:
            self._retire_capital(head)  # listed on the used market
        if self._capital_on and (self._capital_pending[head] > 0
                                 or any(head in o for o in self._capital_orders)):
            self._orphaned.add(head)  # its units on order are listed at clearing
            lists = True
        books = self._books_firm(head)
        self._firm_owner[head] = False
        self.firm_type[head] = NO_FIRM
        self._dormant_months[head] = 0  # a firm founded again by this head starts afresh
        self._loss_months[head] = 0
        self._log_theta[head] = math.nan  # the type is the firm's (plan B task 3)
        self._customer_stock[head] = 0.0  # and so are its customers (task 5)
        self._clear_belief(head)  # and so is the owner's belief about it (task 4)
        if cause == "outside_option":
            self._learning_month += 1
        self._clear_wage_history(head)
        # Fractional output of an ending firm is dropped: it is not money, so conservation is
        # unaffected.
        if self._market_productivity is not None:
            self._dial_dropped[self.home[head]] += float(self.firm_carry[head])
        self.firm_carry[head] = 0.0
        self._wear_milli[head] = 0  # and so is the wear not yet booked
        self.firm_line[head] = 0  # a firm founded again this month gets no line
        if books:
            self._end_books_firm(head, cause, lists)
        else:
            # Asset lock: the firm's cash belongs to no person, so it goes to the treasury; so
            # do the bank shares the firm took in a bail-in (spec 4.7), at every bank.
            self.treasury += int(self.firm_cash[head])
            self._post(self.cash_bank[head], self._treasury_bank, self.firm_cash[head])
            if self._registers_on:
                for bank in self.banks:
                    bank.treasury_shares += int(bank.firm_shares[head])
                    bank.firm_shares[head] = 0
        self.firm_cash[head] = 0
        self.second_bank[head] = -1
        if self._deposit_rates_on:
            self._cash_milli[head] = 0
        if self._firm_credit_on:
            for bank in self.banks:
                bank.firm_milli[head] = 0
        self._coop_last_share[head] = 0
        self._coop_bad_months[head] = 0
        self._state_wages[head] = 0
        self.state_revenue_last[head] = 0
        self._state_revenue[head] = 0  # a re-founded firm of this head starts from nothing
        self._bailout[head] = 0

    def _end_books_firm(self, head: int, cause: str, lists: bool) -> None:
        """A capitalist firm under `firm_books` ends (preflight rulings B2 b, S3; spec 5b-k,
        layer 2 "Closure", "Limited liability"). Its cash pays each lender's claim pari passu
        (`_pay_firm_claims`): suspense + debt, plus any principal step 10 wrote off this month
        (a firm that defaulted closes the same month at 10b, and that claim is still the
        lender's: paid, it is a recovery); under `guarantee` the owner's money net of household
        debt (`_owner_net_money`, at least 0) then pays what is left the same way; the rest of
        the debt is written off at each lender (`_firm_default`, the head banned only for a
        distress cause). The principal written off this month and not recovered becomes the
        lender's claim on the firm's used lot when the firm lists one (`lists`; `_lot_claims`,
        recovered by `_pay_lot`). The remaining cash goes to the
        owner's money (`cash_bank` -> `deposit_bank`), not the treasury, and so do the firm's
        bank shares (to the owner's share register, at every bank); its draws, undrawn profit,
        injections and equity are cleared."""
        written = self._written_month.pop(head, {})  # step 10's default this month
        live = [b for b, bank in enumerate(self.banks)
                if bank.firm_debt[head] > 0 or bank.firm_suspense[head] > 0]
        lenders = sorted(set(live) | set(written))
        if lenders:
            self._pay_firm_claims(head, lenders, int(self.firm_cash[head]), True, written)
            if self.survival.guarantee:
                self._pay_firm_claims(head, lenders, max(self._owner_net_money(head), 0),
                                      False, written)
            ban = cause in ("distress_wage", "distress_loan")
            for b in live:
                bank = self.banks[b]
                if bank.firm_debt[head] > 0 or bank.firm_suspense[head] > 0:
                    self._firm_default(head, ban=ban, b=b)
                else:
                    bank.firm_milli[head] = 0  # a fraction of a coin of interest is dropped
            for b, coins in self._written_month.pop(head, {}).items():
                written[b] = written.get(b, 0) + coins
            if not any(bank.firm_debt[head] > 0 for bank in self.banks):
                self._owner_debt[head] = False
        if lists and any(c > 0 for c in written.values()):
            claims = self._lot_claims.setdefault(head, {})
            for b, coins in written.items():
                if coins > 0:
                    claims[b] = claims.get(b, 0) + coins
        cash = int(self.firm_cash[head])
        self.money[head] += cash
        self._post(self.cash_bank[head], self.deposit_bank[head], cash)
        self._cash_flow("to_owner", cash)
        self.firm_cash[head] = 0
        if self._registers_on:
            for bank in self.banks:
                bank.shares[head] += int(bank.firm_shares[head])
                bank.firm_shares[head] = 0
        for books in (self._undrawn, self._equity):
            books[head] = 0

    def _pay_firm_claims(self, head: int, lenders: list[int], funds: int, cash: bool,
                         written: dict[int, int]) -> None:
        """Pay up to `funds` coins of what `head`'s closing firm owes `lenders` (each: suspense
        + debt + `written`, the principal written off there this month), pari passu by claim
        (`pro_rata_cuts`), each part suspense first, then principal, then the written-off
        principal (`Bank.recover`, `written` cut in place): from the firm's cash (`cash`,
        booked "creditors") or from the owner's money (the guarantee, task 10)."""
        banks = [self.banks[b] for b in lenders]
        claims = np.array([int(bank.firm_suspense[head]) + int(bank.firm_debt[head])
                           + written.get(b, 0) for b, bank in zip(lenders, banks)],
                          dtype=np.int64)
        parts = pro_rata_cuts(min(funds, int(claims.sum())), claims)
        for b, bank, part in zip(lenders, banks, parts.tolist()):
            if part <= 0:
                continue
            if cash:
                self.firm_cash[head] -= part
                self._post(self.cash_bank[head], b, part)
                self._cash_flow("creditors", part)
            else:
                self.money[head] -= part
                self._post(self.deposit_bank[head], b, part)
            suspense = min(int(bank.firm_suspense[head]), part)
            principal = min(int(bank.firm_debt[head]), part - suspense)
            bank.firm_payment(head, 0, principal, suspense)
            recovered = part - suspense - principal
            if recovered:
                bank.recover(recovered)
                written[b] -= recovered
