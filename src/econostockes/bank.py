"""The bank's books. They never hold coins: the caller moves coins, the bank records claims.

Every method keeps its own side of the identity
`equity - loans + coins_out == equity0 + created` (`identity_gap` is always 0): `coins_out`
is the net number of coins the bank has put into circulation. Amounts are whole coins (int);
a negative amount, or one larger than the balance it reduces, raises ValueError.

Interest in suspense (spec 4.5, `cash_interest_income`): unpaid interest held per loan, owed
by the borrower (it counts in its debt) but outside the books (not in loans or equity). Paid
suspense is income then, like paid interest; a write-off cancels it. Suspense is only ever on a
loan whose principal is above 0.

Share register (spec 4.7, `bank_failure` "bankrupt"): shares per agent slot (`shares`), per
firm head held by the firm (`firm_shares`), held by the treasury (`treasury_shares`) and by
the guarantee fund (`fund_shares`). The caller sets the register at the start of a run; under
"recapitalise" it stays empty. A bail-in (`bail_in`) cancels it and gives each creditor one
share per coin lost, and the fund one per coin it paid in. Investors buy new
shares with their coins at the current equity per share (`invest`, `shares_for`); the windows
`profit_window` (cash profit of the last 12 months) and `equity_window` (month-end equity,
seeded with the founding capital; its oldest entry is the equity at the start of the profit
window) feed their decision.

Reserves (several banks, layer 1): `reserves` start at the deposits given at construction
plus the founding capital and are moved only by `books.BankBooks`; `advances` are the central
bank's. `book_gap(deposits)` is R + L - D - A - E, 0 when every payment has posted.
"""

from collections import deque
from dataclasses import dataclass

import math

import numpy as np

from .money import (
    INVESTOR_WINDOW_MONTHS,
    MoneyConfig,
    _exact_fraction,
    accrue_interest,
    annuity_instalment,
    lending_room,
)

PAY_OUT_KINDS = ("tax", "payout", "legal", "premium", "slf", "deposit_interest")


@dataclass
class HouseholdLoan:
    principal: int
    instalment: int
    rate_ppb: int
    milli: int = 0
    suspense: int = 0


@dataclass
class BankMonth:
    new_loans: int = 0
    principal_repaid: int = 0
    interest_paid: int = 0
    interest_capitalised: int = 0
    firm_write_offs: int = 0
    hh_write_offs: int = 0
    legal_costs: int = 0
    dgs_premium: int = 0
    dgs_paid_in: int = 0
    dgs_created: int = 0
    bank_tax: int = 0
    bank_payout: int = 0
    recap_from_treasury: int = 0
    recap_created: int = 0
    bank_failures: int = 0
    firm_defaults: int = 0
    hh_chargeoffs: int = 0
    interest_suspended: int = 0
    interest_cancelled: int = 0
    bail_in: int = 0
    invested: int = 0
    deposit_interest: int = 0
    failure_episodes: int = 0


