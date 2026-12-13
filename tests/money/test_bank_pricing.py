"""Several banks, layer 2 (plan A, Task 11): main-bank pricing (spec 4b-d) and deposit rates
on each bank's funding gap (4b-k), with deposit interest paid."""

import numpy as np
import pytest
import test_causal_checks as tcc
from econostockes.banking import BankingConfig
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig, monthly_rate_ppb, risk_premium
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import CAPITALIST, SYSTEMS
from experiments.money.bank_calibration import LAYER2
from experiments.money.credit_causes import DENSITY, QUICK, TOP_RUNG, arm_config
from test_banking_checks import run_hash_banking

TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")
FIRM = MoneyConfig(bank_enabled=True, hh_credit_enabled=False, bank_equity_init=0.1)


def economy(money=FIRM, banking=None, n=100, k=1, seed=0, system=None, policy=None, **kw):
    rng = np.random.default_rng(seed)
    graph = build_graph(k, "random" if k > 1 else "empty", rng)
    return Economy(EconomyConfig(n_agents=n, **kw), graph, rng, policy, system,
                   money_config=money, banking=banking)


class FixedDraws:
    """A stand-in for `_bank_rng` returning chosen uniforms."""

    def __init__(self, values):
        self.values = np.asarray(values, dtype=float)
        self.calls = []

    def random(self, size=None):
        self.calls.append(size)
        return self.values.copy()


def test_class_hazard():
    e = economy(banking=BankingConfig(**TEN, main_bank_pricing=True))
    assert e._class_hazard(True) == 0.0 and e._class_hazard(False) == 0.0  # no loan-months
    # per month: (young loan-months, young defaults, old loan-months, old defaults)
    e._hazard_window.append((25, 1, 10, 0))
    e._hazard_window.append((15, 1, 5, 1))
    assert e._class_hazard(True) == pytest.approx(0.05)  # 2 defaults in 40 young loan-months
    assert e._class_hazard(False) == pytest.approx(1 / 15)
    for _ in range(12):  # the window keeps the last 12 months only
        e._hazard_window.append((10, 0, 0, 0))
    assert e._class_hazard(True) == 0.0 and e._class_hazard(False) == 0.0


def test_class_hazard_counts_firms_with_debt_and_defaults_by_age():
    e = economy(banking=BankingConfig(**TEN, main_bank_pricing=True))
    young, old = 5, 7
    for head in (young, old):
        e._hire(head, 3)
        e.firm_type[head] = CAPITALIST
        e.firm_line[head] = 1000
    e.month = 20
    e._founded_month[young] = 15
    e._founded_month[old] = 2
    e._lend_firm(young, int(e._main_bank(young)), 50)
    e._lend_firm(old, int(e._main_bank(old)), 50)
    e._count_loan_months()
    e._defaulted[old] = True
    e._push_hazard_month()
    assert list(e._hazard_window) == [(1, 0, 1, 1)]


def test_main_bank_on_record_outsider_on_class_hazard():
    e = economy(banking=BankingConfig(**TEN, main_bank_pricing=True))
    head = 5
    e._hire(head, 6)
    e.firm_type[head] = CAPITALIST
    e.firm_line[head] = 1000
    e._founded_month[head] = e.month  # a young firm
    main = int(e._main_bank(head))
    other = next(b for b in range(10) if b != main)
    e._lend_firm(head, main, 100)
    e._lend_firm(head, other, 100)
    e._hazard_window.append((100, 7, 50, 0))  # young class hazard 0.07
    assert e._class_hazard(True) == pytest.approx(0.07)
    e._firm_pd = lambda cash_flow, balance, rate_ppb: 0.001  # the cash-flow PD
    e._repay_head(head, None)
    base = e.policy_rate + e.money_config.firm_spread
    assert e.banks[main].firm_rate_ppb[head] == monthly_rate_ppb(base + risk_premium(0.001))
    # min(max(0.001, 0.07), p* = 0.004): the premium for having no record, capped
    assert e.banks[other].firm_rate_ppb[head] == monthly_rate_ppb(base + risk_premium(0.004))
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_without_main_bank_pricing_every_lender_charges_the_same():
    e = economy(banking=BankingConfig(**TEN))
    head = 5
    e._hire(head, 6)
    e.firm_type[head] = CAPITALIST
    e.firm_line[head] = 1000
    main = int(e._main_bank(head))
    other = next(b for b in range(10) if b != main)
    e._lend_firm(head, main, 100)
    e._lend_firm(head, other, 100)
    e._firm_pd = lambda cash_flow, balance, rate_ppb: 0.001
    e._repay_head(head, None)
    assert e.banks[main].firm_rate_ppb[head] == e.banks[other].firm_rate_ppb[head]


def test_deposit_interest_paid_from_equity():
    e = economy(banking=BankingConfig(**TEN, deposit_rates=True), n=300)
    for bank in e.banks:
        bank.deposit_rate = 0.012  # 1,000,000 ppb a month
    assert monthly_rate_ppb(0.012) == 1_000_000
    b = int(e.deposit_bank[0])
    accounts = np.flatnonzero(e.deposit_bank == b)
    rich, poor, other = accounts[:3].tolist()
    total = int(e.money[accounts].sum())
    assert total >= 1500  # every account here is at bank b: moving money posts nothing
    e.money[accounts] = 0
    e.money[rich], e.money[poor], e.money[other] = 1000, 500, total - 1500
    money = e.money.copy()
    equity = [bank.equity for bank in e.banks]
    e._pay_deposit_interest()
    assert e.money[rich] == 1001  # 1 coin a month on 1,000 coins
    assert e.money[poor] == 500  # 500 milli-coins carried
    paid = e.money - money
    by_bank = np.zeros(10, dtype=np.int64)
    np.add.at(by_bank, e.deposit_bank, paid)
    assert [bank.month.deposit_interest for bank in e.banks] == by_bank.tolist()
    assert [eq - bank.equity for eq, bank in zip(equity, e.banks)] == by_bank.tolist()
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()
    e._pay_deposit_interest()
    assert e.money[poor] == 501  # the carried milli-coins make a coin in the second month
    # a cost in the bank's profit and cash profit
    assert e.banks[b].profit() == -e.banks[b].month.deposit_interest
    assert e.banks[b].cash_profit() == -e.banks[b].month.deposit_interest


