"""Measures read from the records of a several-banks run (plan A, Tasks 12 and 13).

Every ratio is NaN when its denominator is 0, so a bank with no depositors, loans or losses
(Review Focus 4) never divides by zero."""

import math

import numpy as np

from econostockes.system import CAPITALIST, COOPERATIVE

KINDS = ("households", "firms")


def _firm_accounts(record) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per agent: the live capitalist heads with staff whose deposit account is the firm's main
    bank, the firms whose cash account is (`BanksRecord.cash_accounts`: co-ops, and capitalist
    firms under `firm_books`; the co-ops in a record made before that field), and the label of
    each firm account: `cash_bank` for a firm on its cash account, else `deposit_bank`."""
    banks = record.monetary.banks
    head = np.arange(record.firm_type.size)
    staff = np.bincount(record.agent_firm[record.agent_firm >= 0],
                        minlength=head.size) - (record.agent_firm == head)
    cash = getattr(banks, "cash_accounts", None)
    if cash is None:
        cash = record.firm_type == COOPERATIVE
    deposit = (record.firm_type == CAPITALIST) & (staff > 0) & ~cash
    return deposit, cash, np.where(cash, banks.cash_bank, banks.deposit_bank)


def switching_rate(records, kind: str, start: int = 12) -> float:
    """Main-bank changes per account-year, from record `start` on.

    Transitions between consecutive records `start`, `start + 1`, ...; each transition is a
    twelfth of a year, and an account counts at a transition if it exists at both ends and
    changes bank if its label differs. `kind` "households": every agent's deposit account except
    a capitalist head with staff whose deposit account is the firm's main bank (as
    `BanksRecord.hh_switches` counts it; under `firm_books` the owner's account is a
    household's). `kind` "firms": the main bank of live capitalist firms with staff and of the
    firms on a cash account, co-ops and capitalist firms under `firm_books`, by their
    `cash_bank` (a firm counts while it is live and of the same type at both ends)."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}, got {kind!r}")
    if len(records) - start < 2:
        raise ValueError("switching_rate needs at least two records from `start`")
    changes = accounts = 0
    for prev, cur in zip(records[start:-1], records[start + 1:]):
        deposit0, cash0, label0 = _firm_accounts(prev)
        deposit1, cash1, label1 = _firm_accounts(cur)
        if kind == "households":  # an agent's own account, even a co-op head's
            live = ~(deposit0 | deposit1)
            label0, label1 = prev.monetary.banks.deposit_bank, cur.monetary.banks.deposit_bank
        else:
            live = (((deposit0 & deposit1) | (cash0 & cash1))
                    & (prev.firm_type == cur.firm_type))
        accounts += int(np.count_nonzero(live))
        changes += int(np.count_nonzero(live & (label0 != label1)))
    if accounts == 0:
        return float("nan")
    return changes / (accounts / 12)


def _ratio(num: float, den: float) -> float:
    return float(num) / float(den) if den else math.nan


def concentration(assets) -> tuple[float, float]:
    """(CR5, HHI) of the banks' `assets`: CR5 the share of the five largest (of all when there
    are five or fewer), HHI the sum of (100 x share)^2. NaN for both when the total is 0."""
    a = np.asarray(assets, dtype=float)
    total = float(a.sum())
    if total <= 0:
        return math.nan, math.nan
    shares = np.sort(a / total)[::-1]
    return float(shares[:5].sum()), float(((100 * shares) ** 2).sum())


def pass_through_beta(deposit_rates, policy_rates) -> float:
    """OLS slope of the mean deposit rate (over banks, each month) on the policy rate; NaN when
    the policy rate is constant. `deposit_rates` holds one entry per month: a rate, or an array
    of the banks' rates."""
    y = np.array([float(np.mean(r)) for r in deposit_rates])
    x = np.asarray(policy_rates, dtype=float)
    if x.size != y.size:
        raise ValueError("deposit_rates and policy_rates need one entry per month")
    if x.size < 2 or np.ptp(x) == 0:
        return math.nan
    dx = x - x.mean()
    return float((dx * (y - y.mean())).sum() / (dx * dx).sum())


def reserves_to_deposits(banks) -> float:
    """Total reserves over total deposits of one month's `BanksRecord`."""
    return _ratio(int(banks.reserves.sum()), int(banks.deposits.sum()))


def insured_share(banks) -> float:
    """The covered part of all deposits (`covered_deposits` over total deposits)."""
    return _ratio(int(banks.covered_deposits), int(banks.deposits.sum()))


def main_bank_credit_share(banks) -> float:
    """Firm principal owed at each head's main bank over all firm principal, at month end."""
    return _ratio(int(banks.main_bank_debt), int(banks.firm_debt_total))


