"""Multi-bank books, choice, pricing, deposit rates, DGS, resolution, and settlement."""

import math
from collections import deque
from fractions import Fraction

import numpy as np

from econostockes._economy_constants import (
    _AGENT_ACCOUNT,
    _CLASS_HAZARD_MONTHS,
    _COOP_ACCOUNT,
    _NO_LIMIT,
    _PAYOUT_HISTORY_MONTHS,
    _YOUNG_FIRM_MONTHS,
)
from econostockes.bank import Bank, pro_rata_cuts
from econostockes.bank_choice import (
    assign_initial_banks,
    bank_footprints,
    bank_utility,
    choice_probabilities,
    perceived_pd,
    reachable_banks,
    sample_candidates,
    uninsured_share,
)
from econostockes.banking import REVIEW_TRIGGERS
from econostockes.books import BankBooks
from econostockes.dgs import GuaranteeFund, bail_in_cuts, insured, risk_multiplier
from econostockes.money import (
    INVESTOR_BUFFER_MONTHS,
    INVESTOR_WINDOW_MONTHS,
    _exact_fraction,
    investors_buy,
    monthly_rate_ppb,
)
from econostockes.policy import income_tax
from econostockes.system import CAPITALIST, COOPERATIVE, STATE


class _BankingMixin:
    """Per-bank accounts, choice/reviews, reserve postings, DGS, bail-in, and investors."""

    def _init_banks(self) -> None:
        """The banks' books (module docstring, "Several banks"). With one bank (or none) every
        account is at bank 0 and nothing is drawn; with several, `_bank_rng` is spawned from
        the economy's generator (which spawning leaves as it was) and each agent starts at a
        bank drawn uniformly among those reachable from its home node. Founding capital is
        floor(`bank_equity_init` x D_b(0)) per bank, D_b the bank's deposits."""
        n = self.config.n_agents
        banking = self.banking
        self.deposit_bank = np.zeros(n, dtype=np.int64)
        self.cash_bank = np.zeros(n, dtype=np.int64)
        self._bank_rng: np.random.Generator | None = None
        self.bank_footprints: tuple[np.ndarray, ...] = ()
        self.reachable_banks: tuple[np.ndarray, ...] = ()
        self.banks: list[Bank] = []
        self.bank: Bank | None = None
        self._books: BankBooks | None = None
        self._cb_bank = 0  # the central bank's index in the books (B); 0 without a bank
        self._treasury_bank = 0  # the treasury's bank: the CB under `treasury_at_cb`, else 0
        self._banks_record_on = not banking.is_default
        self._cover = banking.deposit_cover if banking.dgs_enabled else 0
        self.first_bank = self.deposit_bank.copy()
        if not self.money_config.bank_enabled:
            self._init_bank_choice()
            self._init_bank_pricing()
            return
        if banking.n_banks > 1 or banking.deposit_rates:
            self._bank_rng = self.rng.spawn(1)[0]
        if banking.n_banks > 1:
            self.bank_footprints = bank_footprints(
                self.graph, banking.n_banks, banking.bank_footprints, banking.n_national_banks
            )
            self.reachable_banks = reachable_banks(self.graph, self.bank_footprints)
            self.deposit_bank = assign_initial_banks(
                self.home, self.reachable_banks, self._bank_rng
            )
            self.first_bank = self.deposit_bank.copy()
        init = _exact_fraction(self.money_config.bank_equity_init)
        self.banks = [
            Bank(math.floor(init * int(d)), n, deposits=int(d))
            for d in self.deposits_by_bank(banking.n_banks)
        ]
        if len(self.banks) == 1:
            self.bank = self.banks[0]
        self._books = BankBooks(self.banks, net=banking.clearing_enabled)
        self._cb_bank = self._books.cb
        self._treasury_bank = self._cb_bank if banking.treasury_at_cb else 0
        if banking.dgs_enabled:
            self.fund = GuaranteeFund(len(self.banks))
        self._init_bank_choice()
        self._init_bank_pricing()

    def _init_bank_pricing(self) -> None:
        """State of main-bank pricing and deposit rates (layer 2, module docstring "Pricing
        and deposit rates"); drawing nothing here."""
        n = self.config.n_agents
        banking = self.banking
        self._pricing_on = bool(self.banks) and banking.main_bank_pricing
        # Per month, the last 12: (young loan-months, young defaults, old loan-months, old
        # defaults); this month's loan-months by class, and each head's class at step 10.
        self._hazard_window: deque[tuple[int, int, int, int]] = deque(
            maxlen=_CLASS_HAZARD_MONTHS)
        self._loan_months = (0, 0)
        self._young = np.zeros(n, dtype=bool)
        self._deposit_rates_on = bool(self.banks) and banking.deposit_rates
        # Milli-coins of deposit interest carried per account: agents' money, firm cash, and
        # the treasury's when it banks at bank 0.
        self._deposit_milli = np.zeros(n, dtype=np.int64)
        self._cash_milli = np.zeros(n, dtype=np.int64)
        self._treasury_milli = 0
        if self._deposit_rates_on:
            start = banking.deposit_rate_init * self.money_config.policy_rate
            for bank in self.banks:
                bank.deposit_rate = start

    def _init_bank_choice(self) -> None:
        """State of the reviews (layer 2, module docstring "Bank choice"); live only with
        `bank_choice_enabled` and several banks, and drawing nothing here."""
        n = self.config.n_agents
        banking = self.banking
        self._choice_on = banking.bank_choice_enabled and len(self.banks) > 1
        # Per kind of account, trigger and slot: triggered this month, reviewing next month.
        self._triggers = np.zeros((2, len(REVIEW_TRIGGERS), n), dtype=bool)
        self._trigger_on = {t: self._choice_on and t in banking.review_triggers
                            for t in REVIEW_TRIGGERS}
        # The month's reviews, those a trigger caused (by trigger), and the switches.
        self._reviews = self._hh_switches = self._firm_switches = 0
        self._trigger_reviews = np.zeros(len(REVIEW_TRIGGERS), dtype=np.int64)
        # Per bank: the payout of each of the last 24 months (ruling S10).
        self._payouts = [deque(maxlen=_PAYOUT_HISTORY_MONTHS) for _ in self.banks]
        # Per (bank, node): the bank has a branch at the node.
        self._bank_at_node = np.zeros((len(self.bank_footprints), self.graph.n_nodes),
                                      dtype=bool)
        for b, nodes in enumerate(self.bank_footprints):
            self._bank_at_node[b, nodes] = True

    def _post(self, payer: int, payee: int, coins: int) -> None:
        """A payment between accounts at banks `payer` and `payee` (the CB is `_books.cb`);
        nothing without a bank."""
        if self._books is not None:
            self._books.post(int(payer), int(payee), int(coins))

    def _post_many(self, payers, payees, coins) -> None:
        """The array form of `_post`; nothing without a bank."""
        if self._books is not None:
            self._books.post_many(payers, payees, coins)

    def _cash_or_deposit_bank(self, head: int, in_cash: bool) -> int:
        """The bank of a firm's cash (`in_cash`) or of the head's own money."""
        return int(self.cash_bank[head] if in_cash else self.deposit_bank[head])

    def bank_identity_gaps(self) -> np.ndarray:
        """Per bank R + L - D - A - E (`BankBooks.gaps`); all 0 when the books are right."""
        if self._books is None:
            return np.zeros(0, dtype=np.int64)
        return self._books.gaps(self.deposits_by_bank())

    def deposits_by_bank(self, n_banks: int | None = None) -> np.ndarray:
        """D_b per bank: the money of agents banking at b, the cash of firm heads whose cash
        bank is b, and the treasury at bank 0 unless it is at the central bank."""
        n_banks = len(self.banks) if n_banks is None else n_banks
        out = np.zeros(n_banks, dtype=np.int64)
        np.add.at(out, self.deposit_bank, self.money)
        np.add.at(out, self.cash_bank, self.firm_cash)
        if n_banks and not self.banking.treasury_at_cb:
            out[0] += self.treasury
        return out

    def _main_bank(self, head: int) -> int:
        """The bank a firm borrows from: a co-op's or state firm's cash bank (a capitalist
        firm's under `firm_books`), otherwise the head's own deposit bank."""
        if self.firm_type[head] in (COOPERATIVE, STATE) or self._books_firm(head):
            return int(self.cash_bank[head])
        return int(self.deposit_bank[head])

    def _household_debt(self, agent: int) -> int:
        """Household debt (principal + suspense) at every bank."""
        return sum(bank.household_debt(agent) for bank in self.banks)

    def _household_debts(self) -> np.ndarray:
        debts = np.zeros(self.config.n_agents, dtype=np.int64)
        for bank in self.banks:
            debts += bank.household_debts()
        return debts

    def _instalments_due(self, agent: int) -> int:
        return sum(bank.instalments_due(agent) for bank in self.banks)

    def _has_hh_loan(self, agent: int) -> bool:
        return any(agent in bank.hh_loans for bank in self.banks)

    def _banned(self, agent: int) -> bool:
        """Barred from credit at any bank."""
        return any(bank.banned(agent, self.month) for bank in self.banks)

    def _firm_owed(self, head: int) -> int:
        """What the firm owes at every bank: debt plus suspense."""
        return sum(int(bank.firm_debt[head]) + int(bank.firm_suspense[head])
                   for bank in self.banks)

    def _exposure(self, b: int, slot: int) -> int:
        """Bank `b`'s claims on one borrower: the slot's firm debt and suspense and its
        household debt (principal + suspense) there."""
        bank = self.banks[b]
        return (int(bank.firm_debt[slot]) + int(bank.firm_suspense[slot])
                + bank.household_debt(slot))

    def _exposure_room(self, b: int, slot: int) -> int:
        """What bank `b` may still lend to one borrower under the large-exposure cap (spec
        4b-e): max(floor(cap x max(E_b, 0)) - `_exposure`, 0); `_NO_LIMIT` without a cap."""
        if self._exposure_cap is None:
            return _NO_LIMIT
        cap = self._exposure_cap  # an exact fraction: its floor in whole numbers
        limit = cap.numerator * max(int(self.banks[b].equity), 0) // cap.denominator
        return max(limit - self._exposure(b, slot), 0)

    def _firm_debt_total(self) -> np.ndarray:
        """Per head, the principal owed at every bank."""
        total = np.zeros(self.config.n_agents, dtype=np.int64)
        for bank in self.banks:
            total += bank.firm_debt
        return total

    def _lenders_of(self, agent: int) -> list[int]:
        """The banks holding household loans of `agent`: its own deposit bank first, then the
        others in index order (ruling S9; its own bank debits the account directly)."""
        own = int(self.deposit_bank[agent])
        order = [own, *(b for b in range(len(self.banks)) if b != own)]
        return [b for b in order if agent in self.banks[b].hh_loans]

    def _set_trigger(self, kind: int, trigger: str, slot: int) -> None:
        """Mark account (`kind`, `slot`) to review next month for `trigger`, if that trigger is
        on (`review_triggers`) and bank choice is live; otherwise nothing."""
        if self._trigger_on[trigger]:
            self._triggers[kind, REVIEW_TRIGGERS.index(trigger), slot] = True

    def _set_trigger_at_bank(self, trigger: str, b: int) -> None:
        """Mark every account at bank `b` (agents' money, co-op cash, and capitalist firm cash
        under `firm_books`) for `trigger`."""
        if self._trigger_on[trigger]:
            t = REVIEW_TRIGGERS.index(trigger)
            self._triggers[_AGENT_ACCOUNT, t] |= self.deposit_bank == b
            coops = self._cash_accounts() & (self.cash_bank == b)
            self._triggers[_COOP_ACCOUNT, t] |= coops

    def _firm_account(self, head: int) -> int:
        """The kind of account whose bank is the firm's main bank: a co-op's cash (a capitalist
        firm's cash under `firm_books`), otherwise the head's own money."""
        if self.firm_type[head] == COOPERATIVE or self._books_firm(head):
            return _COOP_ACCOUNT
        return _AGENT_ACCOUNT

    def _deposit_rates(self) -> np.ndarray:
        """Each bank's annual deposit rate (0 for every bank while `deposit_rates` is off)."""
        return np.array([bank.deposit_rate for bank in self.banks], dtype=float)

    def _perceived_pds(self) -> np.ndarray:
        """Each bank's perceived PD from its public figures: `perceived_pd` of its 12-month cash
        profit and its equity at the window's start (the investors' windows)."""
        return np.array([perceived_pd(sum(bank.profit_window), bank.equity_window_start)
                         for bank in self.banks])

    def _bank_review_step(self) -> None:
        """Step 1b (bank choice on, several banks): reviews, then January's dividend check.

        One `_bank_rng.random(N)` for the agents' accounts and one for the co-ops' cash: an
        account reviews if its draw is below its hazard, or a trigger marked it last month. The
        hazard is `firm_review_hazard` for a capitalist head with staff (the firm's working
        account) and a live co-op's cash, `hh_review_hazard` for every other agent.
        Reviewers go in index order, agents first, each by `_review_account`. Then, in January,
        every account at a bank whose last-12-month payout is 0 after a positive previous 12
        months (a suspension, ruling S10) is marked `dividend_cut` for next month."""
        if not self._choice_on:
            return
        cfg = self.banking
        n = self.config.n_agents
        draw_agents = self._bank_rng.random(n)
        draw_coops = self._bank_rng.random(n)
        coops = self._cash_accounts()  # co-op cash, and capitalist cash under firm books
        triggers = self._triggers
        triggers[_COOP_ACCOUNT] &= coops  # an ended co-op's marks go with it
        # under firm books the firm's working account is its cash, so the head's money
        # reviews as a household's (ruling N17)
        firms = (self.firm_type == CAPITALIST) & self._firm_owner & (not self._books_on)
        hazard = np.where(firms, cfg.firm_review_hazard, cfg.hh_review_hazard)
        agents = (draw_agents < hazard) | triggers[_AGENT_ACCOUNT].any(axis=0)
        coop_reviews = coops & ((draw_coops < cfg.firm_review_hazard)
                                | triggers[_COOP_ACCOUNT].any(axis=0))
        self._reviews = int(np.count_nonzero(agents)) + int(np.count_nonzero(coop_reviews))
        self._trigger_reviews = triggers.sum(axis=(0, 2)).astype(np.int64)
        self._hh_switches = self._firm_switches = 0
        triggers[:] = False
        if self._reviews:
            pds, rates = self._perceived_pds(), self._deposit_rates()
            for slot in np.flatnonzero(agents).tolist():
                self._review_account(_AGENT_ACCOUNT, slot, pds, rates)
            for slot in np.flatnonzero(coop_reviews).tolist():
                self._review_account(_COOP_ACCOUNT, slot, pds, rates)
        if self.month % 12 == 0:
            for b, paid in enumerate(self._payouts):
                if len(paid) == _PAYOUT_HISTORY_MONTHS:
                    history = list(paid)
                    if sum(history[12:]) == 0 and sum(history[:12]) > 0:
                        self._set_trigger_at_bank("dividend_cut", b)

    def _review_account(self, kind: int, slot: int, pds: np.ndarray, rates: np.ndarray) -> None:
        """One review: the current bank plus `bank_search_set` banks sampled among those
        reachable from the account's node (`sample_candidates`), the logit over their
        `bank_utility`, and one `_bank_rng.random()` against the cumulative probabilities (none
        when only the current bank is in the set). A switch posts the whole balance old -> new
        and relabels the account; a loan stays with its lender."""
        cfg = self.banking
        rng = self._bank_rng
        agent = kind == _AGENT_ACCOUNT
        current = int(self.deposit_bank[slot] if agent else self.cash_bank[slot])
        node = int(self.home[slot])
        reachable = self.reachable_banks[node]
        others = sample_candidates(current, reachable, self._bank_at_node[reachable, node],
                                   self._reach_weights, cfg.bank_search_set, rng)
        if others.size == 0:
            return
        options = np.concatenate(([current], others))
        balance = int(self.money[slot] if agent else self.firm_cash[slot])
        u = bank_utility(rates[options], pds[options], uninsured_share(balance, self._cover),
                         options == current, cfg.rate_sensitivity, cfg.risk_penalty,
                         cfg.switch_cost)
        cdf = np.cumsum(choice_probabilities(u))
        pick = min(int(np.searchsorted(cdf, rng.random(), side="right")), len(options) - 1)
        new = int(options[pick])
        if new == current:
            return
        self._post(current, new, balance)
        if agent:
            self.deposit_bank[slot] = new
            if self._deposit_rates_on:
                self._deposit_milli[slot] = 0
            if (self.firm_type[slot] == CAPITALIST and self._firm_owner[slot]
                    and not self._books_on):
                self._firm_switches += 1  # the capitalist firm's main bank moves with it
            else:
                self._hh_switches += 1
        else:
            self.cash_bank[slot] = new
            if self._deposit_rates_on:
                self._cash_milli[slot] = 0
            self._firm_switches += 1

    def _count_loan_months(self) -> None:
        """Step 10 (main-bank pricing): this month's firm loan-months, the heads with debt at
        some bank, by class (young: founded under 12 months ago), and each head's class."""
        self._young = self._firm_age() < _YOUNG_FIRM_MONTHS
        debt = self._firm_debt_total() > 0
        for bank in self.banks:
            debt |= bank.firm_had_debt
        young = int(np.count_nonzero(debt & self._young))
        self._loan_months = (young, int(np.count_nonzero(debt)) - young)

    def _push_hazard_month(self) -> None:
        """Step 15 (main-bank pricing): the month's loan-months and firm defaults (heads, by
        the class they had at step 10) join the class hazard's 12-month window."""
        young = int(np.count_nonzero(self._defaulted & self._young))
        old = int(np.count_nonzero(self._defaulted)) - young
        self._hazard_window.append((self._loan_months[0], young, self._loan_months[1], old))
        self._loan_months = (0, 0)

    def _class_hazard(self, young: bool) -> float:
        """Spec 4b-d: firm defaults per firm loan-month over the last 12 months, across all
        banks, for young firms (under 12 months) or older ones; 0 with no loan-months."""
        months = sum(m[0 if young else 2] for m in self._hazard_window)
        defaults = sum(m[1 if young else 3] for m in self._hazard_window)
        return defaults / months if months else 0.0

    def _pay_deposit_interest(self) -> None:
        """Step 15, first (`deposit_rates`): each account earns (milli + balance x rate_ppb //
        10**6) // 1000 coins at its bank's monthly rate, the rest carried in milli-coins:
        agents' money, firm cash and the treasury when it banks at bank 0 (a treasury at the
        CB earns none). Each bank pays its total (`pay_out` "deposit_interest", a cost in its
        profit); the coins stay at the bank, so nothing is posted."""
        ppb = np.array([monthly_rate_ppb(bank.deposit_rate) for bank in self.banks],
                       dtype=np.int64)
        paid = np.zeros(len(self.banks), dtype=np.int64)
        for balance, bank_of, milli in ((self.money, self.deposit_bank, self._deposit_milli),
                                        (self.firm_cash, self.cash_bank, self._cash_milli)):
            earned = milli + np.maximum(balance, 0) * ppb[bank_of] // 1_000_000
            coins, milli[:] = np.divmod(earned, 1000)
            balance += coins
            np.add.at(paid, bank_of, coins)
            if self._books_on and balance is self.firm_cash:
                cap_mask = self.firm_type == CAPITALIST
                self._undrawn[cap_mask] += coins[cap_mask]
                self._cash_flow("interest", coins[cap_mask].sum())
        if not self.banking.treasury_at_cb:
            coins, self._treasury_milli = divmod(
                self._treasury_milli + max(self.treasury, 0) * int(ppb[0]) // 1_000_000, 1000)
            self.treasury += coins
            paid[0] += coins
        for bank, coins in zip(self.banks, paid.tolist()):
            if coins:
                bank.pay_out(coins, "deposit_interest")

    def _funding_gaps(self) -> np.ndarray:
        """Per bank, the funding gap (L_b + this month's net outflow - D_b) / max(D_b, 1)."""
        deposits = self.deposits_by_bank()
        return np.array([(bank.loans + self._books.month_outflow(b) - int(deposits[b]))
                         / max(int(deposits[b]), 1) for b, bank in enumerate(self.banks)])

    def _update_deposit_rates(self) -> None:
        """Step 15, last (`deposit_rates`; spec 4b-k, Caiani's rule on the funding gap): each
        bank's annual rate moves by U(0, `deposit_rate_step`), up when its funding gap is
        above 0 and down otherwise, clipped to [0, policy rate]. One `_bank_rng.random(B)`."""
        step = self._bank_rng.random(len(self.banks)) * self.banking.deposit_rate_step
        gaps = self._funding_gaps()
        for bank, gap, move in zip(self.banks, gaps.tolist(), step.tolist()):
            rate = bank.deposit_rate + (move if gap > 0 else -move)
            bank.deposit_rate = min(max(rate, 0.0), self.policy_rate)

    def _bank_month_end(self) -> None:
        """Step 15: profit tax, payout (to households by money held, or the treasury),
        recapitalisation.

        Under `bank_failure` "bankrupt" (spec 4.7) the payout is split by bank shares, and a
        failure is resolved by a bail-in (`_bail_in`, by `bail_in_rule`) instead.

        The tax is paid by the bank, which has no node, so ``taxes[PROFIT_TAX]`` is not touched.
        Recapitalisation counts its own failure and created coins (``Bank.recapitalise``); C reads
        them from ``bank.created`` through ``money_created()``.

        With several banks each bank runs this in index order (`_bank_month_end_at`), and its
        payout is always split by its shares unless the treasury owns the banks. Under
        "recapitalise", after every bank's tax and payout, the treasury's part min(sum of the
        needs, treasury) is split over the failed banks' needs in proportion (`pro_rata_cuts`;
        controller ruling for Task 3) and the rest of each need is created; with one bank that
        is today's rule.
        """
        if self.fund is not None:
            self._dgs_premiums()
        needs = np.array([self._bank_month_end_at(b) for b in range(len(self.banks))],
                         dtype=np.int64)
        if needs.any():
            self._recapitalise(needs)
        if self._choice_on:
            for bank, paid in zip(self.banks, self._payouts):
                paid.append(bank.month.bank_payout)  # the dividend-cut test (ruling S10)

    def covered_deposits(self) -> int:
        """Σ min(balance, cover) over the covered accounts: agents' money and co-op cash (and
        capitalist firm cash under `firm_books`, `_cash_accounts`)."""
        agents = insured(self.money, self._cover, True).sum()
        coops = insured(self.firm_cash, self._cover, self._cash_accounts()).sum()
        return int(agents) + int(coops)

    def covered_by_bank(self) -> np.ndarray:
        """`covered_deposits` split by bank: agents' accounts by `deposit_bank`, co-op cash (and
        capitalist firm cash under `firm_books`) by `cash_bank`; sums to
        `covered_deposits()`."""
        out = np.zeros(len(self.banks), dtype=np.int64)
        np.add.at(out, self.deposit_bank, insured(self.money, self._cover, True))
        coop = self._cash_accounts()
        np.add.at(out, self.cash_bank, insured(self.firm_cash, self._cover, coop))
        return out

    def _dgs_premiums(self) -> None:
        """Step 15, before profit: while the fund is below floor(`dgs_target` x covered
        deposits), each bank pays floor((D_b + A_b) x multiplier) at the monthly premium rate
        (milli rule) into the fund, repaying its debt to the treasury first. Posted b -> CB."""
        fund, cfg, bcfg = self.fund, self.money_config, self.banking
        if fund.balance >= math.floor(_exact_fraction(bcfg.dgs_target) * self.covered_deposits()):
            return
        rate = monthly_rate_ppb(bcfg.dgs_premium_rate)
        deposits = self.deposits_by_bank()
        for b, bank in enumerate(self.banks):
            base = int(deposits[b]) + bank.advances
            if bcfg.dgs_premium_basis == "risk":
                mult = risk_multiplier(bank.equity, bank.loans, cfg.capital_ratio_min,
                                       cfg.capital_target_ratio)
                base = math.floor(base * mult)
            coins = fund.premium(b, base, rate)
            if coins == 0:
                continue
            bank.pay_out(coins, "premium")
            self._post(b, self._cb_bank, coins)
            repaid = fund.collect(coins)
            self.treasury += repaid
            self._post(self._cb_bank, self._treasury_bank, repaid)

    def _recapitalise(self, needs: np.ndarray) -> None:
        """Recapitalise each bank b with need_b > 0: its part of min(sum of the needs,
        treasury) from the treasury (posted treasury -> b), the rest created (CB -> b)."""
        parts = pro_rata_cuts(min(int(needs.sum()), self.treasury), needs)
        for b in np.flatnonzero(needs).tolist():
            need, from_treasury = int(needs[b]), int(parts[b])
            self.banks[b].recapitalise(from_treasury, need - from_treasury)
            self.treasury -= from_treasury
            self._post(self._treasury_bank, b, from_treasury)
            self._post(self._cb_bank, b, need - from_treasury)

    def _recap_target(self, b: int) -> int:
        """The capital a recapitalising bail-in restores (BRRD Art. 46): max(ceil(capital_ratio_min
        x loans), founding capital) of bank `b`."""
        return self.banks[b].capital_target(self.money_config.capital_ratio_min)

    def _bank_month_end_at(self, b: int) -> int:
        """Step 15 for bank `b`: return its recapitalisation need (0 if none)."""
        bank = self.banks[b]
        cfg = self.money_config
        if self._bank_windows_on:
            # spec 4.7 investors (step 17b); the perceived PD of a review (layer 2)
            bank.profit_window.append(bank.cash_profit())
        profit = bank.profit()
        tax = 0
        if profit > 0:
            tax = income_tax(profit, self.policy) if self.policy.income_tax_on else 0
            if tax > 0:
                bank.pay_out(tax, "tax")
                self.treasury += tax
                self._post(b, self._treasury_bank, tax)
        payout = 0
        if cfg.payout_above_target:
            # Spec 4.6: every month, whatever the profit's sign, all equity above the target;
            # below it nothing. `bank_payout` is not read.
            payout = max(bank.equity - bank.capital_target(cfg.capital_target_ratio), 0)
        elif profit > 0:
            payout = math.floor(_exact_fraction(cfg.bank_payout) * (profit - tax))
            payout = min(payout, max(bank.equity, 0))
            if cfg.bank_failure == "bankrupt":
                # spec 4.7: below its target the bank retains its cash profit, and a payout
                # never takes it below the target
                target = bank.capital_target(cfg.capital_target_ratio)
                payout = min(payout, max(bank.equity - target, 0))
        by_shares = self._bankrupt_on or (len(self.banks) > 1 and cfg.bank_owner != "treasury")
        if payout > 0 and by_shares:
            # spec 4.7: split by shares; the remainder of the floors stays in equity
            agents, firms, treasury = bank.split_by_shares(payout)
            to_fund = bank.fund_payout(payout)
            paid = int(agents.sum()) + int(firms.sum()) + treasury + to_fund
            if paid > 0:
                bank.pay_out(paid, "payout")
                self.money += agents
                self._agent_bank_payout += agents
                self.firm_cash += firms
                if self._books_on:
                    cap_mask = self.firm_type == CAPITALIST
                    self._undrawn[cap_mask] += firms[cap_mask]
                    self._cash_flow("payouts", firms[cap_mask].sum())
                self.treasury += treasury
                self._post_many(b, self.deposit_bank, agents)
                self._post_many(b, self.cash_bank, firms)
                self._post(b, self._treasury_bank, treasury)
            if to_fund > 0:
                # the fund's dividend, at the CB: it repays the treasury first (`collect`)
                self._post(b, self._cb_bank, to_fund)
                repaid = self.fund.collect(to_fund)
                self.treasury += repaid
                self._post(self._cb_bank, self._treasury_bank, repaid)
        elif payout > 0 and cfg.bank_owner == "treasury":
            bank.pay_out(payout, "payout")
            self.treasury += payout
            self._post(b, self._treasury_bank, payout)
        elif payout > 0:
            held = np.maximum(self.money, 0)
            total = int(held.sum())
            if total > 0:
                shares = [payout * int(m) // total for m in held]
                paid = sum(shares)
                if paid > 0:
                    bank.pay_out(paid, "payout")
                    s = np.array(shares, dtype=np.int64)
                    self.money += s
                    self._agent_bank_payout += s
                    self._post_many(b, self.deposit_bank, s)
        if self._bankrupt_on:
            # an insolvent bank is bailed in again only for a loss beyond its deficit, and that
            # is not a new failure (controller ruling, Task 5 fix round 1)
            loss = -bank.equity - bank.deficit
            if loss > 0:
                if self.banking.bail_in_amount == "recapitalise":
                    need = loss + bank.deficit + self._recap_target(b)
                else:
                    need = loss
                self._bail_in(b, need, failure=not bank.insolvent)
            # ruling S4: equity still below 0 after the bail-in, left for plan B's resolution
            bank.insolvent = bank.equity < 0
            bank.deficit = max(-bank.equity, 0)
        elif bank.equity < 0:
            target = math.ceil(_exact_fraction(cfg.capital_ratio_min) * bank.loans)
            return target - bank.equity
        return 0

    def _book_firm_cuts(self, firms: np.ndarray) -> None:
        """Under `firm_books`, a bail-in's cuts of capitalist firm cash join the firm-cash
        identity's "bail-in cuts", and each cut is a loss in the firm's books: it comes out of
        the firm's undrawn profit (`_undrawn`, which may go below 0), never its founding equity,
        so the owner draws nothing until the loss is made good (`survival.owner_draw`)."""
        if self._books_on:
            capitalist = self.firm_type == CAPITALIST
            self._cash_flow("bail_in", firms[capitalist].sum())
            self._undrawn[capitalist] -= firms[capitalist]

    def _bail_in(self, b: int, loss: int, failure: bool = True) -> None:
        """Step 15 under "bankrupt" with bank `b`'s equity below 0 (spec 4.7): the loss
        X (-equity, or for a bank already insolvent the part beyond its deficit) is resolved by
        `_bail_in_bank` under "own_creditors", else by `_bail_in_all_holders`. A bank whose
        equity stays below 0 is flagged `insolvent` with its `deficit` (ruling S4), in
        `_bank_month_end_at`."""
        before = self.money.copy(), self.firm_cash.copy()
        self._set_trigger_at_bank("resolution", b)  # its accounts review next month
        if self.banking.bail_in_rule == "own_creditors":
            self._bail_in_bank(b, loss, failure)
        else:
            self._bail_in_all_holders(b, loss, failure)
        self._insured_cut += self._insured_cut_by(*before)

    def _insured_cut_by(self, money_before: np.ndarray, cash_before: np.ndarray) -> int:
        """Σ max(min(before, cover) - after, 0) over the covered accounts (agents' money and
        co-op cash, capitalist firm cash under `firm_books`): insured coins a bail-in cut. 0 by
        construction under "own_creditors"; 0 with the fund off (nothing is insured)."""
        coops = self._cash_accounts()
        cut = (np.maximum(insured(money_before, self._cover, True) - self.money, 0).sum()
               + np.maximum(insured(cash_before, self._cover, coops) - self.firm_cash, 0).sum())
        return int(cut)

    def _bail_in_all_holders(self, b: int, loss: int, failure: bool = True) -> None:
        """The stage-3 rule: X is cut from every holder of money (agents' money, firms' cash,
        the treasury) in proportion to its holding, largest remainders taking the indivisible
        coins (ties to the lower index, treasury last). The creditors take the new shares, one
        per coin lost; loans are kept.

        A treasury at the central bank is never bailed in (decision 5). A cut from an account at
        another bank posts that bank -> b; a cut from b's own depositors posts nothing. When the
        holders hold less than X (issuance withdrawals, or a large treasury at the central
        bank), all they hold is cut and the rest stays as negative equity (ruling S4)."""
        bank = self.banks[b]
        n = self.config.n_agents
        treasury_held = 0 if self.banking.treasury_at_cb else max(self.treasury, 0)
        holdings = np.concatenate(
            [np.maximum(self.money, 0), np.maximum(self.firm_cash, 0),
             np.array([treasury_held], dtype=np.int64)]
        )
        cuts = pro_rata_cuts(min(loss, int(holdings.sum())), holdings)
        agents, firms, treasury = cuts[:n], cuts[n:2 * n], int(cuts[-1])
        self.money -= agents
        self.firm_cash -= firms
        self._book_firm_cuts(firms)
        self.treasury -= treasury
        self._post_many(self.deposit_bank, b, agents)
        self._post_many(self.cash_bank, b, firms)
        self._post(self._treasury_bank, b, treasury)
        bank.bail_in(agents, firms, treasury, failure=failure)

    def _bail_in_bank(self, b: int, loss: int, failure: bool = True) -> None:
        """Bank b's loss X falls only on its own creditors (spec 5, decision 5), in order: its
        shareholders (the old shares are cancelled), then the uninsured part of its depositors'
        balances pro rata (`bail_in_cuts`: agents whose money is at b, firms whose cash is at
        b, and the treasury only if it banks at b), then the guarantee fund. Insured balances,
        min(balance, cover) on agents' money and co-op cash (and capitalist firm cash under
        `firm_books`), are never cut; with the fund off
        nothing is insured. The cuts post nothing (D_b - x, E_b + x).

        The fund pays the remainder, but at most b's insured total I_b (no rescue beyond cover;
        controller ruling, Task 5 fix round 1), with `GuaranteeFund.pay`: from its balance; if
        short, the treasury lends it what it holds (`fund.debt`) and the central bank creates
        the rest (`fund.created`, a labelled stand-in for plan B's levy on surviving banks,
        ruling S8). All of it posts CB -> b (a loan from a treasury at bank 0 posts 0 -> CB
        first), and the fund takes one share per coin paid. What is left, all of the remainder
        with the fund off, stays as negative equity (ruling S4): no further coin is created and
        no treasury money is used."""
        bank = self.banks[b]
        n = self.config.n_agents
        fund = self.fund
        at_agents = self.deposit_bank == b
        at_firms = self.cash_bank == b
        treasury_here = not self.banking.treasury_at_cb and b == self._treasury_bank
        balances = np.concatenate([
            np.where(at_agents, np.maximum(self.money, 0), 0),
            np.where(at_firms, np.maximum(self.firm_cash, 0), 0),
            np.array([max(self.treasury, 0) if treasury_here else 0], dtype=np.int64),
        ])
        if fund is None:
            covered = np.zeros(2 * n + 1, dtype=bool)
        else:
            covered = np.concatenate([np.ones(n, dtype=bool), self._cash_accounts(),
                                      np.zeros(1, dtype=bool)])
        covered_part = insured(balances, self._cover, covered)
        cuts, rest = bail_in_cuts(loss, balances, covered_part)
        agents, firms, treasury = cuts[:n], cuts[n:2 * n], int(cuts[-1])
        self.money -= agents
        self.firm_cash -= firms
        self._book_firm_cuts(firms)
        self.treasury -= treasury
        paid = 0
        if fund is not None and rest > 0:
            paid = min(rest, int(covered_part.sum()))
            _, loan, created = fund.pay(paid, self.treasury)
            self.treasury -= loan
            self._post(self._treasury_bank, self._cb_bank, loan)
            self._post(self._cb_bank, b, paid)
            bank.month.dgs_created += created
        bank.bail_in(agents, firms, treasury, fund_paid=paid, failure=failure)

    def _money_month_after_welfare(self) -> None:
        """Step 17, after welfare: price index, founding prices, policy rate for next month;
        then step 17b, the investors, under "bankrupt"; then step 17c, settlement."""
        self._update_price_index()
        self._set_founding_prices()
        self._update_policy_rate()
        if self._deposit_rates_on:
            for bank in self.banks:
                if bank.deposit_rate > self.policy_rate:
                    bank.deposit_rate = self.policy_rate
        if self._bankrupt_on:
            self._investor_step()  # 17b
        elif self._bank_windows_on:
            for bank in self.banks:
                bank.record_equity()  # as the investors' step records it
        self._settlement_step()  # 17c

    def _settlement_step(self) -> None:
        """Step 17c, after the month's last payment: under `clearing_enabled` the clearing
        ledger is netted into the banks' reserves (`BankBooks.settle`). Nothing may post after
        it this month (ruling S3)."""
        if self._books is not None and self._books.net:
            self._books.settle()
            self._standing_facility()

    def _standing_facility(self) -> None:
        """Step 17c, after netting (spec 5), each bank in index order: (1) pays interest on its
        advances at the rate in force + `slf_spread` (milli rule), booked `slf_interest`, to the
        treasury (the CB remits its income); (2) repays min(A, max(R, 0)); (3) if R < 0 borrows
        -R against collateral floor((1 - `slf_haircut_loans`) x L) - A; (4) a need beyond that
        collateral is advanced too and the bank is flagged `illiquid` (plan B resolves it).
        These postings follow `settle()`, so they use `move`, not `post` (ruling S3)."""
        bcfg = self.banking
        rate = monthly_rate_ppb(self._rate_in_force + bcfg.slf_spread)
        keep = 1 - _exact_fraction(bcfg.slf_haircut_loans)
        cb = self._cb_bank
        for b, bank in enumerate(self.banks):
            coins = bank.slf_interest_due(rate)
            if coins > 0:
                bank.pay_out(coins, "slf")
                if bank.equity_window:
                    bank.equity_window[-1] = bank.equity
                self.treasury += coins
                self._books.move(b, self._treasury_bank, coins)
            repaid = min(bank.advances, max(bank.reserves, 0))
            if repaid > 0:
                bank.advances -= repaid
                self._books.move(b, cb, repaid)
            if bank.reserves < 0:
                need = -bank.reserves
                bank.illiquid = need > math.floor(keep * bank.loans) - bank.advances
                bank.advances += need
                bank.facility_draws = need
                self._books.move(cb, b, need)

    def _investor_step(self) -> None:
        """Step 17b under "bankrupt" (spec 4.7): investors who choose to recapitalise, bank by
        bank in descending order of 12-month return on equity, ties to the lower index (ruling
        S9); any agent may buy any bank, and its spare money is recomputed for each bank.
        """
        order = sorted(range(len(self.banks)), key=lambda b: (-self._bank_return(b), b))
        for b in order:
            self._invest_in(b)
        self._end_insolvency()

    def _end_insolvency(self) -> None:
        """After the investors: an insolvent bank's deficit shrinks to what is still
        uncovered, max(-equity, 0); at 0 the bank is no longer insolvent."""
        for bank in self.banks:
            if bank.insolvent:
                bank.deficit = min(bank.deficit, max(-bank.equity, 0))
                bank.insolvent = bank.deficit > 0

    def _bank_return(self, b: int) -> Fraction | float:
        """Bank b's return on equity over its profit window, profit / equity at the window's
        start; at a start <= 0, +inf for a positive profit, -inf for a negative one, else 0."""
        bank = self.banks[b]
        profit, start = sum(bank.profit_window), bank.equity_window[0]
        if start > 0:
            return Fraction(profit, start)
        return math.inf if profit > 0 else -math.inf if profit < 0 else 0

    def _invest_in(self, b: int) -> None:
        """Step 17b at bank `b`.

        Only with 12 months of bank history, equity below `capital_target` and
        `investors_buy` on the year's cash profit, the equity at the start of that year (the
        oldest month-end equity kept) and the 12-month inflation. Then agents, richest first
        (ties to the lower index), each put in min(floor(invest_share * max(m - d - 3 ybar, 0)),
        target - equity), d its household debt (principal + suspense) and ybar its trailing
        income, buying shares at the equity per share
        before its purchase; a purchase of 0 shares is skipped. It stops at the target. Last,
        the bank records its month-end equity.
        """
        bank = self.banks[b]
        cfg = self.money_config
        target = bank.capital_target(cfg.capital_target_ratio)
        if (
            len(bank.profit_window) == INVESTOR_WINDOW_MONTHS
            and bank.equity < target
            and investors_buy(sum(bank.profit_window), bank.equity_window[0],
                              self._inflation_year)
        ):
            share = _exact_fraction(cfg.invest_share)
            # a household repays before investing: money net of its debt (principal + suspense)
            spare = np.maximum(
                self.money - self._household_debts()
                - INVESTOR_BUFFER_MONTHS * self._trailing_income(), 0
            )
            for agent in np.argsort(-self.money, kind="stable").tolist():
                missing = target - bank.equity
                if missing <= 0:
                    break
                coins = min(math.floor(share * int(spare[agent])), missing)
                if coins <= 0:
                    continue
                new_shares = bank.shares_for(coins)
                if new_shares == 0:
                    continue
                self.money[agent] -= coins
                self._post(self.deposit_bank[agent], b, coins)
                bank.invest(agent, coins, new_shares)
        bank.record_equity()