def test_deposit_interest_reaches_firm_cash_and_not_a_treasury_at_the_cb():
    e = economy(banking=BankingConfig(**TEN, deposit_rates=True))
    for bank in e.banks:
        bank.deposit_rate = 0.012
    e.firm_cash[7] = 2000
    # new coins for the test: posted from the CB and counted as created
    e._post(e._cb_bank, int(e.cash_bank[7]), 2000)
    e._issued_net += 2000
    e.treasury = 5000
    e._post(e._cb_bank, e._treasury_bank, 5000)
    e._issued_net += 5000
    e._pay_deposit_interest()
    assert e.firm_cash[7] == 2002 and e.treasury == 5000
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_one_bank_treasury_at_bank_zero_earns_interest():
    e = economy(banking=BankingConfig(deposit_rates=True))
    e.banks[0].deposit_rate = 0.012
    e.treasury = 3000  # new coins at bank 0, posted from the CB and counted as created
    e._post(e._cb_bank, e._treasury_bank, 3000)
    e._issued_net += 3000
    e._pay_deposit_interest()
    assert e.treasury == 3003
    assert e.money_identity_gap() == 0 and (e.bank_identity_gaps() == 0).all()


def test_deposit_rate_starts_at_a_quarter_of_policy():
    e = economy(banking=BankingConfig(**TEN, deposit_rates=True))
    want = 0.25 * e.policy_rate
    assert all(bank.deposit_rate == pytest.approx(want) for bank in e.banks)
    assert e._deposit_rates() == pytest.approx(np.full(10, want))
    off = economy(banking=BankingConfig(**TEN))
    assert (off._deposit_rates() == 0).all()


def test_deposit_rate_moves_on_the_gap_within_bounds():
    e = economy(banking=BankingConfig(**TEN, deposit_rates=True, deposit_rate_step=0.001))
    policy = e.policy_rate
    deposits = e.deposits_by_bank()
    up, down, floor, cap = 0, 1, 2, 3
    starts = [0.002, 0.002, 0.0002, policy - 0.0001] + [0.002] * 6
    for bank, start in zip(e.banks, starts):
        bank.deposit_rate = start
    # g > 0 for `up` and `cap` (loans above deposits), g <= 0 elsewhere (no loans)
    for b in (up, cap):
        e.banks[b].loans = int(deposits[b]) + 10
    gaps = e._funding_gaps()
    assert gaps[up] > 0 and gaps[cap] > 0 and (np.delete(gaps, [up, cap]) <= 0).all()
    draws = FixedDraws([0.5] * 10)
    e._bank_rng = draws
    e._update_deposit_rates()
    assert draws.calls == [10]  # one draw per bank a month
    rates = e._deposit_rates()
    assert rates[up] == pytest.approx(0.0025)
    assert rates[down] == pytest.approx(0.0015)
    assert rates[floor] == 0.0  # clipped at 0
    assert rates[cap] == pytest.approx(policy)  # clipped at the policy rate
    # the gap counts the month's net outflow: a bank losing reserves needs funding
    e.banks[down].loans = 0
    outflow = int(deposits[down]) + 1
    e._books._position[down] -= outflow
    e._books._position[e._cb_bank] += outflow
    assert e._funding_gaps()[down] > 0


def test_record_holds_annual_deposit_rates_and_interest():
    banking = BankingConfig(**TEN, deposit_rates=True, main_bank_pricing=True)
    money = MoneyConfig(bank_enabled=True, price_response_enabled=True, bank_equity_init=0.05)
    e = economy(money, banking, n=200, k=3, seed=2, policy=MIXED_ECONOMY_POLICY)
    for _ in range(6):
        r = e.step_month()
        b = r.monetary.banks
        assert r.monetary.identity_gap == 0 and (b.book_gap == 0).all()
        assert b.deposit_rate == pytest.approx(e._deposit_rates())
        assert (b.deposit_rate >= 0).all() and (b.deposit_rate <= e.policy_rate + 1e-12).all()
        assert r.monetary.deposit_interest == int(b.deposit_interest.sum())
    assert r.monetary.deposit_interest > 0


@pytest.mark.slow
def test_one_bank_with_main_bank_pricing_matches_the_pin():
    money = MoneyConfig(**tcc.BANK)
    banking = BankingConfig(main_bank_pricing=True)
    assert run_hash_banking(money, banking) == tcc.FINGERPRINT_BANK_ON


def _layer2(seed: int) -> Economy:
    econ, money = arm_config(TOP_RUNG)
    banking = BankingConfig(**LAYER2)  # switch_cost is the calibrated default
    graph = build_graph(QUICK["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    return Economy(EconomyConfig(n_agents=QUICK["n_agents"], **econ), graph, rng,
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                   banking=banking)


@pytest.mark.slow
def test_natural_regime_rates_fall():
    e = _layer2(0)
    start = float(e._deposit_rates().mean())
    for _ in range(36):
        r = e.step_month()
        b = r.monetary.banks
        assert r.monetary.identity_gap == 0 and (b.book_gap == 0).all()
    assert float(b.deposit_rate.mean()) < start
