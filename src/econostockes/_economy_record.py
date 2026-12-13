"""Monthly record builders (`MonthRecord` and its sub-records) for `Economy`."""

import math
from dataclasses import asdict

import numpy as np

from econostockes.bank import BankMonth
from econostockes.record import (
    SPENDING,
    WAGES,
    BanksRecord,
    CapitalRecord,
    MonetaryRecord,
    MonthRecord,
    SurvivalRecord,
)
from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, PUBLIC, STATE


class _RecordMixin:
    """Builds `MonthRecord`, `MonetaryRecord`, `BanksRecord`, `SurvivalRecord`, `CapitalRecord`."""

    def _monetary_record(self) -> MonetaryRecord:
        """Step 18: the month's `MonetaryRecord`; M at this month end is kept for the next."""
        money = self.total_money()
        change = money - self._money_last
        self._money_last = money
        if self.banks:
            # sums over banks; a head with debt at two banks counts once (ruling S7)
            months = [asdict(bank.month) for bank in self.banks]
            month = {key: sum(m[key] for m in months) for key in months[0]
                     if key != "failure_episodes"}  # per bank: only `BanksRecord` has it
            loans = sum(bank.loans for bank in self.banks)
            equity = sum(bank.equity for bank in self.banks)
            had_debt = np.zeros(self.config.n_agents, dtype=bool)
            firm_debt = np.zeros(self.config.n_agents, dtype=np.int64)
            for bank in self.banks:
                had_debt |= bank.firm_had_debt
                firm_debt += bank.firm_debt + bank.firm_suspense
            firms_with_loan = int(np.count_nonzero(had_debt))
            # firms that defaulted, each once however many lenders wrote it off
            month["firm_defaults"] = int(np.count_nonzero(self._defaulted))
            agent_debt = self._household_debts()
        else:
            month = asdict(BankMonth())
            month.pop("failure_episodes")  # per bank: only `BanksRecord` has it
            loans = equity = firms_with_loan = 0
            agent_debt = np.zeros(self.config.n_agents, dtype=np.int64)
            firm_debt = np.zeros(self.config.n_agents, dtype=np.int64)
        return MonetaryRecord(
            price_level=self._price_level,
            price_index=self.price_index,
            inflation_month=self._inflation_month,
            inflation_year=self._inflation_year,
            policy_rate=self._rate_in_force,
            mean_wage_index=self._mean_wage_index,
            money_stock=money,
            money_change=change,
            loans=loans,
            bank_equity=equity,
            created=self.money_created(),
            identity_gap=self.money_identity_gap(),
            issued=self._issued,
            withdrawn=self._withdrawn,
            firms=int(np.count_nonzero(
                (self.firm_type == CAPITALIST) | (self.firm_type == COOPERATIVE)
            )),
            firms_with_loan=firms_with_loan,
            households_with_debt=int(np.count_nonzero(agent_debt)),
            **month,
            agent_debt=agent_debt,
            agent_instalments=self._agent_instalments.copy(),
            agent_income=(self._income_used if self._smooth_on else self._income_last).copy(),
            agent_bank_payout=self._agent_bank_payout.copy(),
            firm_debt=firm_debt,
            wage_index=self.wage_index.copy(),
            banks=self._banks_record() if self._banks_record_on else None,
        )

    def _banks_record(self) -> BanksRecord:
        """Step 18: each bank's books (`record.BanksRecord`)."""
        banks = self.banks

        def each(get) -> np.ndarray:
            return np.array([get(bank) for bank in banks], dtype=np.int64)

        deposits = self.deposits_by_bank()
        positions = self._books.month_positions()
        return BanksRecord(
            reserves=each(lambda bank: bank.reserves),
            deposits=deposits,
            loans=each(lambda bank: bank.loans),
            equity=each(lambda bank: bank.equity),
            advances=each(lambda bank: bank.advances),
            new_loans=each(lambda bank: bank.month.new_loans),
            firm_write_offs=each(lambda bank: bank.month.firm_write_offs),
            hh_write_offs=each(lambda bank: bank.month.hh_write_offs),
            firm_defaults=each(lambda bank: bank.month.firm_defaults),
            interest_paid=each(lambda bank: bank.month.interest_paid),
            book_gap=self._books.gaps(deposits),
            deposit_rate=self._deposit_rates(),
            bail_in=each(lambda bank: bank.month.bail_in),
            fund_paid=each(lambda bank: bank.month.dgs_paid_in),
            insolvent=np.array([bank.insolvent for bank in banks], dtype=bool),
            dgs_fund=0 if self.fund is None else self.fund.balance,
            fund_debt=0 if self.fund is None else self.fund.debt,
            covered_deposits=0 if self.fund is None else self.covered_deposits(),
            cover=self._cover if self.fund is not None else 0,
            covered_by_bank=None if self.fund is None else self.covered_by_bank(),
            fund_created=0 if self.fund is None else self.fund.created,
            insured_cut=self._insured_cut,
            net_position=positions[:-1],
            cb_position=int(positions[-1]),
            net_sum=int(positions.sum()),
            gross_cleared=self._books.month_gross,
            facility_draws=each(lambda bank: bank.facility_draws),
            illiquid=np.array([bank.illiquid for bank in banks], dtype=bool),
            slf_interest=each(lambda bank: bank.slf_interest),
            reviews=self._reviews,
            trigger_reviews=self._trigger_reviews.copy(),
            hh_switches=self._hh_switches,
            firm_switches=self._firm_switches,
            deposit_bank=self.deposit_bank.copy(),
            cash_bank=self.cash_bank.copy(),
            cash_accounts=self._cash_accounts(),
            firm_refusals=self._firm_refusals,
            hh_refusals=self._hh_refusals,
            **self._lender_totals(),
            deposit_interest=each(lambda bank: bank.month.deposit_interest),
            failure_episodes=each(lambda bank: bank.month.failure_episodes),
            zero_equity=np.array([bank.equity <= 0 for bank in banks], dtype=bool),
        )

    def _lender_totals(self) -> dict[str, int]:
        """The record's firm-debt split (spec 4b-e): principal at every bank, at each head's
        main bank and at its second bank, and the heads owing two banks or more."""
        debt = np.array([bank.firm_debt for bank in self.banks], dtype=np.int64)  # (B, N)
        heads = np.arange(self.config.n_agents)
        use_cash = np.isin(self.firm_type, (COOPERATIVE, STATE))
        if self._books_on:
            use_cash |= self.firm_type == CAPITALIST
        main = np.where(use_cash, self.cash_bank, self.deposit_bank)
        second = self.second_bank
        has_second = (second >= 0) & (second != main)  # a switch may make it the main bank
        return dict(
            firm_debt_total=int(debt.sum()),
            main_bank_debt=int(debt[main, heads].sum()),
            second_bank_debt=int(debt[second[has_second], heads[has_second]].sum()),
            firms_two_banks=int(np.count_nonzero((debt > 0).sum(axis=0) >= 2)),
        )

    def _record(self) -> MonthRecord:
        k = self.graph.n_nodes
        classes = self.class_of()
        counts = np.zeros((k, 3), dtype=np.int64)
        np.add.at(counts, (self.home, classes), 1)
        node_money = np.zeros(k, dtype=np.int64)
        np.add.at(node_money, self.home, self.money)
        flows = self._flows.copy()
        for t in (SPENDING, WAGES):  # money that stays at its node is not a flow
            np.fill_diagonal(flows[t], 0)
        return MonthRecord(
            month=self.month,
            total_money=self.total_money(),
            class_counts=counts,
            node_money=node_money,
            price=self._month_price.copy(),
            goods_sold=self._month_goods_sold.copy(),
            flows=flows,
            wage_bill=self._wage_bill,
            revenue=self._revenue,
            agent_money=self.money.copy(),
            agent_home=self.home.copy(),
            agent_class=classes,
            treasury=self.treasury,
            taxes=self._taxes.copy(),
            welfare=self._welfare.copy(),
            deaths=self._deaths,
            agent_revenue=self._agent_revenue.copy(),
            agent_wages_paid=self._agent_wages_paid.copy(),
            agent_wage_income=self._agent_wage_income.copy(),
            agent_welfare=self._agent_welfare.copy(),
            agent_firm=np.where(
                self._runs_firm | (self.firm_type == PUBLIC),
                np.arange(self.config.n_agents, dtype=np.int64), self.employer
            ),
            firm_type=self.firm_type.copy(),
            firm_cash=self.firm_cash.copy(),
            firm_sold=self._firm_sold.copy(),
            agent_member_income=self._agent_member_income.copy(),
            bailouts=self._bailouts,
            monetary=self._monetary_record() if self._money_on else None,
            capital=self._capital_record() if self._capital_records else None,
            survival=self._survival_record() if self._survival_records else None,
            public=self._public_record() if self._pf_on else None,
            spent=self._month_spent.copy() if self.config.record_spenders else None,
            spender_hhi=(self._month_spender_hhi.copy()
                         if self.config.record_spenders else None),
        )

    def _survival_record(self) -> SurvivalRecord:
        """Step 18 (survival plan A): the month's `SurvivalRecord`; reads state, draws nothing.
        Every field is 0 (NaN, False) until the task that fills it."""
        n = self.config.n_agents

        def zeros() -> np.ndarray:
            return np.zeros(n, dtype=np.int64)

        posted = zeros()
        if self._posted_on:
            for h in np.flatnonzero(self.firm_type == CAPITALIST).tolist():
                posted[h] = self._posted(h)
        vacancies = self._vacancies_start.copy() if self._search_on else zeros()
        hires = self._hires.copy() if self._search_on else zeros()
        seekers = 0
        if self._search_on:
            seekers = int(np.count_nonzero((self.employer < 0) & (self.firm_type == NO_FIRM)))
        return SurvivalRecord(
            posted_wage=posted, vacancies=vacancies, hires=hires, draws=self._draws.copy(),
            injected=self._injected.copy(), equity=self._equity.copy(),
            buffer=self._buffer.copy(), undrawn=self._undrawn.copy(),
            outlays=self._outlays_mean.copy(),
            reservation=self._reservation.copy(),
            arrears=self._arrears | self._arrears_month,
            searching_unemployed=seekers, vacancies_total=int(vacancies.sum()),
            job_to_job=self._job_to_job, arrears_quits=self._arrears_quits,
            foundings=self._foundings, raises=self._raises, cuts=self._cuts,
            recoveries=sum(int(bank.recovered) for bank in self.banks),
            firm_cash_gap=self.firm_cash_gap(),
            u_star=(sum(self._u_hist) / len(self._u_hist)
                    if self._u_rule != "fixed" and self._u_hist else math.nan),
            vu=self._vu_now,
            log_theta=self._log_theta.copy(), belief_mean=self._belief_mean.copy(),
            belief_var=self._belief_var.copy(), customer_stock=np.where(self.firm_type == CAPITALIST, self._customer_stock, np.nan),
            observation=self._obs_month.copy(), producers=self._producers_record(),
            owner_h=self._owner_h.copy(), solo_firms=self._solo_count(),
            occupational_foundings=self._occupational_month,
            learning_exits=self._learning_month,
            **self._pool_record(),
        )

    def _producers_record(self) -> np.ndarray:
        """Per head, `_producers` of its firm (0 for an agent with no firm)."""
        out = np.zeros(self.config.n_agents, dtype=np.int64)
        for h in np.flatnonzero(self.firm_type != NO_FIRM).tolist():
            out[h] = self._producers(h)
        return out

    def _solo_count(self) -> int:
        """The solo capitalist firms (`_solo`): 0 unless `working_owner`."""
        if not self._owner_on:
            return 0
        return sum(not self._staff[h] for h in np.flatnonzero(self.firm_type == CAPITALIST))

    def _pool_record(self) -> dict[str, int]:
        """The month's profit-pool terms (spec section 6, task 11), in coins at markets with
        goods: profit = capitalist revenue (pre-tax) - capitalist wages paid (every wage not
        paid by a state firm); `owner_spending` the E1 spending of capitalist heads, dormant
        included, classed at spend time; `investment` the capital orders; `nonowner_net_saving`
        capitalist wages - everyone else's E1 spending; `noncapitalist_revenue` the revenue
        booked to co-op or state firm cash or the treasury; `government_spending` the
        government purchases (public finance task 4, 0 off; a refunded share is not demand).
        profit = owner_spending + investment + government_spending - nonowner_net_saving -
        noncapitalist_revenue, exactly, since revenue = final spending (preflight B4, S7)."""
        p = self._pool
        return {"profit": p["capitalist_revenue"] - p["capitalist_wages"],
                "owner_spending": p["owner_spending"], "investment": p["investment"],
                "nonowner_net_saving": p["capitalist_wages"] - p["other_spending"],
                "noncapitalist_revenue": p["noncapitalist_revenue"],
                "government_spending": p["government_spending"]}

    def _capital_record(self) -> CapitalRecord:
        """Step 18 (capital plan A): the month's `CapitalRecord`; reads state, draws nothing."""
        n = self.config.n_agents
        has_firm = self.firm_type != NO_FIRM
        capitalist = self.firm_type == CAPITALIST
        debt = self._household_debts()
        owed = np.zeros(n, dtype=np.int64)
        for bank in self.banks:
            owed += bank.firm_debt + bank.firm_suspense
        step = self.month - 1  # the record is made after the month counter moved on
        units = np.array([self.capital_units(h) for h in range(n)], dtype=np.int64)
        book = np.array([self._book_coins(h, step) if self._vintages[h] else 0
                         for h in range(n)], dtype=np.int64)
        # A capitalist head's net worth is the exit rule's `_net_worth` (spec 4b-c) plus firm
        # cash: under `firm_books` a capitalist firm's cash is the owner's too (0 without
        # books). The company's part stops at 0 when the owner is not liable for it
        # (`firm_books` without `guarantee`). Everyone else's is money - household debt - the
        # firm debt still owed (a former owner stays liable), none for a co-op head (co-op
        # debt is the firm's, settled at its end).
        company = book - owed + self.firm_cash
        if self._books_on and not self.survival.guarantee:
            company = np.maximum(company, 0)
        still_owed = np.where(self.firm_type == COOPERATIVE, 0, owed)
        net_worth = self.money - debt + np.where(capitalist, company, -still_owed)
        return CapitalRecord(
            born=np.where(has_firm, self._founded_month, -1).astype(np.int64),
            exits=list(self._exits),
            dormant=int(np.count_nonzero(capitalist & ~self._runs_firm)),
            net_worth=net_worth.astype(np.int64),
            staff=np.array([len(s) for s in self._staff], dtype=np.int64),
            capital=units,
            book=book,
            invested_units=self._invested_units.copy(),
            invested_coins=self._invested_coins.copy(),
            wear=self._wear_month.copy(),
            failed_units=self._failed_month,
            used_listed=self._listed_month,
            used_sold=self._used_sold_month,
            used_orphaned=self._orphan_listed_month,
            scrapped=self._scrapped_month,
        )
