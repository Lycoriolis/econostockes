"""Money creation, firm/household credit, underwriting, wage resets, and policy rate."""

import math
from dataclasses import replace
from fractions import Fraction

import numpy as np

from econostockes._economy_constants import _AGENT_ACCOUNT, _YOUNG_FIRM_MONTHS
from econostockes.bank import Bank, HouseholdLoan, pro_rata_cuts
from econostockes.dgs import GuaranteeFund
from econostockes.money import (
    _exact_fraction,
    accrue_interest,
    default_probability,
    line_limit,
    max_principal,
    monthly_rate_ppb,
    price_level,
    risk_premium,
    taylor_rate,
    wage_reset_growth,
)
from econostockes.survival import buffer_coins, posted_wage, reset_growth
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, PUBLIC
from econostockes.window import Trailing


class _CreditMixin:
    """Credit origination, repayments, underwriting, legal-form draws, issuance, and Taylor rule."""

    def _init_money_state(self) -> None:
        """State of the money steps (module docstring, "Money and prices"). Allocated always,
        used only when `money_config` is not the default; draws no random number."""
        cfg = self.money_config
        n = self.config.n_agents
        self._money_on = not cfg.is_default
        self.fund: GuaranteeFund | None = None  # set by `_init_banks` (empty at M0)
        self._money0 = self.total_money()  # M0
        self._init_banks()
        # Spec 4.7: under "bankrupt" the share register is households' money at month 0, one
        # share per coin. Shares stay with the slot at death, which is how heirs inherit them.
        # With several banks (4b-f) each bank's register is its own depositors' month-0 money,
        # and a payout is always split by shares.
        self._bankrupt_on = bool(self.banks) and cfg.bank_failure == "bankrupt"
        self._registers_on = self._bankrupt_on or len(self.banks) > 1
        # Each bank's 12-month cash profit and equity at the window's start: the investors'
        # test (17b) and the perceived PD of a bank review (layer 2).
        self._bank_windows_on = self._bankrupt_on or self._choice_on
        if self._registers_on:
            for b, bank in enumerate(self.banks):
                mine = self.deposit_bank == b
                bank.shares = np.where(mine, self.money, 0).astype(np.int64)
        # Firm credit: per head, this month's credit line (step 5), and whether the head's debt
        # was drawn by its capitalist firm, so the owner stays liable even if the head now runs
        # a co-op founded since. Other debt of a co-op head is the co-op's.
        self._firm_credit_on = cfg.bank_enabled and cfg.firm_credit_enabled
        self.firm_line = np.zeros(n, dtype=np.int64)
        self._owner_debt = np.zeros(n, dtype=bool)
        # Spec 4b-e: per head, the bank that lent after the main bank refused (-1: none), and
        # this month's refusals (loans the rules allowed that the first lender asked cut).
        self.second_bank = np.full(n, -1, dtype=np.int64)
        self._firm_refusals = self._hh_refusals = 0
        # Per head: defaulted at some bank this month (the aggregate `firm_defaults` counts
        # firms, not lenders; controller ruling for Task 10).
        self._defaulted = np.zeros(n, dtype=bool)
        self._exposure_cap = (None if self.banking.large_exposure_cap is None
                              else _exact_fraction(self.banking.large_exposure_cap))
        self._hh_credit_on = cfg.bank_enabled and cfg.hh_credit_enabled
        # Spec 4.5: unpaid interest is held in suspense instead of capitalised.
        self._cash_on = cfg.bank_enabled and cfg.cash_interest_income
        # C = bank.created + _issued_net: the bank's created recapitalisations are counted by
        # the bank itself, issued minus withdrawn coins here (cumulative).
        self._issued_net = 0
        self._insured_cut = 0  # insured coins cut by bail-ins this month (`_insured_cut_by`)
        self._issued = 0  # this month
        self._issue_carry = 0  # indivisible coins carried to next month's amount (not money)
        self._withdrawn = 0  # this month
        self._money_last = self._money0  # M at last month end
        # Step 1's saves of last month (see the module docstring).
        self._income_last = np.zeros(n, dtype=np.int64)
        self._revenue_last = np.zeros(n, dtype=np.int64)
        self._wages_paid_last = np.zeros(n, dtype=np.int64)
        self._unemployment_last = math.nan
        # Trailing windows (spec 4.4): last month's income per agent, and sales and wage bill
        # per head, pushed at step 1. Kept only with credit on and a switch that reads them.
        self._windows_on = cfg.credit_on and (
            cfg.smooth_underwriting or cfg.hh_smoothing_trigger or cfg.bank_failure == "bankrupt"
        )
        self._smooth_on = self._windows_on and cfg.smooth_underwriting
        if self._windows_on:
            self._income_window = Trailing(cfg.underwriting_months, n)
            self._sales_window = Trailing(cfg.underwriting_months, n)
            self._wages_window = Trailing(cfg.underwriting_months, n)
        # Per agent: the first month whose income counts for it (an heir restarts at death).
        self._income_start = np.zeros(n, dtype=np.int64)
        # Per co-op head: this month's member distributions (share x members).
        self._coop_paid = np.zeros(n, dtype=np.int64)
        # Per agent, this month: instalments due and bank payout received.
        self._agent_instalments = np.zeros(n, dtype=np.int64)
        self._agent_bank_payout = np.zeros(n, dtype=np.int64)
        # Per head: wage index and the month the firm was founded (-1: none yet).
        self.wage_index = np.ones(n)
        self._mean_wage_index = 1.0
        self._founded_month = np.full(n, -1, dtype=np.int64)
        # Per capitalist head (price response): the wage index at founding (W0), the price index
        # at the end of the founding month (P0) and at the last reset (NaN: none known).
        self._index_at_found = np.ones(n)
        self._price_at_found = np.full(n, math.nan)
        self._price_at_reset = np.full(n, math.nan)
        # I_ref: the price index at the end of month 12 (0-based month 11) for the thresholds.
        self._index_ref = math.nan
        # Prices: this month's level, the levels the index averages (month, level), the index
        # at the end of each month (NaN before the first price), and the month's inflation.
        self._price_level = math.nan
        self._levels: list[tuple[int, float]] = []
        self._index_history: list[float] = []
        self.price_index = math.nan
        self._inflation_month = math.nan
        self._inflation_year = math.nan
        # The annual policy rate for the coming month, and the one in force this month.
        self.policy_rate = cfg.policy_rate
        self._rate_in_force = cfg.policy_rate

    def _money_save_last_month(self) -> None:
        """Step 1, first part (before the month's counters are reset): last month's expected
        income per agent, sales and wage bill per head, and the unemployed share."""
        # under firm books an owner's income is its draws, not the firm's profit (task 8)
        owners = (self._draws if self._books_on
                  else np.maximum(self._agent_revenue - self._agent_wages_paid, 0))
        self._income_last = (
            self._agent_wage_income
            + self._agent_member_income
            + self._agent_welfare
            + owners
        )
        revenue = self._agent_revenue.copy()
        wages = self._agent_wages_paid.copy()
        coops = self.firm_type == COOPERATIVE
        revenue[coops] = self._coop_revenue[coops]
        wages[coops] = self._coop_paid[coops]
        self._revenue_last = revenue
        self._wages_paid_last = wages
        if self._search_on:
            self._sold_last = self._firm_sold.copy()  # units sold last month (task 4)
        self._unemployment_last = self._unemployed_share()
        if self._windows_on:
            self._income_window.push(self._income_last)
            self._sales_window.push(revenue)
            self._wages_window.push(wages)
        if self._smooth_on:
            # y is fixed from here to the deaths (step 14), which move `_income_start`; the
            # record (after the month counter moves on) reports this month's.
            self._income_used = self._expected_income()

    def _trailing_income(self) -> np.ndarray:
        """Per agent, the mean income over the full window of `underwriting_months` months,
        months before `_income_start` (an heir's start, the first month) counting as zero
        (spec 4.4, amended: no track record, no verified income)."""
        if not self._windows_on:
            # Windows are kept only with credit on. With the bank on, credit off and
            # `bank_failure` "bankrupt" (whose investors keep a buffer of this income) no
            # month was recorded, so the verified income is 0 for everyone, rather than an
            # AttributeError.
            return np.zeros(self.config.n_agents, dtype=np.int64)
        return self._income_window.mean(self.month - self._income_start, full=True)

    def _verified_income(self, income: np.ndarray) -> np.ndarray:
        """Under `self_employed_underwriting`, `income` (a trailing-income array) as a lender
        verifies it for a capitalist head: 0 until its firm is `underwriting_months` old, then
        the trailing mean over the months since it was founded or inherited (`_income_start`,
        the founding month included). Every other agent keeps its value."""
        out = income.copy()
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & (self._founded_month >= 0))
        if not len(heads):
            return out
        young = self.month - self._founded_month[heads] < self.money_config.underwriting_months
        out[heads[young]] = 0
        old = heads[~young]
        start = np.maximum(self._income_start[old], self._founded_month[old])
        avail = np.zeros(self.config.n_agents, dtype=np.int64)
        avail[old] = self.month - start
        out[old] = self._income_window.mean(avail, full=True)[old]
        return out

    def _expected_income(self) -> np.ndarray:
        """Expected income y per agent: the trailing mean under `smooth_underwriting`,
        otherwise last month's income."""
        if self._smooth_on:
            return self._trailing_income()
        return self._income_last

    def _firm_age(self) -> np.ndarray:
        """Per head, the months since its firm was founded: the months its window covers."""
        return self.month - self._founded_month

    def _firm_months(self) -> np.ndarray:
        """Per head, the months of the firm windows that are its firm's (the founding month
        included, ruling S2): its age before this month's push at step 10b, age + 1 after."""
        return self._firm_age() + self._firm_pushed

    def _firm_month_start(self) -> None:
        """Before the activations (firm windows on): F1's trailing revenue R, the mean of each
        head's revenue window over the months its firm has existed (`full=False`; 0 in the
        founding month), computed once a month (ruling N16)."""
        self._firm_pushed = 0
        if self.capital.smooth_firing:
            self._firm_revenue_sum, self._firm_revenue_k = self._firm_revenue_window.sums(
                self._firm_months())

    def _firm_month_end(self) -> None:
        """Step 10b (firm windows on): push this month's revenue, staff and profit of every
        head, 0 for a head that is not a capitalist firm now; under `capital_enabled` the used
        lots age (`_age_used_lots`); then, under the exit rule, the dormancy counts and exit
        tests (`_exit_step`). Under `firm_books` the buffers (`_set_buffers`) and the undrawn
        profit (`_book_undrawn`) come before the exit tests, the owners' draws
        (`_owner_draws`) after the closures. Under `firm_types` units sold are pushed with the
        revenue (`_firm_units_window`) and the types drift after the closures
        (`_type_drift`). Under `learning_exit` the owners observe and update their beliefs
        after `_book_undrawn` and before the exit tests (`_update_beliefs`), and next month's
        priors and R0 are fixed from this month's observations (`_learning_stats`)."""
        capitalist = self.firm_type == CAPITALIST
        staff = np.fromiter((len(s) for s in self._staff), dtype=np.int64,
                            count=self.config.n_agents)
        profit = (self._agent_revenue - self._agent_wages_paid - self._wear_month
                  - self._firm_interest_paid)
        self._firm_revenue_window.push(np.where(capitalist, self._agent_revenue, 0))
        self._firm_staff_window.push(np.where(capitalist, staff, 0))
        self._firm_profit_window.push(np.where(capitalist, profit, 0))
        if self._types_on:
            self._firm_units_window.push(np.where(capitalist, self._firm_sold, 0))
        if self._search_on:
            self._push_node_prices()  # this month's clearing (spec amendment R2)
        if self._outlays_on:
            self._outlay_month = np.where(
                capitalist,
                self._agent_wages_paid + self._firm_interest_paid + self._firm_principal_paid, 0)
            self._firm_outlay_window.push(self._outlay_month)
        self._firm_pushed = 1
        if self._outlays_on:
            self._set_buffers()
        if self._books_on:
            self._book_undrawn()
        if self._learning_on:
            self._update_beliefs()  # before the exit tests (plan B task 4)
            self._learning_stats()  # next month's priors and R0
        if self._capital_on:
            self._age_used_lots()  # before this month's closures list their lots
        if self._exit_rule_on:
            self._exit_step()
        if self._types_on:
            self._type_drift()  # after the closures (plan B task 3)
        if self._customer_on:
            self._customer_step()  # after the closures and the drift (plan B task 5)
        if self._books_on:
            self._owner_draws()  # after closures (task 9)

    def _money_month_start(self) -> None:
        """Steps 1 (the bank's month and the money counters) to 7, in order."""
        self._start_money_month()  # 1
        if self._capital_on:
            self._wear_step()  # 1c
        if self._search_on:
            self._survival_month_start()  # 1d
        self._index_thresholds()  # 2
        if self._pf_on:
            self._public_january()  # 2: the public wage (public finance task 3)
        self._issuance_step()  # 3
        self._household_instalments()  # 4
        self._set_firm_lines()  # 5
        self._wage_resets()  # 6
        if self._search_on:
            self._vacancy_step()  # 6c
        self._household_borrowing()  # 7
        if self._capital_on:
            self._investment_step()  # 7b

    def _start_money_month(self) -> None:
        """Step 1, second part: each bank starts its month; this month's money counters reset."""
        for bank in self.banks:
            bank.start_month()
        if self._books is not None:
            assert self._books.pending() == 0, "the clearing ledger holds coins at month start"
            self._books.start_month()
        self._bank_review_step()  # 1b
        self._issued = 0
        self._withdrawn = 0
        self._agent_instalments[:] = 0
        self._agent_bank_payout[:] = 0
        self._insured_cut = 0
        self._firm_refusals = self._hh_refusals = 0
        self._defaulted[:] = False

    def _credit_money(self, head: int) -> int:
        """Money a head can spend on wages: its money net of consumer debt (decision 7) plus
        its unused credit line; under `firm_books` a capitalist firm's cash plus its unused
        line (survival task 8). H1's cash condition, F1 and the wage floor use it."""
        # plans on the main bank's line only (capped by its room and exposure room); a second
        # lender is asked only after a refusal at W1 or the co-op floor (spec 4b-e)
        if self._books_firm(head):  # firm books: firm cash + unused line, no household debt
            return int(self.firm_cash[head]) + self._unused_line(head)
        money = int(self.money[head]) + self._unused_line(head)
        if self._hh_credit_on:
            money -= self._household_debt(head)
        return money

    def _unused_line(self, head: int, b: int | None = None) -> int:
        """This month's credit line less what the firm owes at every bank (`_firm_owed`: the
        credit register, spec 4b-e), at least 0, and at most bank `b`'s room and its exposure
        room for the head (`_exposure_room`): a line the bank cannot fund is not counted. `b`
        is the main bank unless given (0 without firm credit)."""
        if not self._firm_credit_on:
            return 0
        unused = max(int(self.firm_line[head]) - self._firm_owed(head), 0)
        if not unused:
            return 0
        b = self._main_bank(head) if b is None else b
        return min(unused, self.banks[b].room(self.money_config), self._exposure_room(b, head))

    def _borrow_for_wage(self, head: int, shortfall: int) -> bool:
        """Borrow the whole `shortfall` from the main bank if it fits `_unused_line` there,
        into the owner's money (capitalist; firm cash under `firm_books`) or the co-op's cash;
        otherwise borrow nothing.

        A shortfall within the line (line less `_firm_owed`) that the main bank's room or
        exposure cap cuts is a refusal: it is counted and marks the firm's account
        (`credit_refused`). With `second_lender` the firm then asks its second bank
        (`_second_lender_for`) for the whole shortfall, on the same register and caps."""
        if shortfall <= 0 or shortfall > int(self.firm_line[head]) - self._firm_owed(head):
            return False  # the rules refuse it: no bank is asked
        main = self._main_bank(head)
        if shortfall <= self._unused_line(head, main):
            self._lend_firm(head, main, shortfall)
            return True
        # the line allowed it, the bank's room or cap cut it: a refusal (layer 2 trigger)
        self._firm_refusals += 1
        self._set_trigger(self._firm_account(head), "credit_refused", head)
        if not self.banking.second_lender:
            return False
        second = self._second_lender_for(head, main)
        if second < 0 or shortfall > self._unused_line(head, second):
            return False
        self.second_bank[head] = second
        self._lend_firm(head, second, shortfall)
        return True

    def _borrow_part_for_wage(self, head: int, shortfall: int) -> int:
        """Posted wages (survival task 3; controller ruling on the task 3 review): borrow
        min(`shortfall`, line less `_firm_owed`) as far as the main bank's room and exposure
        room allow (`_unused_line`), into the firm's funds (`_lend_firm`); return the coins
        borrowed. If the line allowed more than the main bank lent, the unmet rest is a refusal
        (counted once; `credit_refused`), and with `second_lender` the second bank
        (`_second_lender_for`) is asked for that rest on the same terms. The part of the
        shortfall above the line is not asked for, so it is no refusal."""
        want = min(shortfall, int(self.firm_line[head]) - self._firm_owed(head))
        if want <= 0:
            return 0
        main = self._main_bank(head)
        lent = min(want, self._unused_line(head, main))
        if lent:
            self._lend_firm(head, main, lent)
        if lent == want:
            return lent
        self._firm_refusals += 1
        self._set_trigger(self._firm_account(head), "credit_refused", head)
        if not self.banking.second_lender:
            return lent
        second = self._second_lender_for(head, main)
        if second < 0:
            return lent
        more = min(want - lent, self._unused_line(head, second))
        if more:
            self.second_bank[head] = second
            self._lend_firm(head, second, more)
        return lent + more

    def _second_lender_for(self, head: int, main: int) -> int:
        """The firm's second bank: the one it already has (`second_bank`), or else the bank
        reachable from its node, other than the main bank, that can lend this borrower the
        most (`_unused_line(head, b)`: room, exposure room and the register, all public; ties
        to the lower index; no draw; controller ruling); -1 if there is none. The relationship
        is recorded when the bank lends."""
        second = int(self.second_bank[head])
        if second >= 0 and second != main:
            return second
        if len(self.banks) < 2:
            return -1
        best, best_line = -1, -1
        for b in self.reachable_banks[int(self.home[head])].tolist():
            if b != main and (line := self._unused_line(head, b)) > best_line:
                best, best_line = b, line
        return best

    def _lend_firm(self, head: int, b: int, amount: int) -> None:
        """Bank `b` lends `amount` to the firm, into the owner's money (capitalist; the firm's
        cash under `firm_books`) or the co-op's cash."""
        self.banks[b].lend_firm(head, amount)
        coop = self.firm_type[head] == COOPERATIVE
        books = self._books_firm(head)
        if coop or books:
            self.firm_cash[head] += amount
        else:
            self.money[head] += amount
        if not coop:
            self._owner_debt[head] = True  # a capitalist firm's debt, not a co-op's
        if books:
            self._cash_flow("borrowed", amount)
        self._post(b, self._cash_or_deposit_bank(head, coop or books), amount)

    def _is_coop_debt(self, head: int) -> bool:
        """The head's debt is its live co-op's (recovered from the reserve, not the members);
        debt at any bank counts."""
        return (
            self.firm_type[head] == COOPERATIVE
            and not self._owner_debt[head]
            and any(bank.firm_debt[head] > 0 for bank in self.banks)
        )

    def _base_firm_rate_ppb(self) -> int:
        """The firm loan rate before any risk premium, monthly ppb: policy rate + spread."""
        return monthly_rate_ppb(self.policy_rate + self.money_config.firm_spread)

    def _firm_pd(self, cash_flow: int, balance: int, rate_ppb: int) -> float:
        """Chance of default of `balance` against `cash_flow`, with debt service
        balance x (1 / A + r), A the amortisation months and r the monthly rate."""
        cfg = self.money_config
        service = balance * (1 / cfg.firm_amortisation_months + rate_ppb / 10**9)
        return default_probability(cash_flow, service, cfg.firm_risk_aversion)

    def _firm_default(self, head: int, ban: bool, b: int) -> None:
        """Write the head's balance at bank `b` off; the legal cost floor(legal_cost x
        written-off) goes from that bank's equity to the treasury (the court). With `ban` the
        head is barred from credit at b for `hh_credit_ban` months. `Bank.firm_write_off`
        counts the default. The owner's liability flag clears once nothing is owed anywhere."""
        bank = self.banks[b]
        written = bank.firm_write_off(head)
        if self._books_on and written and self.firm_type[head] in (CAPITALIST, NO_FIRM):
            # a claim on the lot if the books firm closes (task 10); a capitalist head, or one
            # whose firm is closing (`_end_firm` has set NO_FIRM), never a co-op (review m-3)
            month = self._written_month.setdefault(head, {})
            month[b] = month.get(b, 0) + written
        self._defaulted[head] = True
        legal = math.floor(_exact_fraction(self.money_config.legal_cost) * written)
        bank.pay_out(legal, "legal")
        self.treasury += legal
        self._post(b, self._treasury_bank, legal)
        if not any(other.firm_debt[head] > 0 for other in self.banks):
            self._owner_debt[head] = False
        self.firm_line[head] = 0
        if ban:
            bank.ban_until[head] = self.month + self.money_config.hh_credit_ban

    def _recover_coop_debt(self, head: int) -> None:
        """A co-op with debt ends (before the asset lock): its lenders take up to what is owed
        from its cash, split pari passu by claim (suspense + debt, `pro_rata_cuts`; ruling S9).
        At each lender the part pays suspense first and then principal, and the rest is written
        off with the legal cost. Members are not liable."""
        lenders = [b for b, bank in enumerate(self.banks) if bank.firm_debt[head] > 0]
        claims = np.array(
            [int(self.banks[b].firm_suspense[head]) + int(self.banks[b].firm_debt[head])
             for b in lenders], dtype=np.int64,
        )
        cash = int(self.firm_cash[head])
        parts = pro_rata_cuts(min(cash, int(claims.sum())), claims)
        for b, part in zip(lenders, parts.tolist()):
            bank = self.banks[b]
            suspense = min(int(bank.firm_suspense[head]), part)
            take = min(int(bank.firm_debt[head]), part - suspense)
            self.firm_cash[head] -= suspense + take
            self._post(self.cash_bank[head], b, suspense + take)
            bank.firm_payment(head, 0, take, suspense)
            if bank.firm_debt[head] > 0:
                self._firm_default(head, ban=False, b=b)
            else:
                bank.firm_milli[head] = 0  # a fraction of a coin of interest is dropped

    def _repay_firm(self, head: int, coop: bool, pay: int, interest: int, b: int,
                    cash: bool | None = None) -> int:
        """Move a firm payment of `pay` coins from the co-op's cash or the owner's money to
        bank `b`, in the order `interest`, suspense, principal; return the interest left
        unpaid. `cash` (default: a co-op's, or a capitalist books firm's, `_books_firm`) pays
        from the firm's cash instead of the owner's money."""
        if pay == 0:
            return interest
        bank = self.banks[b]
        paid_interest = min(pay, interest)
        paid_suspense = min(pay - paid_interest, int(bank.firm_suspense[head]))
        if cash is None:
            cash = coop or self._books_firm(head)
        if cash:
            self.firm_cash[head] -= pay
            if not coop:
                self._cash_flow("repaid", pay)
        else:
            self.money[head] -= pay
        self._post(self._cash_or_deposit_bank(head, cash), b, pay)
        paid_principal = pay - paid_interest - paid_suspense
        bank.firm_payment(head, paid_interest, paid_principal, paid_suspense)
        if not coop:
            self._firm_interest_paid[head] += paid_interest + paid_suspense
            self._firm_principal_paid[head] += paid_principal
        return interest - paid_interest

    def _index_ratio(self) -> float | None:
        """The price index relative to its level at the end of month 12 (I / I_ref, 0-based
        month 11), each January from month 12 on; None in any other month or without the price
        response, NaN while I or I_ref is unknown."""
        if not self.money_config.price_response_enabled:
            return None
        t = self.month
        if t < 12 or t % 12:
            return None
        if math.isnan(self._index_ref) and len(self._index_history) > 11:
            self._index_ref = self._index_history[11]
        return self.price_index / self._index_ref

    def _index_thresholds(self) -> None:
        """Step 2 (price response and `index_thresholds`): each January from month 12 on, the
        income-tax threshold and wealth-tax exemption become round(base x I / I_ref), I the
        index at the end of last month and I_ref the index at the end of month 12 (0-based 11).
        A None threshold stays None; with I or I_ref unknown the base stands. The deposit
        cover (guarantee fund on) is indexed the same way: round(deposit_cover x I / I_ref),
        its base held in month-12 prices."""
        cfg = self.money_config
        if self.fund is not None:
            ratio = self._index_ratio()
            if ratio is not None:
                base = self.banking.deposit_cover
                self._cover = base if math.isnan(ratio) else round(base * ratio)
        if not (cfg.price_response_enabled and cfg.index_thresholds):
            return
        ratio = self._index_ratio()
        if ratio is None:
            return
        base = self._base_policy
        if math.isnan(ratio):
            self.policy = base
            return
        threshold = base.income_tax_threshold
        self.policy = replace(
            base,
            income_tax_threshold=None if threshold is None else round(threshold * ratio),
            wealth_tax_exemption=round(base.wealth_tax_exemption * ratio),
        )

    def _issuance_step(self) -> None:
        """Step 3: the issuance arm issues or withdraws this month's coins.

        The month's target x is floor(issuance_rate * M) or the path's entry (0 past its end).
        The whole-coin amount is trunc(x + carry), shared in equal whole shares among the
        group; what is not shared stays in `_issue_carry` (not money) for next month. A
        negative share is taken from each member, capped at what it holds; the cap's
        shortfall is not carried. C changes by issued minus withdrawn."""
        cfg = self.money_config
        if cfg.issuance_path is not None:
            path = cfg.issuance_path
            x = path[self.month] if self.month < len(path) else 0
        elif cfg.issuance_rate > 0:
            x = math.floor(_exact_fraction(cfg.issuance_rate) * self.total_money())
        else:
            return
        total = x + self._issue_carry
        amount = math.trunc(total)
        if cfg.issuance_target == "everyone":
            members = np.arange(self.config.n_agents)
        elif cfg.issuance_target == "treasury":
            members = None
        else:
            # a public manager is an employee, not an owner (public finance task 3)
            members = np.flatnonzero(self._firm_owner & (self.firm_type != PUBLIC))
        n_members = 1 if members is None else len(members)
        if n_members == 0:
            self._issue_carry = total
            return
        share = int(Fraction(amount, n_members))  # int() truncates toward zero
        self._issue_carry = total - share * n_members
        if share == 0:
            return
        cb = self._cb_bank  # issued coins come from the CB, withdrawn ones go back to it
        if members is None:
            moved = share if share > 0 else -min(-share, self.treasury)
            self.treasury += moved
            if moved > 0:
                self._post(cb, self._treasury_bank, moved)
            else:
                self._post(self._treasury_bank, cb, -moved)
        else:
            # A capitalist head's coins are in `money`; a co-op's or state firm's in `firm_cash`.
            if cfg.issuance_target == "everyone":
                groups = [(self.money, self.deposit_bank, members)]
            else:
                capitalist = self.firm_type[members] == CAPITALIST
                groups = [(self.money, self.deposit_bank, members[capitalist]),
                          (self.firm_cash, self.cash_bank, members[~capitalist])]
            moved = 0
            for balance, at_bank, idx in groups:
                if share > 0:
                    balance[idx] += share
                    moved += share * len(idx)
                    self._post_many(cb, at_bank[idx], share)
                else:
                    taken = np.minimum(balance[idx], -share)
                    balance[idx] -= taken
                    moved -= int(taken.sum())
                    self._post_many(at_bank[idx], cb, taken)
        if moved > 0:
            self._issued += moved
        else:
            self._withdrawn -= moved
        self._issued_net += moved

    def _household_instalments(self) -> None:
        """Step 4 (bank and household credit on): interest accrual, instalments, charge-offs.

        Per agent with loans, each loan's interest accrues and the month's total due is the
        sum over loans of min(instalment, interest + suspense + principal). If the agent's money
        covers it all, every loan is paid, in the order interest, suspense, principal (interest
        above an instalment is capitalised), and the missed count resets; otherwise nothing is
        paid, each loan's interest is capitalised and the missed count rises. Under
        `cash_interest_income` (spec 4.5) unpaid interest is held in suspense instead of
        capitalised. At `hh_chargeoff_months` missed in a row all the agent's loans are written
        off (suspense cancelled) and the agent is barred from credit for `hh_credit_ban` months.
        `agent_instalments` records the total due.

        Under `legal_form`, a capitalist head short of its due first draws the shortfall from
        its firm (`_owner_debt_draw`), at each lender, before the all-or-nothing test.

        With loans at several banks this is all-or-nothing per lender: the agent's own deposit
        bank first, then the others in index order (ruling S9), each with its own missed count,
        charge-off and ban.
        """
        if not self._hh_credit_on:
            return
        if len(self.banks) == 1:
            borrowers = sorted(self.banks[0].hh_loans)
        else:
            borrowers = sorted(set().union(*(bank.hh_loans for bank in self.banks)))
        for agent in borrowers:
            self._agent_instalments[agent] = sum(
                self._instalments_at(b, agent) for b in self._lenders_of(agent)
            )

    def _instalments_at(self, b: int, agent: int) -> int:
        """Step 4 at lender `b`: accrue, then pay every loan there or none; return the due."""
        cfg = self.money_config
        bank = self.banks[b]
        loans = list(bank.hh_loans[agent])
        interest = [bank.accrue_household(loan) for loan in loans]
        due = [
            min(loan.instalment, i + loan.suspense + loan.principal)
            for loan, i in zip(loans, interest)
        ]
        total = sum(due)
        if (self.survival.legal_form and self.firm_type[agent] == CAPITALIST
                and self.money[agent] < total):
            self._owner_debt_draw(agent, total - int(self.money[agent]))
        if self.money[agent] >= total:
            self.money[agent] -= total
            self._post(self.deposit_bank[agent], b, total)
            for loan, i, d in zip(loans, interest, due):
                paid_interest = min(i, d)
                paid_suspense = min(loan.suspense, d - paid_interest)
                if i > paid_interest:
                    self._hh_unpaid_interest(bank, loan, i - paid_interest)
                bank.household_payment(
                    agent, loan, paid_interest, d - paid_interest - paid_suspense,
                    paid_suspense,
                )
            bank.hh_missed[agent] = 0
            return total
        for loan, i in zip(loans, interest):
            if i:
                self._hh_unpaid_interest(bank, loan, i)
        bank.hh_missed[agent] += 1
        if bank.hh_missed[agent] >= cfg.hh_chargeoff_months:
            bank.household_write_off(agent)  # counts the charge-off
            bank.hh_missed[agent] = 0
            bank.ban_until[agent] = self.month + cfg.hh_credit_ban
        return total

    def _lawful_draw(self, head: int) -> int:
        """The most firm `head` may pay its owner now (`legal_form`). A firm with no staff is a
        sole proprietor: all its cash. A company: the lesser of cash less the payroll it still
        owes and step 10's due (the equity-insolvency-free liquidity test) and cash plus book
        capital less what it owes (the balance-sheet test), never below 0 (MBCA 6.40)."""
        cash = int(self.firm_cash[head])
        if len(self._staff[head]) == 0:
            return cash
        liquidity = cash - self._payroll_owed(head) - self._firm_due(head)
        balance = cash + self._book_coins(head) - self._firm_owed(head)
        return max(0, min(liquidity, balance))

    def _owner_debt_draw(self, head: int, gap: int) -> int:
        """Under `legal_form`, firm `head` pays its owner `gap` (the owner's shortfall on its
        household instalments) when `_lawful_draw` covers it, else nothing (a part would not
        save the loan). Firm cash -> owner's deposit, undrawn profit down first then equity,
        the part from undrawn profit booked into `_draws` and the cash flow "draws" (the owner's
        income for self-employed underwriting and `SurvivalRecord.draws`), the part from equity
        booked "equity_returned" (a return of capital, not income). Returns coins moved."""
        if gap <= 0 or self._lawful_draw(head) < gap:
            return 0
        self.firm_cash[head] -= gap
        self.money[head] += gap
        self._post(self.cash_bank[head], self.deposit_bank[head], gap)
        undrawn = min(gap, max(int(self._undrawn[head]), 0))
        self._undrawn[head] -= undrawn
        self._equity[head] -= gap - undrawn
        self._draws[head] += undrawn
        self._cash_flow("draws", undrawn)
        self._cash_flow("equity_returned", gap - undrawn)
        return gap

    def _hh_unpaid_interest(self, bank: Bank, loan: HouseholdLoan, interest: int) -> None:
        """Unpaid household interest: suspended (spec 4.5) or capitalised (today)."""
        if self._cash_on:
            bank.household_suspend(loan, interest)
        else:
            bank.household_capitalise(loan, interest)

    def _firm_unpaid_interest(self, head: int, interest: int, b: int) -> None:
        """Unpaid firm interest at bank `b`: suspended (spec 4.5) or capitalised (today)."""
        if self._cash_on:
            self.banks[b].firm_suspend(head, interest)
        else:
            self.banks[b].firm_capitalise(head, interest)

    def _household_rate_ppb(self) -> int:
        """The household loan rate, monthly ppb: policy rate + `hh_spread`."""
        return monthly_rate_ppb(self.policy_rate + self.money_config.hh_spread)

    def _bank_claim_at_death(self, agent: int) -> None:
        """At a death, before the estate tax (bank and household credit on): the bank's claim
        is the whole coins of the agent's accrued interest, then its suspense, then its principal;
        the estate pays min(claim, money) in that order, and the rest is written off (principal
        a loss, suspense cancelled), so the heir starts with no loans (`_die` clears its missed
        instalments and ban). A firm line stays with the firm.

        With lenders at several banks the estate is split pari passu by claim (`pro_rata_cuts`,
        ruling S9), and each lender applies its part as above."""
        lenders = [b for b, bank in enumerate(self.banks) if agent in bank.hh_loans]
        if not lenders:
            return
        claims = np.array([self._death_claim(b, agent) for b in lenders], dtype=np.int64)
        money = int(self.money[agent])
        paid = min(money, int(claims.sum()))
        for b, part in zip(lenders, pro_rata_cuts(paid, claims).tolist()):
            self._estate_pays(b, agent, part)
            self._post(self.deposit_bank[agent], b, part)
        self.money[agent] = money - paid

    def _death_claim(self, b: int, agent: int) -> int:
        """Bank b's claim on an estate: whole coins of accrued interest, suspense, principal."""
        loans = self.banks[b].hh_loans[agent]
        return (sum(loan.milli for loan in loans) // 1000
                + sum(loan.suspense + loan.principal for loan in loans))

    def _estate_pays(self, b: int, agent: int, coins: int) -> None:
        """`coins` of the estate (at most bank b's claim) paid to b in the order interest,
        suspense, principal; the rest of b's claim is written off."""
        bank = self.banks[b]
        loans = list(bank.hh_loans[agent])
        interest = min(sum(loan.milli for loan in loans) // 1000, coins)
        left = coins - interest
        suspense = []
        for loan in loans:
            suspense.append(min(loan.suspense, left))
            left -= suspense[-1]
        for loan, paid_suspense in zip(loans, suspense):
            principal = min(loan.principal, left)
            left -= principal
            bank.household_payment(agent, loan, interest, principal, paid_suspense)
            interest = 0
        if bank.household_debt(agent) > 0:
            bank.household_write_off(agent)  # removes the loans; counts a charge-off

    def _set_firm_lines(self) -> None:
        """Step 5 (bank and firm credit on): this month's credit lines.

        Every capitalist and co-op head with staff, not banned and not founded this month,
        gets line_limit(OCF, sales, r): sales are last month's revenue (capitalist: the
        owner's; co-op: the firm's) and OCF is sales less last month's wage bill (co-op: its
        member distributions); r is the policy rate plus `firm_spread`. Everyone else gets 0.
        Only the base rate r is stored; the risk premium is added at repayment (step 10).
        """
        if not self._firm_credit_on:
            return
        cfg = self.money_config
        rate = self._base_firm_rate_ppb()
        for bank in self.banks:
            bank.firm_rate_ppb[:] = rate
        self.firm_line[:] = 0
        all_sales, all_wages = self._revenue_last, self._wages_paid_last
        if self._smooth_on:
            age = self._firm_age()
            all_sales = self._sales_window.mean(age, full=True)
            all_wages = self._wages_window.mean(age, full=True)
        kinds = (self.firm_type == CAPITALIST) | (self.firm_type == COOPERATIVE)
        for head in np.flatnonzero(kinds & self._runs_firm):
            head = int(head)
            if self._founded_month[head] == self.month or self._banned(head):
                continue
            sales = int(all_sales[head])
            cash_flow = sales - int(all_wages[head])
            self.firm_line[head] = line_limit(cash_flow, sales, rate, cfg)

    def _wage_resets(self) -> None:
        """Step 6 (price response): wage resets due this month, then the mean wage index and
        every rule that uses <w> (decision 11).

        A capitalist firm founded in month f resets in month t > f with (t - f) a multiple of
        `wage_reset_months`: g = wage_reset_growth(P / P_reset - 1, W0 P_reset / (P0 W) - 1, u),
        P the index at the end of last month and u last month's unemployed share; a NaN ratio
        counts as 0. Under `wage_floor` a cut is dropped if the firm can pay its staff
        round(W <w>) each. W becomes W (1 + g) and P_reset becomes P.

        Under `vacancy_wages` (survival task 6) g = `survival.reset_growth(P / P_reset - 1,
        rent growth, wage_indexation, rent_share under rent_sharing else 0)`, at least 0, with
        no slack term (no u*) and no catch-up; rent growth is the revenue per worker now over
        that at the last reset - 1 (`_revenue_per_worker`; NaN, so 0, at the first reset), and
        the revenue per worker now is stored. Then the raises and cuts (`_wage_changes`), and
        only then the mean wage.
        """
        cfg = self.money_config
        if not cfg.price_response_enabled:
            return
        t = self.month
        p = self.price_index
        u = self._unemployment_last
        u = cfg.u_star if math.isnan(u) else u
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & (self._founded_month >= 0))
        rpw = None
        for h in heads:
            h = int(h)
            age = t - int(self._founded_month[h])
            if age <= 0 or age % cfg.wage_reset_months:
                continue
            if self._solo(h):
                continue  # no one is paid the wage: no contract to index (review I1)
            w = float(self.wage_index[h])
            p_reset = float(self._price_at_reset[h])
            inflation = p / p_reset - 1
            if self._vacancy_wages_on:
                if rpw is None:
                    rpw = self._revenue_per_worker()
                sv = self.survival
                g = reset_growth(inflation, float(rpw[h] / self._rpw_at_reset[h] - 1),
                                 cfg.wage_indexation, sv.rent_share if sv.rent_sharing else 0.0)
                self._rpw_at_reset[h] = rpw[h]
                self.wage_index[h] = max(w * (1 + g), 1.0 / self.config.average_wage)
                self._price_at_reset[h] = p
                continue
            shortfall = (
                float(self._index_at_found[h]) * p_reset / (float(self._price_at_found[h]) * w)
                - 1
            )
            g = wage_reset_growth(
                0.0 if math.isnan(inflation) else inflation,
                0.0 if math.isnan(shortfall) else shortfall,
                u,
                cfg,
            )
            if cfg.wage_floor and g < 0:
                bill = len(self._staff[h]) * round(w * self.config.average_wage)
                if self._credit_money(h) >= bill:
                    g = 0.0
            self.wage_index[h] = max(w * (1 + g), 1.0 / self.config.average_wage)
            self._price_at_reset[h] = p
        if self._vacancy_wages_on:
            self._wage_changes()
        self._set_mean_wage()

    def _revenue_per_worker(self) -> np.ndarray:
        """Per head, revenue per worker now (survival task 6): the revenue window's sum over
        the staff window's sum, over the same rows (the months the firm has existed, at most
        either window); exact, NaN when either sum is 0."""
        cap = self.capital
        rows = np.minimum(self._firm_months(), min(cap.firing_window, cap.investment_window))
        revenue = self._firm_revenue_window.sums(rows)[0].astype(float)
        staff = self._firm_staff_window.sums(rows)[0].astype(float)
        out = np.full(self.config.n_agents, np.nan)
        has = (revenue != 0) & (staff != 0)
        out[has] = revenue[has] / staff[has]
        return out

    def _profit_sums(self) -> np.ndarray:
        """Per head, the sum of the firm's profit rows leaving out its founding month
        (`available = _firm_months() - 1`, ruling N6): the trailing mean profit is negative
        exactly when the sum is (0 with no such row). Task 6's distress cut; task 10 reuses
        it."""
        return self._firm_profit_window.sums(self._firm_months() - 1)[0]

    def _wage_changes(self) -> None:
        """Step 6 after the resets (`vacancy_wages`, survival task 6): each capitalist head in
        index order changes its own wage index (no head reads another's change; the order only
        fixes the sequence of draws, all from `_survival_rng`). With eps = random x
        `raise_step`:

        - cut, W (1 - eps), after `cut_patience` months in a row without a vacancy (the count
          then restarts) or in distress: funds (`_firm_funds` under `firm_books`, else
          `_owner_net_money`) below last 10b's `_buffer` and a negative trailing mean profit
          (`_profit_sums`);
        - otherwise raise, W (1 + eps), when last month's vacancy went unfilled and the funds
          are not below the buffer (ruling N5), kept only if a hire still pays at the new
          posted wage (`_hire_pays_at`);
        - otherwise the wage holds.

        The float index moves; only the paid wage rounds. Counted in `_raises`, `_cuts`."""
        self._raises = 0
        self._cuts = 0
        sv = self.survival
        profit = self._profit_sums()
        for head in np.flatnonzero(self.firm_type == CAPITALIST).tolist():
            if self._solo(head):
                continue  # no wage contract to raise or cut (review I1)
            funds = self._firm_funds(head) if sv.firm_books else self._owner_net_money(head)
            short = funds < int(self._buffer[head])
            cut = short and profit[head] < 0
            if self._full_months[head] >= sv.cut_patience:
                cut = True
                self._full_months[head] = 0
            if cut:
                eps = float(self._survival_rng.random()) * sv.raise_step
                self.wage_index[head] = float(self.wage_index[head]) * (1 - eps)
                self._cuts += 1
            elif self._unfilled[head] and not short:
                eps = float(self._survival_rng.random()) * sv.raise_step
                index = float(self.wage_index[head]) * (1 + eps)
                if self._hire_pays_at(head, posted_wage(index, self.config.average_wage)):
                    self.wage_index[head] = index
                    self._raises += 1

    def _hire_pays_at(self, head: int, wage: int) -> bool:
        """Whether one more hire still passes step 6c's tests at posted wage `wage`: n + 1
        within n_MR at p_hat and within the one affordability rule (`_affordable_staff`, credit
        money now, no one paid yet). Its only caller, `_wage_changes`, skips solo firms (no
        wage contract to raise), so `head` always has staff here."""
        n = len(self._staff[head]) + 1
        if self._affordable_staff(head, self._credit_money(head), 0, wage) < n:
            return False
        return self._staff_wanted_at(head, n, wage) >= n

    def _vacancy_history(self) -> None:
        """Step 1d (`vacancy_wages`): per capitalist head that posted at last month's step 6c
        (founded before last month), `_unfilled` = it posted vacancies, F1 did not withdraw them
        (`_vacancy_withdrawn`, task 6 m3: a firm that has just fired is not short of workers) and it
        hired no one through them, and `_full_months` + 1 when it posted none, else 0. Every
        other head: False, 0."""
        posted = (self.firm_type == CAPITALIST) & (self._founded_month < self.month - 1)
        had = self._vacancies_start > 0
        self._unfilled = posted & had & ~self._vacancy_withdrawn & (self._hires == 0)
        self._full_months = np.where(posted & ~had, self._full_months + 1, 0)

    def _clear_wage_history(self, head: int) -> None:
        """A firm founded or ended at `head` starts afresh: no unfilled flag, no months without
        a vacancy, no revenue per worker at a reset, no buffer (survival task 6)."""
        self._unfilled[head] = False
        self._full_months[head] = 0
        self._rpw_at_reset[head] = math.nan
        self._buffer[head] = 0
        self._outlays_mean[head] = 0

    def _set_buffers(self) -> None:
        """Step 10b after the outlay push (ruling S2): per capitalist head, `_buffer` =
        `buffer_coins(outlay-window sum, k, payroll, buffer_days)`, the payroll under posted
        wages the one owed next month (posted wage x current staff, so a hire after payday, a
        mover paid elsewhere this month or a raise is covered: task 10 review), else the wages
        paid this month; and
        `_outlays_mean` = sum // k (0 with no row), k the months the firm has existed in the
        window; 0 for every other head. Read at next month's step 6 (the distress cut)."""
        sums, ks = self._firm_outlay_window.sums(self._firm_months())
        days = self.survival.buffer_days
        self._buffer[:] = 0
        self._outlays_mean[:] = 0
        for head in np.flatnonzero(self.firm_type == CAPITALIST).tolist():
            k = int(ks[head])
            if self._posted_on:  # the payroll owed next month (task 10 review)
                payroll = self._posted(head) * len(self._staff[head])
            else:
                payroll = int(self._agent_wages_paid[head])
            self._buffer[head] = buffer_coins(int(sums[head]), k, payroll, days)
            self._outlays_mean[head] = int(sums[head]) // k if k else 0

    def _mean_index(self) -> float:
        """Staff-weighted mean wage index of capitalist firms; 1.0 with none."""
        heads = np.flatnonzero((self.firm_type == CAPITALIST) & self._firm_owner)
        if len(heads) == 0:
            return 1.0
        staff = np.array([len(self._staff[h]) for h in heads], dtype=float)
        return float((self.wage_index[heads] * staff).sum() / staff.sum())

    def _set_mean_wage(self) -> None:
        """<w> scaled by the mean index: twice <w>, <w> itself, the state wage and the co-op
        floor (exact, so at index 1 each equals its value at construction)."""
        mean = self._mean_index()
        self._mean_wage_index = mean
        config = self.config
        if self._posted_on:
            self._set_mean_posted_wage(mean)
            return
        self._two_avg_wage = max(round(mean * (config.wage_min + config.wage_max)), 1)
        self._avg_wage = mean * config.average_wage
        self._state_wage = max(
            round((1 + self.system.state_wage_premium) * mean * config.average_wage), 1
        )
        self._coop_floor = math.ceil(
            _exact_fraction(self.system.coop_income_floor)
            * Fraction(mean)
            * Fraction(config.wage_min + config.wage_max, 2)
        )

    def _set_mean_posted_wage(self, mean_index: float) -> None:
        """Under `posted_wage` (survival task 3): <w> is the staff-weighted mean posted wage
        (`_mean_posted`), or with no staffed capitalist firm the posted wage at the mean index
        (`posted_wage(mean_index, average_wage)`, which is then `average_wage` rounded, since the
        mean index is 1.0 with none; ruling S5). Twice <w>, the state wage and the co-op floor
        follow it as they follow <w> without posted wages."""
        w = self._mean_posted()
        if w is None:
            w = float(posted_wage(mean_index, self.config.average_wage))
        self._avg_wage = w
        self._two_avg_wage = max(round(2 * w), 1)
        self._state_wage = max(round((1 + self.system.state_wage_premium) * w), 1)
        self._coop_floor = math.ceil(_exact_fraction(self.system.coop_income_floor)
                                     * Fraction(w))

    def _household_borrowing(self) -> None:
        """Step 7 (bank and household credit on): household borrowing, in index order.

        An agent not banned, with expected income y > 0 (`_expected_income`: last month's, or
        the trailing mean under `smooth_underwriting`, which also skips agents with a loan) and
        money below `hh_borrow_trigger` x y, borrows X = the least of floor(`hh_borrow_target`
        x y) - money, floor(`hh_debt_cap` x y) - debt, the largest principal whose instalment
        fits floor(`hh_dsti_cap` x y) less the instalments already due, the bank's room and its
        exposure room for the agent (`_exposure_room`); only if X >= 1. A loan the rules allow
        that the room or cap cuts below 1 is a refusal (counted; the `credit_refused`
        trigger). The rate is the policy rate + `hh_spread`, fixed for the loan's life, over
        `hh_loan_term` months. Loans stack.

        Under `hh_smoothing_trigger` (spec 4.4) the reflex trigger and target are replaced:
        with ybar the trailing-mean income (`_trailing_income`, whether or not
        `smooth_underwriting` is on), an agent with ybar > 0 borrows only if its money and last
        month's income (this month's is not yet known at step 7) are both below ybar, and
        X = the least of ybar - money, floor(`hh_debt_cap` x y) - debt and the bank's room,
        then cut by the payment cap on y, with y = `_expected_income`. The ban and, under
        `smooth_underwriting`, the no-top-up rule still apply.

        Under `self_employed_underwriting` both ybar and y pass through `_verified_income`
        (a capitalist head is underwritten on its own firm's months only).
        """
        if not self._hh_credit_on:
            return
        cfg = self.money_config
        rate = self._household_rate_ppb()
        smoothing = cfg.hh_smoothing_trigger
        trigger = _exact_fraction(cfg.hh_borrow_trigger)
        target = _exact_fraction(cfg.hh_borrow_target)
        debt_cap = _exact_fraction(cfg.hh_debt_cap)
        dsti_cap = _exact_fraction(cfg.hh_dsti_cap)
        income = self._expected_income()
        verify = cfg.self_employed_underwriting
        if verify:
            income = self._verified_income(income)
        if smoothing:
            if cfg.smooth_underwriting:
                ybar = income
            else:
                ybar = self._trailing_income()
                if verify:
                    ybar = self._verified_income(ybar)
            candidates = np.flatnonzero(ybar > 0)
        else:
            candidates = np.flatnonzero(income > 0)
        for agent in candidates:
            agent = int(agent)
            lender = int(self.deposit_bank[agent])
            bank = self.banks[lender]  # households borrow at their own bank
            y = int(income[agent])
            money = int(self.money[agent])
            if smoothing:
                gap = int(ybar[agent])
                if (money >= gap or int(self._income_last[agent]) >= gap
                        or self._banned(agent)):
                    continue
            elif money >= trigger * y or self._banned(agent):
                continue
            if self._smooth_on and self._has_hh_loan(agent):
                continue  # no top-up: a loan outstanding (or an instalment missed) stops credit
            allowed = min(
                (gap - money) if smoothing else math.floor(target * y) - money,
                math.floor(debt_cap * y) - self._household_debt(agent),
            )
            x = min(allowed, bank.room(cfg), self._exposure_room(lender, agent))
            if x < 1:
                if allowed >= 1:
                    # refused if the payment cap allowed a loan too (X >= 1 by the rules)
                    budget = math.floor(dsti_cap * y) - self._instalments_due(agent)
                    if max_principal(budget, rate, cfg.hh_loan_term, 1) >= 1:
                        self._hh_refusals += 1
                        self._set_trigger(_AGENT_ACCOUNT, "credit_refused", agent)
                continue
            # the payment cap last, searched only up to the other three (same X, less work)
            budget = math.floor(dsti_cap * y) - self._instalments_due(agent)
            x = max_principal(budget, rate, cfg.hh_loan_term, x)
            if x < 1:
                continue
            bank.lend_household(agent, x, rate, cfg.hh_loan_term)
            self.money[agent] += x
            self._post(lender, self.deposit_bank[agent], x)

    def _firm_founded(self, head: int) -> None:
        """A firm is founded by `head` this month (H1, any type). Runs whenever money is on.

        With the price response, a capitalist firm's wage index starts at the staff-weighted
        mean of the capitalist firms (`new_firm_wage_index` "mean") or 1; co-op and state heads
        keep index 1 (co-ops pay no wages, the state wage follows the mean index). P0 and the
        reset price are set at step 17 (`_set_founding_prices`). The firm's cash bank is the
        head's deposit bank. Under `firm_types` a capitalist firm's log type is drawn from its
        stationary law, type_sd x one `_firm_rng` normal (plan B task 3), and under
        `learning_exit` its owner's prior is set (`_set_prior`, task 4)."""
        self._founded_month[head] = self.month
        self.cash_bank[head] = self.deposit_bank[head]
        self._clear_wage_history(head)
        if self._types_on and self.firm_type[head] == CAPITALIST:
            self._log_theta[head] = self.survival.type_sd * float(
                self._firm_rng.standard_normal())
        if self._learning_on and self.firm_type[head] == CAPITALIST:
            self._set_prior(head)
        cfg = self.money_config
        if not cfg.price_response_enabled:
            return
        index = 1.0
        if self.firm_type[head] == CAPITALIST and cfg.new_firm_wage_index == "mean":
            index = self._mean_index()
        self.wage_index[head] = index
        self._index_at_found[head] = index
        self._price_at_found[head] = math.nan
        self._price_at_reset[head] = math.nan

    def _money_after_clearing(self) -> None:
        """Step 10, after clearing: firm interest and repayment, rollover or default."""
        self._firm_repayments()

    def _firm_repayments(self) -> None:
        """Step 10, after clearing (bank and firm credit on): interest, repayment, rollover or
        default of every head with debt.

        The rate is set first: the base rate plus, with `firm_risk_premium`, risk_premium(PD),
        PD of the balance plus suspense (what the firm owes) against the cash flow the line
        used (last month's), capped at `firm_pd_target` (the line is built to keep PD at or
        below it, so the premium stays at most 12 p* / (1 - p*), and PD = 1 never divides by
        zero). Then interest accrues and the due amount, interest + suspense + ceil(balance /
        `firm_loan_term`), is paid in the order interest, suspense, principal, from this
        month's revenue and then the rest of the account (spec 3.3), as far
        as the account goes: the owner's money (capitalist, also after the firm has closed:
        the owner is liable; the firm's cash under `firm_books` while it is a capitalist firm)
        or the co-op's cash. If some is
        unpaid and the firm is alive and passes the test on this month (PD of what is owed,
        balance + unpaid interest + suspense, at most `firm_pd_target`, what is owed at most
        `firm_credit_cap` x this month's sales), the rest rolls and unpaid interest is
        capitalised (suspended under `cash_interest_income`). Otherwise everything owed is paid
        from what is left in the account, and any shortfall is a default (`_firm_default`;
        unpaid interest is capitalised and written off, or suspended and cancelled).
        A co-op's this-month cash flow is its revenue less last month's distributions (this
        month's come after, at step 11). Under `smooth_underwriting` the sales and wages of the
        test, and the premium's cash flow, are trailing means (`_trailing_firm_tests`).

        With several banks the step runs per head in index order (`_repay_head`), over the
        banks it owes (controller ruling for Task 10): the PD, the rollover test and the default
        judge the firm's total debt across them (`_firm_owed`, the credit register); each lender
        charges the rate and accrues interest on its own balance, and every payment from the
        account is split over the lenders pari passu by amount due (`pro_rata_cuts`), so a
        lender left short writes off its own rest. With one lender this is the one-bank rule.
        Afterwards a `second_bank` no longer owed anything ends (-1).
        """
        if not self._firm_credit_on:
            return
        tests = self._trailing_firm_tests() if self._smooth_on else None
        if self._pricing_on:
            self._count_loan_months()
        for head in np.flatnonzero(self._firm_debt_total() > 0).tolist():
            self._repay_head(head, tests)
        self._owner_debt &= self._firm_debt_total() > 0
        for head in np.flatnonzero(self.second_bank >= 0).tolist():
            second = self.banks[int(self.second_bank[head])]
            if second.firm_debt[head] == 0 and second.firm_suspense[head] == 0:
                self.second_bank[head] = -1  # nothing owed there: the relationship ends

    def _due_at(self, bank: Bank, head: int, interest: int) -> int:
        """Step 10's due at one lender: this month's `interest`, the suspense and the
        instalment ceil(balance / `firm_loan_term`)."""
        return (interest + int(bank.firm_suspense[head])
                + -(-int(bank.firm_debt[head]) // self.money_config.firm_loan_term))

    def _firm_due(self, head: int) -> int:
        """What step 10 would ask of the firm now (`_due_at` over the banks it owes principal),
        its interest accrued at each lender's current rate with its milli-coin carry, without
        accruing it: the instalment the investment budget keeps under `firm_books`."""
        due = 0
        for bank in self.banks:
            debt = int(bank.firm_debt[head])
            if debt > 0:
                interest = accrue_interest(debt, int(bank.firm_rate_ppb[head]),
                                           int(bank.firm_milli[head]))[0]
                due += self._due_at(bank, head, interest)
        return due

    def _repay_head(self, head: int, tests: dict[str, np.ndarray] | None) -> None:
        """Step 10 for one head with debt at its lenders (the banks it owes principal, in
        index order), judged on the firm's total debt across them (the credit register)."""
        cfg = self.money_config
        lenders = [b for b, bank in enumerate(self.banks) if bank.firm_debt[head] > 0]
        banks = [self.banks[b] for b in lenders]
        base = self._base_firm_rate_ppb()
        p_star = cfg.firm_pd_target
        coop = self._is_coop_debt(head)
        rates = [base] * len(lenders)
        if cfg.firm_risk_premium:
            if self._smooth_on:
                cash_flow_last = int(tests["line_cash_flow"][head])
            else:
                cash_flow_last = int(self._revenue_last[head]) - int(self._wages_paid_last[head])
            # PD of what the firm owes at every bank, as in the rollover test
            pd = min(self._firm_pd(cash_flow_last, self._firm_owed(head), base), p_star)
            rate = monthly_rate_ppb(self.policy_rate + cfg.firm_spread + risk_premium(pd))
            rates = [rate] * len(lenders)
            main = self._main_bank(head)
            if self._pricing_on and any(b != main for b in lenders):
                # spec 4b-d: a bank other than the main bank has no record of the firm and
                # prices on the class hazard of its age, within the same cap
                young = self.month - int(self._founded_month[head]) < _YOUNG_FIRM_MONTHS
                hazard = self._class_hazard(young)
                outside = min(max(pd, hazard), p_star)
                rate_out = monthly_rate_ppb(
                    self.policy_rate + cfg.firm_spread + risk_premium(outside))
                rates = [rate if b == main else rate_out for b in lenders]
        interest, dues = [], []
        for bank, rate in zip(banks, rates):
            bank.firm_rate_ppb[head] = rate
            interest.append(bank.accrue_firm(head))
            dues.append(self._due_at(bank, head, interest[-1]))
        if coop:
            account = int(self.firm_cash[head])
            sales = int(self._coop_revenue[head])
            wages = int(self._wages_paid_last[head])
            alive = True  # a co-op's debt is settled when the co-op ends
        else:
            # the owner's money; a capitalist books firm's cash (task 8)
            account = self._firm_funds(head)
            sales = int(self._agent_revenue[head])
            wages = int(self._agent_wages_paid[head])
            alive = self.firm_type[head] == CAPITALIST and self._runs(head)
        if self._smooth_on:
            kind = "coop" if coop else "capitalist"
            sales = int(tests[kind + "_sales"][head])
            wages = int(tests[kind + "_wages"][head])
        due = sum(dues)
        if not coop and account < due and self._inject(head, due - account):
            account = self._firm_funds(head)  # the owner injected (task 9)
        pay = max(min(due, account), 0)
        parts = pro_rata_cuts(pay, np.array(dues, dtype=np.int64)).tolist()
        left = [self._repay_firm(head, coop, part, i, b)
                for b, part, i in zip(lenders, parts, interest)]
        if pay == due:
            return
        owed_at = [int(bank.firm_debt[head]) + i + int(bank.firm_suspense[head])
                   for bank, i in zip(banks, left)]
        owed = sum(owed_at)
        if (
            alive
            and owed <= math.floor(cfg.firm_credit_cap * sales)
            and self._firm_pd(sales - wages, owed, base) <= p_star
        ):
            for b, i in zip(lenders, left):
                if i:
                    self._firm_unpaid_interest(head, i, b)
            return
        # after a first-round shortfall the account is empty, so this pay is 0 (kept as the
        # one-bank rule wrote it)
        account = int(self.firm_cash[head]) if coop else self._firm_funds(head)
        if not coop and account < owed and self._inject(head, owed - account):
            account = self._firm_funds(head)  # the owner injected for the called line
        pay = max(min(owed, account), 0)
        parts = pro_rata_cuts(pay, np.array(owed_at, dtype=np.int64)).tolist()
        for b, part, i, owed_b in zip(lenders, parts, left, owed_at):
            i = self._repay_firm(head, coop, part, i, b)
            if part == owed_b:
                continue
            if i:
                self._firm_unpaid_interest(head, i, b)
            self._firm_default(head, ban=True, b=b)

    def _trailing_firm_tests(self) -> dict[str, np.ndarray]:
        """Step 10 under `smooth_underwriting`: per head, the trailing-window figures of the
        rollover test over the full window, months before founding (age a) counting as zero,
        and the cash flow its line used at step 5 (for the risk premium). A capitalist's sales
        and wages include this month's; a co-op's revenue includes this month's, its wages
        (member distributions) are the window's, since this month's come after, at step 11."""
        age = self._firm_age()
        sales, wages = self._sales_window, self._wages_window
        return {
            "line_cash_flow": sales.mean(age, full=True) - wages.mean(age, full=True),
            "capitalist_sales": sales.mean_with(self._agent_revenue, age, full=True),
            "capitalist_wages": wages.mean_with(self._agent_wages_paid, age, full=True),
            "coop_sales": sales.mean_with(self._coop_revenue, age, full=True),
            "coop_wages": wages.mean(age, full=True),
        }

    def _money_month_end_bank(self) -> None:
        """Step 15, after deaths and before welfare: the bank's month end. Under
        `deposit_rates` deposit interest is paid first and next month's deposit rates are set
        last; under `main_bank_pricing` the month's loan-months and defaults join the class
        hazard's window."""
        if self._deposit_rates_on:
            self._pay_deposit_interest()
        self._bank_month_end()
        if self._deposit_rates_on:
            self._update_deposit_rates()
        if self._pricing_on:
            self._push_hazard_month()

    def _update_price_index(self) -> None:
        """This month's price level and the index (mean of the last `price_index_months`
        levels); a month without prices keeps the index and has inflation 0."""
        t = self.month
        level = price_level(self._month_price, self._month_goods_sold)
        self._price_level = level
        if not math.isnan(level):
            if self._levels and self._levels[-1][0] == t:  # called again this month
                self._levels[-1] = (t, level)
            else:
                self._levels.append((t, level))
            del self._levels[: -self.money_config.price_index_months]
            self.price_index = float(np.mean([x for _, x in self._levels]))
        history = self._index_history
        while len(history) <= t:
            history.append(math.nan)
        history[t] = self.price_index
        previous = history[t - 1] if t >= 1 else math.nan
        if math.isnan(previous) or math.isnan(self.price_index):
            self._inflation_month = math.nan
        elif math.isnan(level):
            self._inflation_month = 0.0
        else:
            self._inflation_month = self.price_index / previous - 1
        year_ago = history[t - 12] if t >= 12 else math.nan
        if math.isnan(year_ago) or math.isnan(self.price_index):
            self._inflation_year = math.nan
        else:
            self._inflation_year = self.price_index / year_ago - 1

    def _set_founding_prices(self) -> None:
        """Step 17 (price response): P0 and the reset price of the capitalist firms founded this
        month are the index at this month's end."""
        if not self.money_config.price_response_enabled:
            return
        new = (self._founded_month == self.month) & (self.firm_type == CAPITALIST)
        self._price_at_found[new] = self.price_index
        self._price_at_reset[new] = self.price_index

    def _update_policy_rate(self) -> None:
        """The policy rate for next month: fixed, or the Taylor rule on the rate in force,
        annual inflation (the target while it is undefined) and the unemployed share now."""
        cfg = self.money_config
        self._rate_in_force = self.policy_rate
        if cfg.policy_rate_rule == "fixed":
            self.policy_rate = cfg.policy_rate
            return
        inflation = self._inflation_year
        if math.isnan(inflation):
            inflation = cfg.inflation_target
        if self._u_rule == "fixed":
            unemployment = self._unemployed_share()
        else:
            unemployment = self._taylor_unemployment()
        self.policy_rate = taylor_rate(self.policy_rate, inflation, unemployment, cfg)