def pro_rata_cuts(total: int, holdings: np.ndarray) -> np.ndarray:
    """Split `total` whole coins over `holdings` in proportion: floor(total * h / H) each, then
    one more coin to the largest remainders (ties to the lower index) until the cuts sum to
    `total`. Needs 0 <= total <= H; no cut exceeds its holding."""
    held = [int(h) for h in holdings]
    big = sum(held)
    if not 0 <= total <= big:
        raise ValueError(f"total must be in [0, {big}], got {total}")
    if total == 0:
        return np.zeros(len(held), dtype=np.int64)
    cuts = [total * h // big for h in held]
    rest = [total * h % big for h in held]
    short = total - sum(cuts)
    for i in sorted(range(len(held)), key=lambda i: (-rest[i], i))[:short]:
        cuts[i] += 1
    return np.array(cuts, dtype=np.int64)


def _amount(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")
    return int(value)


class Bank:
    def __init__(self, equity: int, n_agents: int, deposits: int = 0) -> None:
        if isinstance(equity, bool) or not isinstance(equity, (int, np.integer)):
            raise ValueError(f"equity must be a whole number, got {equity!r}")
        if isinstance(n_agents, bool) or not isinstance(n_agents, (int, np.integer)) or n_agents < 0:
            raise ValueError(f"n_agents must be a whole number >= 0, got {n_agents!r}")
        deposits = _amount("deposits", deposits)
        self.equity = int(equity)
        self.equity0 = int(equity)
        self.equity_start = int(equity)
        # Several banks (plan A, layer 1): reserves at the central bank, D(0) + E(0) at the
        # start, moved by `books.BankBooks` postings; advances from the CB's facility.
        self.reserves = deposits + self.equity
        self.advances = 0
        self.slf_milli = 0
        # The month's facility counters (not in `BankMonth`, whose fields feed `MonetaryRecord`)
        self.slf_interest = 0
        self.slf_carried = 0  # last month's facility interest, a cost of this month's profit
        self.facility_draws = 0
        self.illiquid = False
        # Layer 2 (Task 11, `deposit_rates`): the annual rate the bank pays on deposits.
        self.deposit_rate = 0.0
        self.loans = 0
        self.created = 0
        self.coins_out = 0
        # Survival task 10: coins recovered this month on written-off firm claims (`recover`;
        # outside `BankMonth`, reset at `start_month`, 0 by default)
        self.recovered = 0
        self.firm_debt = np.zeros(n_agents, dtype=np.int64)
        self.firm_milli = np.zeros(n_agents, dtype=np.int64)
        self.firm_rate_ppb = np.zeros(n_agents, dtype=np.int64)
        self.firm_suspense = np.zeros(n_agents, dtype=np.int64)
        self.firm_had_debt = np.zeros(n_agents, dtype=bool)
        self.hh_missed = np.zeros(n_agents, dtype=np.int64)
        self.ban_until = np.zeros(n_agents, dtype=np.int64)
        self.hh_loans: dict[int, list[HouseholdLoan]] = {}
        self.month = BankMonth()
        self._window: deque[int] = deque(maxlen=2)  # write-offs of the two months before
        self.shares = np.zeros(n_agents, dtype=np.int64)
        self.firm_shares = np.zeros(n_agents, dtype=np.int64)
        self.treasury_shares = 0
        # Several banks (plan A, Task 5): shares the guarantee fund took for the coins it paid in
        # a bail-in, and whether the bank's equity stayed below 0 after its failure (ruling S4:
        # the remainder beyond its uninsured creditors with the fund off, left for plan B).
        self.fund_shares = 0
        self.insolvent = False
        # The loss left uncovered while insolvent (-equity): a later bail-in cuts only a loss
        # beyond it (controller ruling, Task 5 fix round 1).
        self.deficit = 0
        # Spec 4.7 investors: cash profit per month (appended at step 15) and month-end equity
        # (appended at step 17b), the equity window starting with the founding capital.
        self.profit_window: deque[int] = deque(maxlen=INVESTOR_WINDOW_MONTHS)
        self.equity_window: deque[int] = deque([self.equity], maxlen=INVESTOR_WINDOW_MONTHS)
        # Equity at the start of `profit_window` (preserved before `equity_window.append` evicts
        # it at month 11, so next month's step-1b `_perceived_pds` pairs P_{t-11..t} with E_{t-12}).
        self.equity_window_start: int = int(self.equity)
        # True from a failure until the bank next begins a month with equity above 0: a failure
        # while it is True continues that episode (a bank bailed in to 0 and failing again), one
        # while it is False starts a new one, however the bank came to fail (losses that reach
        # exactly 0 first, or step-17c facility interest).
        self.episode_open: bool = False

    def record_equity(self) -> None:
        """Record month-end equity into `equity_window`, saving the pre-eviction start."""
        self.equity_window_start = self.equity_window[0] if self.equity_window else self.equity
        self.equity_window.append(self.equity)

    def start_month(self) -> None:
        self._window.append(self.month.firm_write_offs + self.month.hh_write_offs)
        self.month = BankMonth()
        self.equity_start = self.equity
        if self.equity > 0:
            self.episode_open = False
        self.slf_carried = self.slf_interest
        self.slf_interest = self.facility_draws = 0
        self.recovered = 0
        self.illiquid = False
        self.firm_had_debt = self.firm_debt > 0

    # lending
    def lend_firm(self, head: int, amount: int) -> None:
        amount = _amount("amount", amount)
        self.firm_debt[head] += amount
        self.firm_had_debt[head] = True
        self._lent(amount)

    def lend_household(self, agent: int, principal: int, rate_ppb: int, term: int) -> HouseholdLoan:
        principal = _amount("principal", principal)
        loan = HouseholdLoan(principal, annuity_instalment(principal, rate_ppb, term), rate_ppb)
        self.hh_loans.setdefault(agent, []).append(loan)
        self._lent(principal)
        return loan

    def _lent(self, amount: int) -> None:
        self.loans += amount
        self.coins_out += amount
        self.month.new_loans += amount

    # interest
    def accrue_firm(self, head: int) -> int:
        coins, milli = accrue_interest(
            int(self.firm_debt[head]), int(self.firm_rate_ppb[head]), int(self.firm_milli[head])
        )
        self.firm_milli[head] = milli
        return coins

    def accrue_household(self, loan: HouseholdLoan) -> int:
        coins, loan.milli = accrue_interest(loan.principal, loan.rate_ppb, loan.milli)
        return coins

    # payments
    def _paid(self, interest: int, principal: int) -> None:
        self.equity += interest
        self.loans -= principal
        self.coins_out -= interest + principal
        self.month.interest_paid += interest
        self.month.principal_repaid += principal

    def firm_payment(self, head: int, interest: int, principal: int, suspense: int = 0) -> None:
        """Paid `suspense` is income like paid `interest`."""
        interest = _amount("interest", interest)
        principal = _amount("principal", principal)
        suspense = _amount("suspense", suspense)
        if principal > self.firm_debt[head]:
            raise ValueError(
                f"principal {principal} exceeds the firm's debt {self.firm_debt[head]}"
            )
        if suspense > self.firm_suspense[head]:
            raise ValueError(
                f"suspense {suspense} exceeds the firm's suspense {self.firm_suspense[head]}"
            )
        self.firm_debt[head] -= principal
        self.firm_suspense[head] -= suspense
        self._paid(interest + suspense, principal)

    def household_payment(
        self, agent: int, loan: HouseholdLoan, interest: int, principal: int, suspense: int = 0
    ) -> None:
        """Paid `suspense` is income like paid `interest`. The loan closes when both its
        principal and its suspense are 0."""
        interest = _amount("interest", interest)
        principal = _amount("principal", principal)
        suspense = _amount("suspense", suspense)
        if principal > loan.principal:
            raise ValueError(f"principal {principal} exceeds the loan {loan.principal}")
        if suspense > loan.suspense:
            raise ValueError(f"suspense {suspense} exceeds the loan's suspense {loan.suspense}")
        loan.principal -= principal
        loan.suspense -= suspense
        self._paid(interest + suspense, principal)
        if loan.principal == 0 and loan.suspense == 0:
            loans = self.hh_loans.get(agent, [])
            loans[:] = [x for x in loans if x is not loan]
            if not loans:
                self.hh_loans.pop(agent, None)

    def _capitalised(self, interest: int) -> None:
        self.equity += interest
        self.loans += interest
        self.month.interest_capitalised += interest

    def firm_capitalise(self, head: int, interest: int) -> None:
        interest = _amount("interest", interest)
        self.firm_debt[head] += interest
        self._capitalised(interest)

    def household_capitalise(self, loan: HouseholdLoan, interest: int) -> None:
        interest = _amount("interest", interest)
        loan.principal += interest
        self._capitalised(interest)

    def firm_suspend(self, head: int, interest: int) -> None:
        """Unpaid interest held in suspense: owed by the firm, outside the books."""
        interest = _amount("interest", interest)
        self.firm_suspense[head] += interest
        self.month.interest_suspended += interest

    def household_suspend(self, loan: HouseholdLoan, interest: int) -> None:
        """Unpaid interest held in suspense: owed by the household, outside the books."""
        interest = _amount("interest", interest)
        loan.suspense += interest
        self.month.interest_suspended += interest

    # write-offs: only the principal is a loss; suspense is cancelled, never having been income
    def firm_write_off(self, head: int) -> int:
        amount = int(self.firm_debt[head])
        self.firm_debt[head] = 0
        self.firm_milli[head] = 0
        self.month.interest_cancelled += int(self.firm_suspense[head])
        self.firm_suspense[head] = 0
        self.loans -= amount
        self.equity -= amount
        self.month.firm_write_offs += amount
        self.month.firm_defaults += 1
        return amount

    def household_write_off(self, agent: int) -> int:
        loans = self.hh_loans.pop(agent, [])
        amount = sum(x.principal for x in loans)
        self.month.interest_cancelled += sum(x.suspense for x in loans)
        self.loans -= amount
        self.equity -= amount
        self.month.hh_write_offs += amount
        self.month.hh_chargeoffs += 1
        return amount

    def recover(self, coins: int) -> None:
        """Coins come in on a claim written off before (survival task 10: a closed firm's used
        lot sold): equity rises, `coins_out` falls, counted in `recovered` and in this month's
        profit. The write-off stays in the window behind `bad_debt_share` and the class hazard
        (the recovery does not offset it)."""
        coins = _amount("coins", coins)
        self.equity += coins
        self.coins_out -= coins
        self.recovered += coins

    # other flows
    def pay_out(self, coins: int, kind: str) -> None:
        """Coins leave the bank (tax, payout, legal cost, guarantee-fund premium, facility or
        deposit interest). Equity may go below zero."""
        if kind not in PAY_OUT_KINDS:
            raise ValueError(f"kind must be one of {PAY_OUT_KINDS}, got {kind!r}")
        coins = _amount("coins", coins)
        self.equity -= coins
        self.coins_out += coins
        if kind == "tax":
            self.month.bank_tax += coins
        elif kind == "payout":
            self.month.bank_payout += coins
        elif kind == "premium":
            self.month.dgs_premium += coins
        elif kind == "slf":
            self.slf_interest += coins
        elif kind == "deposit_interest":
            self.month.deposit_interest += coins
        else:
            self.month.legal_costs += coins

    def slf_interest_due(self, rate_ppb: int) -> int:
        """One month of interest on the advances at `rate_ppb`, milli rule: the whole coins due
        now (the rest carries in `slf_milli`)."""
        coins, self.slf_milli = accrue_interest(self.advances, rate_ppb, self.slf_milli)
        return coins

    def recapitalise(self, from_treasury: int, created: int) -> None:
        from_treasury = _amount("from_treasury", from_treasury)
        created = _amount("created", created)
        self.equity += from_treasury + created
        self.coins_out -= from_treasury
        self.created += created
        self.month.recap_from_treasury += from_treasury
        self.month.recap_created += created
        self._count_failure()

    def _count_failure(self) -> None:
        """One failure: `month.bank_failures` + 1, and `month.failure_episodes` + 1 unless the
        bank's episode is still open (see `episode_open`)."""
        self.month.bank_failures += 1
        self.month.failure_episodes += int(not self.episode_open)
        self.episode_open = True

    def bail_in(self, cuts_agents: np.ndarray, cuts_firms: np.ndarray, cut_treasury: int,
                fund_paid: int = 0, failure: bool = True) -> None:
        """Spec 4.7: the creditors' cut coins X and the guarantee fund's `fund_paid` coins
        restore equity; the old shares are cancelled and each creditor, and the fund, holds one
        new share per coin it lost or paid. Loans are kept. `month.bail_in` counts the cuts,
        `month.dgs_paid_in` the fund's coins, and `month.bank_failures` one failure unless
        `failure` is False (a further loss of a bank already insolvent). `month.failure_episodes`
        counts it only if it starts a new episode (`episode_open`)."""
        cuts_agents = np.asarray(cuts_agents, dtype=np.int64)
        cuts_firms = np.asarray(cuts_firms, dtype=np.int64)
        cut_treasury = _amount("cut_treasury", cut_treasury)
        fund_paid = _amount("fund_paid", fund_paid)
        n = len(self.shares)
        if cuts_agents.shape != (n,) or cuts_firms.shape != (n,):
            raise ValueError(f"cuts_agents and cuts_firms must have {n} entries")
        if (cuts_agents < 0).any() or (cuts_firms < 0).any():
            raise ValueError("cuts must be >= 0")
        x = int(cuts_agents.sum()) + int(cuts_firms.sum()) + cut_treasury
        self.equity += x + fund_paid
        self.coins_out -= x + fund_paid
        self.month.bail_in += x
        self.month.dgs_paid_in += fund_paid
        if failure:
            self._count_failure()
        self.shares = cuts_agents.copy()
        self.firm_shares = cuts_firms.copy()
        self.treasury_shares = cut_treasury
        self.fund_shares = fund_paid

    def invest(self, agent: int, coins: int, new_shares: int) -> None:
        """Spec 4.7: an investor's `coins` become equity and buy it `new_shares` new shares."""
        coins = _amount("coins", coins)
        new_shares = _amount("new_shares", new_shares)
        self.equity += coins
        self.coins_out -= coins
        self.shares[agent] += new_shares
        self.month.invested += coins

    # queries
    def shares_for(self, coins: int) -> int:
        """New shares `coins` buy at the current equity per share: one per coin when equity or
        the shares outstanding are 0, otherwise floor(coins * S / E)."""
        equity, total = self.equity, self.total_shares()
        if equity <= 0 or total == 0:
            return int(coins)
        return int(coins) * total // equity

    def cash_profit(self) -> int:
        """This month's profit in coins received: interest paid (suspense paid included) less
        write-offs, legal costs, the premium, last month's facility interest and the deposit
        interest paid, plus recoveries on written-off claims (`recovered`); capitalised interest
        is left out."""
        m = self.month
        return (m.interest_paid - m.firm_write_offs - m.hh_write_offs - m.legal_costs
                - m.dgs_premium - self.slf_carried - m.deposit_interest + self.recovered)

    def total_shares(self) -> int:
        return (int(self.shares.sum()) + int(self.firm_shares.sum()) + self.treasury_shares
                + self.fund_shares)

    def split_by_shares(self, payout: int) -> tuple[np.ndarray, np.ndarray, int]:
        """Each holder's floor(payout * s / S): (agents, firms, treasury). Nothing when S is 0."""
        payout = _amount("payout", payout)
        total = self.total_shares()
        if total == 0:
            return np.zeros_like(self.shares), np.zeros_like(self.firm_shares), 0
        return (
            np.array([payout * int(s) // total for s in self.shares], dtype=np.int64),
            np.array([payout * int(s) // total for s in self.firm_shares], dtype=np.int64),
            payout * self.treasury_shares // total,
        )

    def fund_payout(self, payout: int) -> int:
        """The guarantee fund's part of `payout`, floor(payout * fund shares / S); 0 when S
        is 0. With `split_by_shares` it makes up the whole split."""
        payout = _amount("payout", payout)
        total = self.total_shares()
        return payout * self.fund_shares // total if total else 0

    def household_debt(self, agent: int) -> int:
        """Principal plus suspense: what the household owes."""
        return sum(x.principal + x.suspense for x in self.hh_loans.get(agent, ()))

    def household_debts(self) -> np.ndarray:
        debts = np.zeros(len(self.firm_debt), dtype=np.int64)
        for agent, loans in self.hh_loans.items():
            debts[agent] = sum(x.principal + x.suspense for x in loans)
        return debts

    def instalments_due(self, agent: int) -> int:
        return sum(
            min(x.instalment, x.principal + x.suspense) for x in self.hh_loans.get(agent, ())
        )

    def banned(self, agent: int, month: int) -> bool:
        return month < self.ban_until[agent]

    def bad_debt_share(self) -> float:
        w = self.month.firm_write_offs + self.month.hh_write_offs + sum(self._window)
        total = w + self.loans
        return w / total if total > 0 else 0.0

    def room(self, config: MoneyConfig) -> int:
        return lending_room(self.equity, self.loans, self.bad_debt_share(), config)

    def profit(self) -> int:
        m = self.month
        return (m.interest_paid + m.interest_capitalised - m.firm_write_offs - m.hh_write_offs
                - m.legal_costs - m.dgs_premium - self.slf_carried - m.deposit_interest
                + self.recovered)

    def capital_target(self, ratio: float) -> int:
        """Spec 4.6: max(ceil(ratio * loans), founding capital), the ratio made exact."""
        return max(math.ceil(_exact_fraction(ratio) * self.loans), self.equity0)

    def identity_gap(self) -> int:
        return self.equity - self.loans + self.coins_out - self.equity0 - self.created

    def book_gap(self, deposits: int) -> int:
        """R + L - D - A - E for this bank's `deposits` D; 0 when every payment has posted."""
        return self.reserves + self.loans - int(deposits) - self.advances - self.equity
