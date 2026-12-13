"""A bail-in that recapitalises (owner-credit plan, Task 4): under bail_in_amount="recapitalise"
the creditors are cut for the loss plus the capital target, so the bank leaves resolution with
positive equity."""

import dataclasses
import numpy as np
import pytest
from econostockes.banking import BankingConfig
from econostockes.banking_measures import failure_measures
from experiments.money import owner_credit as oc, survival_b
from experiments.money.capital_a import QUICK
from test_economy_bail_in_banks import BK, TEN, economy, failed, identities_hold

RECAP = dict(bail_in_amount="recapitalise")


def cuts_sum(bank):
    return int(bank.shares.sum()) + int(bank.firm_shares.sum()) + bank.treasury_shares


def test_bail_in_restores_the_capital_requirement():
    e, bank = failed([500, 500], 100, cover=100, **RECAP)
    assert bank.loans == 900
    e._bank_month_end()
    assert bank.equity == 72  # ceil(0.08 * 900)
    assert bank.month.bail_in == 172
    assert cuts_sum(bank) == 172
    assert e.money.sum() == 1000 - 172
    assert not bank.insolvent and bank.deficit == 0
    assert identities_hold(e)


def test_target_floor_is_founding_capital():
    e, bank = failed([500, 500], 100, cover=100, **RECAP)
    bank.equity0 = 200  # only the target reads it; the founding identity is not checked here
    e._bank_month_end()
    assert bank.equity == 200 and bank.month.bail_in == 300
    assert not bank.insolvent


def test_short_creditors_leave_a_deficit():
    """Creditors with nothing to give: the deficit is the loss, not the loss plus the target."""
    e, bank = failed([0], 100, treasury=150, dgs=False, **RECAP)
    assert bank.loans == 50  # target 4
    e._bank_month_end()
    assert bank.equity == -100
    assert bank.insolvent and bank.deficit == 100
    assert bank.month.bail_in == 0
    assert identities_hold(e)


def test_partly_short_creditors_give_all_they_have():
    e, bank = failed([60], 100, treasury=150, dgs=False, **RECAP)
    assert bank.loans == 110  # target 9, amount 109, the depositor holds 60
    e._bank_month_end()
    assert bank.month.bail_in == 60 and e.money[0] == 0
    assert bank.equity == -40
    assert bank.insolvent and bank.deficit == 40
    assert identities_hold(e)


def test_fund_pays_the_recapitalisation_within_cover():
    e, bank = failed([150], 100, cover=150, fund=50, **RECAP)
    assert bank.loans == 100  # target 8
    e._bank_month_end()
    assert bank.equity == 8
    assert bank.month.dgs_paid_in == 108  # min(100 + 8, insured total 150)
    assert bank.month.bail_in == 0 and e.fund.balance == 0
    assert bank.month.dgs_created == 58  # the balance 50 first, then created (treasury 0)
    assert not bank.insolvent
    assert identities_hold(e)


def test_loss_amount_unchanged():
    e, bank = failed([150], 100, cover=150, fund=50)
    e._bank_month_end()
    assert bank.equity == 0
    assert identities_hold(e)


def test_all_holders_rule_recapitalises_the_same_way():
    e, bank = failed([500, 500], 100, cover=100, bail_in_rule="all_holders", **RECAP)
    e._bank_month_end()
    assert bank.equity == 72 and bank.month.bail_in == 172
    assert not bank.insolvent and identities_hold(e)


def test_a_binding_fund_cap_leaves_the_rest_to_uninsured_creditors():
    """Cover 104 on one balance of 150: the insured part is 104 and the target is 8 (loans 100),
    so the fund pays 62 and the uninsured creditors are cut 46: the need is the loss 100 plus the
    target 8 = 108, and 62 + 46 = 108."""
    e, bank = failed([150], 100, cover=104, fund=50, **RECAP)
    e._bank_month_end()
    assert bank.month.dgs_paid_in == 62
    assert bank.month.bail_in == 46
    assert bank.equity == 8 and not bank.insolvent
    assert identities_hold(e)
    bank.start_month()
    assert bank.equity_start == 8


def forced_failure(amount):
    """Two banks over 24 months; bank 1 is made to fail at month 3 by a default of its whole
    equity plus 100. Returns (failures, episodes, zero bank-months, identities, equities)."""
    e = economy(BK, BankingConfig(**TEN | dict(n_banks=2, bail_in_amount=amount)), n=40)
    for _ in range(3):
        e.step_month()
    bank = e.banks[1]
    head = int(np.flatnonzero(e.deposit_bank == 1)[0])
    loss = bank.equity + 100
    bank.lend_firm(head, loss)
    e.money[head] += loss
    e._post(1, e.deposit_bank[head], 0)
    bank.firm_write_off(head)
    fails = eps = zero = 0
    ok = True
    for _ in range(24):
        r = e.step_month()
        b = r.monetary.banks
        fails += r.monetary.bank_failures
        eps += int(b.failure_episodes.sum())
        zero += int(b.zero_equity.sum())
        ok &= identities_hold(e)
    return fails, eps, zero, ok, [bk.equity for bk in e.banks]


def test_forced_failures_over_24_months_keep_the_identities():
    """Recapitalising banks lend again and fail again, so recap gives more failures and episodes
    than loss (8 and 8 against 4 and 4 here) and never a bank-month at equity <= 0. The forced
    default lands between months, so bank 1 begins month 4 at -100: its first failure is still a
    new episode, as no failure came before it."""
    loss = forced_failure("loss")
    recap = forced_failure("recapitalise")
    assert loss[:4] == (4, 4, 7, True)
    assert recap[:4] == (8, 8, 0, True)
    assert recap[4] == [71, 16]


@pytest.mark.slow
def test_organic_failures_recapitalise_keeps_banks_lending():
    """Live stress check without legal_form (books_pf rung 0): banks fail organically under both
    rules, but `recapitalise` leaves no credit-dead month and almost no zero-equity bank-month
    while keeping every accounting identity exact. A failed bank is restored above 0, so it never
    rests there; a bank can still rest at exactly 0 before its first failure (whole-coin losses
    landing on 0, which is not yet a failure): 3 bank-months here, against 173 under `loss`."""
    size = {**QUICK, "months": 120}
    results = {}
    for amount in ("loss", "recapitalise"):
        cfg = list(oc.arm_config("books_pf"))
        cfg[2] = dataclasses.replace(cfg[2], bail_in_amount=amount)
        row, _, records = survival_b._plan_b_row("books", 0, size, cfg[5], config=tuple(cfg[:5]))
        for k in ("identity", "book", "capital", "firm_cash", "pool"):
            assert row[f"max_abs_{k}_gap"] == 0, (amount, k)
        assert row["min_money"] >= 0 and row["min_firm_cash"] >= 0
        results[amount] = failure_measures(records, size["discard"])
    assert results["loss"]["bank_failures"] > 0
    assert results["loss"]["zero_equity_bank_months"] > 0
    assert results["recapitalise"]["bank_failures"] > 0
    assert results["recapitalise"]["failure_episodes"] == results["recapitalise"]["bank_failures"]
    zero = {amount: results[amount]["zero_equity_bank_months"] for amount in results}
    assert zero["recapitalise"] * 10 < zero["loss"]
    assert results["recapitalise"]["credit_dead_months"] == 0
    assert results["recapitalise"]["mean_loans"] > 0
