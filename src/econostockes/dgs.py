"""The deposit guarantee fund (several banks, plan A, decision 4; spec 4b-h).

Cover: `insured` is min(balance, cover) on covered accounts, 0 elsewhere (agents' money and
co-op cash are covered; state-firm cash and the treasury are public bodies, not).

Premiums: `risk_multiplier` is the EBA GL/2015/10 band, 3/2 for a bank below its minimum
capital, 3/4 at or above its target, else 1. A bank pays `GuaranteeFund.premium` at step 15 while
the fund is below its target; the milli-coin rule is the loans' (`money.accrue_interest`).
`balance` is money held at the central bank and counts in `Economy.total_money()`; `debt` is
owed to the treasury and is repaid before the balance grows; `created` is the coins the central
bank created behind the fund (counted in `Economy.money_created()`).

Bail-in (`bail_in_cuts`, `Economy._bail_in_bank`): a failed bank's loss falls on its
shareholders (their shares are cancelled), then pro rata on the uninsured part of its own
depositors' balances; the fund pays what is left. Insured balances are never cut. A fund short
of coins borrows what the treasury holds (`debt`) and the central bank creates the rest
(`created`): a labelled plan-A stand-in (ruling S8) for the levy on surviving banks of plan B.
"""

import math
from fractions import Fraction

import numpy as np

from .bank import pro_rata_cuts
from .money import _exact_fraction, accrue_interest


def insured(balances, cover: int, covered) -> np.ndarray:
    """min(balance, cover) per account where `covered`, else 0 (a negative balance is 0)."""
    balances = np.asarray(balances, dtype=np.int64)
    out = np.minimum(np.maximum(balances, 0), int(cover))
    return np.where(np.asarray(covered, dtype=bool), out, 0).astype(np.int64)


def bail_in_cuts(loss: int, balances, insured_part) -> tuple[np.ndarray, int]:
    """The uninsured creditors' cuts of a bank's `loss` and the remainder left for the fund:
    `pro_rata_cuts(min(loss, U), balances - insured_part)`, U the uninsured total (a negative
    balance counts as 0), and `loss - min(loss, U)`."""
    if isinstance(loss, bool) or not isinstance(loss, (int, np.integer)) or loss < 0:
        raise ValueError(f"loss must be a whole number >= 0, got {loss!r}")
    uninsured = np.maximum(np.asarray(balances, dtype=np.int64), 0) - np.asarray(
        insured_part, dtype=np.int64)
    if (uninsured < 0).any():
        raise ValueError("insured_part must not exceed the balances")
    cut = min(int(loss), int(uninsured.sum()))
    return pro_rata_cuts(cut, uninsured), int(loss) - cut


def risk_multiplier(equity: int, loans: int, ratio_min: float, ratio_target: float) -> Fraction:
    """3/2 when loans > 0 and equity < ceil(min * loans); 3/4 when equity >= ceil(target *
    loans) (loans 0 included); else 1. The ratios are made exact."""
    if loans > 0 and equity < math.ceil(_exact_fraction(ratio_min) * loans):
        return Fraction(3, 2)
    if equity >= math.ceil(_exact_fraction(ratio_target) * loans):
        return Fraction(3, 4)
    return Fraction(1)


class GuaranteeFund:
    def __init__(self, n_banks: int) -> None:
        self.balance = 0
        self.debt = 0
        self.created = 0
        self.milli = [0] * n_banks

    def premium(self, b: int, base: int, rate_ppb: int) -> int:
        """Bank `b`'s premium this month: whole coins on `base` at the monthly rate, the
        remainder kept in `milli[b]`. Nothing is moved; `collect` takes the coins in."""
        coins, self.milli[b] = accrue_interest(int(base), int(rate_ppb), self.milli[b])
        return coins

    def pay(self, coins: int, treasury: int) -> tuple[int, int, int]:
        """Pay `coins` into a failed bank: from the balance first, then borrowed from a
        treasury holding `treasury` (at most what it holds; the caller takes it from the
        treasury), the rest created by the central bank (a plan-A stand-in, ruling S8).
        Returns (from_balance, loan, created); `balance`, `debt` and `created` are updated."""
        if isinstance(coins, bool) or not isinstance(coins, (int, np.integer)) or coins < 0:
            raise ValueError(f"coins must be a whole number >= 0, got {coins!r}")
        from_balance = min(int(coins), self.balance)
        loan = min(int(coins) - from_balance, max(int(treasury), 0))
        created = int(coins) - from_balance - loan
        self.balance -= from_balance
        self.debt += loan
        self.created += created
        return from_balance, loan, created

    def collect(self, coins: int) -> int:
        """Take in `coins` of premium: first repay the debt to the treasury, the rest joins the
        balance. Returns the coins repaid to the treasury."""
        repaid = min(self.debt, int(coins))
        self.debt -= repaid
        self.balance += int(coins) - repaid
        return repaid
