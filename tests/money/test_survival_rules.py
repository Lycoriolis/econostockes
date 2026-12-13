import math

import pytest

from econostockes.survival import (
    affordable_staff,
    buffer_coins,
    cash_staff,
    firm_units,
    founding_equity,
    live_vacancies,
    marginal_units,
    owner_draw,
    posted_wage,
    reset_growth,
    taylor_unemployment,
    wanted_staff,
)


def test_posted_wage():
    assert posted_wage(1.0, 50) == 50
    assert posted_wage(1.3, 50) == 65
    assert posted_wage(1.16, 50) == 58
    assert posted_wage(0.001, 50) == 1


def test_live_vacancies():
    from econostockes.system import CAPITALIST, COOPERATIVE, NO_FIRM, PUBLIC, STATE
    assert live_vacancies(CAPITALIST, 5, 3, False) == 2
    assert live_vacancies(CAPITALIST, 3, 5, False) == 0  # more staff than the target
    assert live_vacancies(CAPITALIST, 5, 3, True) == 0  # founded this month
    assert live_vacancies(PUBLIC, 5, 3, False) == 1  # the manager fills one position
    assert live_vacancies(PUBLIC, 5, 3, True) == 1  # a public employer is never "founded now"
    assert live_vacancies(PUBLIC, 1, 0, False) == 0
    for kind in (NO_FIRM, COOPERATIVE, STATE):
        assert live_vacancies(kind, 5, 0, False) == 0


def test_marginal_units_capital_bonus():
    assert marginal_units(1, 50, 25, 0.5, 1.0) == pytest.approx(1.5)
    assert marginal_units(2, 50, 25, 0.5, 1.0) == pytest.approx(1.5)
    assert marginal_units(3, 50, 25, 0.5, 1.0) == pytest.approx(1.0)
    assert marginal_units(3, 60, 25, 0.5, 1.0) == pytest.approx(1.2)
    assert marginal_units(1, 0, 25, 0.5, 1.0) == pytest.approx(1.0)


def test_firm_units():
    # the sum of `marginal_units` 1..n: n ** rho plus the capital bonus on the covered workers
    assert firm_units(0, 50, 25, 0.5, 1.0) == 0
    assert firm_units(3, 50, 25, 0.5, 1.0) == pytest.approx(4.0)
    assert firm_units(3, 0, 25, 0.5, 1.0) == pytest.approx(3.0)
    assert firm_units(4, 0, 25, 0.5, 0.5) == pytest.approx(2.0)
    for n in range(6):
        assert firm_units(n, 60, 25, 0.5, 0.8) == pytest.approx(
            sum(marginal_units(m, 60, 25, 0.5, 0.8) for m in range(1, n + 1)))


def test_wanted_staff():
    # amendment R1: the m-th worker earns S [q_m / (Q_o + q_m) - q_(m-1) / (Q_o + q_(m-1))],
    # S = price x node units, Q_o = node units - own units
    def f(price, node_units, own_units, wage=50, n_cash=20, k=0):
        return wanted_staff(price, node_units, own_units, wage, n_cash, k, 25, 0.5, 1.0)

    # S 1000, Q_o 100: MR(m) = 100000 / ((100 + m)(99 + m)) >= 9 up to m = 5 (9.16; m 6: 8.98)
    assert f(10, 100, 0, wage=9) == 5
    assert f(10, 100, 0, wage=9, n_cash=3) == 3
    # the review's case: 14 of 34 units (share 0.41), p 50.7, w 53. A share fixed at 0.41
    # gave 50.7 x 0.59 = 29.9 < 53 for every m, so no one; at the share m workers would have,
    # MR(m) = 1723.8 x 20 / ((20 + m)(19 + m)) >= 53 up to m = 6
    assert f(50.7, 34, 14, wage=53) == 6
    # a node that sold nothing last month: the price is what a unit earns
    assert f(60, 0, 0) == 20
    assert f(40, 0, 0) == 0
    assert f(40, 0, 0, k=50, n_cash=5) == 2  # 40 x 1.5 = 60 for the 2 covered workers
    assert f(None, 34, 14) == 20  # no price known: the test is skipped
    assert f(None, 34, 14, n_cash=-1) == 0