def banks_per_borrowing_firm(had_debt) -> float:
    """Mean number of banks a borrowing firm owed, pooled over firm-months. `had_debt` holds
    one bool array (banks, agents) per month: the head owed that bank at some point that month
    (`Bank.firm_had_debt`). NaN when no firm borrowed."""
    relations = firms = 0
    for month in had_debt:
        lenders = np.asarray(month, dtype=bool).sum(axis=0)
        relations += int(lenders.sum())
        firms += int(np.count_nonzero(lenders))
    return _ratio(relations, firms)


def _household_spells(records, first_bank) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per agent, from the month-0 labels `first_bank` and each record's deposit labels: whether
    it was a household at one transition or more, whether its label changed at such a
    transition, and how many such transitions (household months) it had. A transition counts
    only while the agent is a household at both ends (as `switching_rate` counts)."""
    labels = np.asarray(first_bank)
    household = np.ones(labels.size, dtype=bool)  # month 0: no firm has staff yet that counts
    switched = np.zeros(labels.size, dtype=bool)
    months = np.zeros(labels.size, dtype=np.int64)
    for rec in records:
        capitalist, _, _ = _firm_accounts(rec)
        cur = rec.monetary.banks.deposit_bank
        live = household & ~capitalist
        months += live
        switched |= live & (cur != labels)
        labels, household = cur, ~capitalist
    return months > 0, switched, months


def kept_first_bank_share(records, first_bank) -> float:
    """Share of household accounts that never switched bank over their household months.

    Not a survival over the whole run: a change counts only at a transition where the agent is a
    household at both ends (a capitalist head with staff's account is the firm's main bank, and
    its changes are firm switches), and with firm churn almost every agent heads a staffed firm
    at some point, so each account is observed for fewer months than the run
    (`household_months`). Accounts counted: agents that are households at one transition or
    more. NaN when there are none."""
    seen, switched, _ = _household_spells(records, first_bank)
    return _ratio(int(np.count_nonzero(seen & ~switched)), int(np.count_nonzero(seen)))


def household_months(records, first_bank) -> float:
    """Mean household months (transitions as a household at both ends) over the accounts
    `kept_first_bank_share` counts: the exposure behind that share. NaN when there are none."""
    seen, _, months = _household_spells(records, first_bank)
    return _ratio(int(months[seen].sum()), int(np.count_nonzero(seen)))


def per_bank_credit_and_losses(records) -> dict[str, np.ndarray]:
    """Per bank over `records`: the mean loan stock, and the sums of new loans, firm and
    household write-offs; `firm_loss_share` is each bank's firm write-offs over all its
    write-offs (decision 3), NaN at 0."""
    banks = [r.monetary.banks for r in records]

    def total(name: str) -> np.ndarray:
        return np.sum([getattr(b, name) for b in banks], axis=0).astype(np.int64)

    firm, hh = total("firm_write_offs"), total("hh_write_offs")
    losses = firm + hh
    share = np.full(firm.size, math.nan)
    np.divide(firm, losses, out=share, where=losses > 0)
    return {
        "loans": np.mean([b.loans for b in banks], axis=0),
        "new_loans": total("new_loans"),
        "firm_write_offs": firm,
        "hh_write_offs": hh,
        "firm_loss_share": share,
    }


def failure_measures(records, start: int) -> dict | None:
    """Bank failures over the records from `start` on, None for a run without `banks` records.

    `bank_failures` the sum of `monetary.bank_failures`; `failure_episodes` the failures of banks
    that began their month with equity above 0, whether resolved by a bail-in or by public
    recapitalisation; `zero_equity_bank_months` the bank-months ending
    with equity <= 0 and `credit_dead_months` the months with every bank so; the write-offs'
    sums and the means of `monetary.loans` and `monetary.money_stock`."""
    months = list(records)[start:]
    if not months or months[0].monetary.banks is None:
        return None
    banks = [r.monetary.banks for r in months]
    zero = np.array([b.zero_equity for b in banks])
    return {
        "bank_failures": sum(int(r.monetary.bank_failures) for r in months),
        "failure_episodes": int(sum(int(np.sum(b.failure_episodes)) for b in banks)),
        "zero_equity_bank_months": int(np.count_nonzero(zero)),
        "credit_dead_months": int(np.count_nonzero(zero.all(axis=1))),
        "hh_write_offs": sum(int(r.monetary.hh_write_offs) for r in months),
        "firm_write_offs": sum(int(r.monetary.firm_write_offs) for r in months),
        "mean_loans": float(np.mean([r.monetary.loans for r in months])),
        "mean_money_stock": float(np.mean([r.monetary.money_stock for r in months])),
    }