def test_affordable_staff():
    # amendment R4: the largest n with credit >= D(n) and credit - D(n) + p q(n) >= n w,
    # D(n) = w max(n - paid, 0)
    def f(credit, paid, price, k=0, rho=1.0, wage=50):
        return affordable_staff(credit, paid, wage, price, k, 25, 0.5, rho)

    assert f(100, 0, None) == 1  # no price: 2 w a worker from cash
    assert f(100, 0, 75) == 2  # the hires' revenue: 100 - 100 + 150 >= 100
    assert f(100, 0, 40) == 1  # 100 - 100 + 80 < 100
    assert f(0, 2, 75) == 2  # both paid: 0 + 150 >= 100, a third is due now and not covered
    assert f(20, 3, 40) == 2  # 20 + 120 < 150, 20 + 80 >= 100
    assert f(-1, 0, 75) == 0
    assert f(10_000, 0, 75) == 200  # D(n) binds: 10000 // 50
    assert f(10_000, 0, 30) == 142  # 10000 - 50 n + 30 n - 50 n >= 0
    assert f(100, 0, 40, k=50) == 2  # 100 - 100 + 40 x 3 >= 100 with the capital bonus
    for rho in (0.5, 0.8, 1.2, 2.0):  # the fast search agrees with a scan
        for credit, paid, price in ((300, 0, 45), (1000, 4, 70), (55, 1, None), (500, 2, 20)):
            scan = max(n for n in range(paid + credit // 50 + 1)
                       if credit - 50 * max(n - paid, 0) >= 0
                       and credit - 50 * max(n - paid, 0)
                       + (price or 0) * firm_units(n, 0, 25, 0.5, rho) >= 50 * n)
            assert f(credit, paid, price, rho=rho) == scan


def test_cash_staff():
    assert cash_staff(450, 3, 0, 50) == 3
    assert cash_staff(450, 3, 20, 50) == 3
    assert cash_staff(450, 3, 0, 45) == 3
    assert cash_staff(0, 0, 100, 50) == 2
    assert cash_staff(0, 0, -30, 50) == 0
    assert cash_staff(0, 0, 200, 51) == 3


def test_buffer_coins():
    assert buffer_coins(300, 3, 50, 27) == 90
    assert buffer_coins(300, 3, 120, 27) == 120
    assert buffer_coins(0, 0, 70, 27) == 70


def test_owner_draw():
    assert owner_draw(300, 90, 0, 150) == 150
    assert owner_draw(300, 90, 0, 500) == 210
    assert owner_draw(300, 90, 250, 150) == 0
    assert owner_draw(300, 90, 0, -20) == 0


def test_founding_equity():
    assert founding_equity(400, 50, 6) == 300
    assert founding_equity(120, 50, 6) == 120
    assert founding_equity(-5, 50, 6) == 0


def test_reset_growth():
    assert reset_growth(0.05, 0, 0.6, 0.1) == pytest.approx(0.03)
    assert reset_growth(-0.02, 0, 0.6, 0.1) == 0
    assert reset_growth(0.05, 0.2, 0.6, 0.1) == pytest.approx(0.05)
    assert reset_growth(math.nan, 0, 0.6, 0.1) == 0


def test_taylor_unemployment():
    assert taylor_unemployment("adaptive", [0.1, 0.2, 0.3], [], 0.25) == pytest.approx(0.35)
    assert taylor_unemployment("vu", [0.1, 0.3], [1.0, 3.0], 0.25) == pytest.approx(0.15)
    assert taylor_unemployment("vu", [0.1, 0.3], [2.0, 2.0], 0.25) == 0.25
    assert taylor_unemployment("vu", [0.1], [1.0], 0.25) == 0.25
    assert taylor_unemployment("adaptive", [0.1], [], 0.25) == 0.25
