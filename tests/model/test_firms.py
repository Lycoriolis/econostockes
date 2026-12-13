import dataclasses

import numpy as np
import pytest
from econostockes.firms import (firm_sizes, firm_exit_hazard, local_hhi, labour_income_share,
                                size_tail_exponent, type_shares)
from econostockes.record import MonthRecord
from econostockes.system import NO_FIRM, CAPITALIST, COOPERATIVE, PUBLIC, STATE


def rec(heads, staff_of, homes, sold=None, k=2, price=None, goods=None, wage_bill=0,
        member=None, month=0):
    """A hand-built record. `heads` maps head -> type, `staff_of` maps head -> staff list,
    `homes` is the home market of each of the n agents, `sold` maps head -> goods sold."""
    n = len(homes)
    firm = np.full(n, -1, dtype=np.int64)
    ftype = np.full(n, NO_FIRM, dtype=np.int64)
    fsold = np.zeros(n, dtype=np.int64)
    for h, t in heads.items():
        ftype[h] = t
        firm[h] = h
        for s in staff_of.get(h, []):
            firm[s] = h
        fsold[h] = (sold or {}).get(h, 0)
    mem = np.zeros(n, dtype=np.int64)
    for i, v in (member or {}).items():
        mem[i] = v
    z = np.zeros(n, dtype=np.int64)
    return MonthRecord(
        month=month, total_money=0, class_counts=np.zeros((k, 3), dtype=np.int64),
        node_money=np.zeros(k, dtype=np.int64),
        price=np.ones(k) if price is None else np.array(price, dtype=float),
        goods_sold=np.zeros(k, dtype=np.int64) if goods is None else np.array(goods, dtype=np.int64),
        flows=np.zeros((3, k, k), dtype=np.int64), wage_bill=wage_bill, revenue=0,
        agent_money=z.copy(), agent_home=np.array(homes, dtype=np.int64), agent_class=z.copy(),
        treasury=0, taxes=np.zeros((4, k), dtype=np.int64), welfare=np.zeros(k, dtype=np.int64),
        deaths=0, agent_revenue=z.copy(), agent_wages_paid=z.copy(), agent_wage_income=z.copy(),
        agent_welfare=z.copy(), agent_firm=firm, firm_type=ftype, firm_cash=z.copy(),
        firm_sold=fsold, agent_member_income=mem, bailouts=0)


# agents 0..9 at market 0 (agent 9 at market 1). Capitalist head 0 with staff 1,2,3;
# co-op head 4 with staff 5; state head 6 with staff 7,8; co-op head 9 alone.
LAYOUT = dict(heads={0: CAPITALIST, 4: COOPERATIVE, 6: STATE, 9: COOPERATIVE},
              staff_of={0: [1, 2, 3], 4: [5], 6: [7, 8]}, homes=[0] * 9 + [1])


def test_firm_sizes_count_staff_and_the_head_of_a_worker_firm():
    r = rec(**LAYOUT)
    # per head in index order: capitalist 3 (staff only), co-op 2, state 3, one-person co-op 1
    assert firm_sizes(r).tolist() == [3, 2, 3, 1]


def test_firm_sizes_empty_when_no_firm():
    assert firm_sizes(rec({}, {}, [0, 0])).tolist() == []


def test_firm_sizes_leave_out_a_public_employer_and_a_firm_without_producer():
    # capitalist head 0 with staff 1; capitalist head 2 alone (no producer); public employer 3
    # with staff 4 (it makes no goods): one size, firm 0's
    r = rec({0: CAPITALIST, 2: CAPITALIST, 3: PUBLIC}, {0: [1], 3: [4]}, [0] * 5)
    assert firm_sizes(r).tolist() == [1]


def test_local_hhi_two_firms_in_one_market():
    r = rec({0: CAPITALIST, 4: CAPITALIST}, {0: [1, 2], 4: [5]}, [0] * 6,
            sold={0: 30, 4: 10})
    out = local_hhi(r)
    assert out[0] == pytest.approx(6250.0) and np.isnan(out[1])


def test_local_hhi_uses_the_heads_market():
    r = rec({0: CAPITALIST, 1: CAPITALIST}, {0: [2], 1: [3]}, [0, 1, 0, 1], sold={0: 5, 1: 7})
    assert local_hhi(r).tolist() == [10_000.0, 10_000.0]


def test_local_hhi_counts_a_seller_whose_firm_ended_before_the_record():
    # agent 1 sold 10 units for a firm that has since ended (firm_type NO_FIRM at month end);
    # agent 0's firm sold 30. Shares 3/4 and 1/4 in market 0.
    r = rec({0: CAPITALIST}, {0: [2]}, [0, 0, 0], sold={0: 30})
    fsold = r.firm_sold.copy()
    fsold[1] = 10
    r = dataclasses.replace(r, firm_sold=fsold)
    assert r.firm_type[1] == NO_FIRM
    assert local_hhi(r)[0] == pytest.approx(10_000.0 * (0.75 ** 2 + 0.25 ** 2))


def test_local_hhi_nan_when_nothing_sold():
    r = rec({0: CAPITALIST}, {0: [1]}, [0, 0], sold={0: 0})
    assert np.isnan(local_hhi(r)).all()


def test_exit_hazard_one_firm_in_four_gone():
    heads = {0: CAPITALIST, 2: CAPITALIST, 4: COOPERATIVE, 6: STATE}
    a = rec(heads, {0: [1], 2: [3], 4: [5], 6: [7]}, [0] * 8, month=0)
    b = rec({k: v for k, v in heads.items() if k != 6}, {0: [1], 2: [3], 4: [5]}, [0] * 8,
            month=1)
    assert firm_exit_hazard([a, b]) == pytest.approx(0.25)


def test_exit_hazard_leaves_public_employers_out():
    # capitalist head 0 with staff 1 stays; public employer 2 with staff 3 is gone next month
    a = rec({0: CAPITALIST, 2: PUBLIC}, {0: [1], 2: [3]}, [0] * 4, month=0)
    b = rec({0: CAPITALIST}, {0: [1]}, [0] * 4, month=1)
    assert firm_exit_hazard([a, b]) == 0.0


def test_exit_hazard_pools_pairs_and_ignores_new_firms():
    f = lambda hs: rec({h: CAPITALIST for h in hs}, {h: [h + 1] for h in hs}, [0] * 8)
    # pairs: {0,2,4}->{0,2} (1 exit of 3), {0,2}->{0,2,6} (0 of 2): 1/5
    assert firm_exit_hazard([f([0, 2, 4]), f([0, 2]), f([0, 2, 6])]) == pytest.approx(0.2)


def test_labour_income_share_exact():
    r = rec({}, {}, [0, 0, 1], price=[2.0, 1.0], goods=[40, 20], wage_bill=60, member={0: 12, 2: 8})
    assert r.wage_bill == 60 and labour_income_share([r]) == pytest.approx(0.8 * 100 / 100)


def test_labour_income_share_sums_over_records_and_skips_nan_prices():
    a = rec({}, {}, [0], price=[2.0, np.nan], goods=[30, 0], wage_bill=30)
    b = rec({}, {}, [0], price=[1.0, 1.0], goods=[20, 20], wage_bill=10, member={0: 20})
    assert labour_income_share([a, b]) == pytest.approx(60 / 100)


def test_labour_income_share_nan_without_sales():
    assert np.isnan(labour_income_share([rec({}, {}, [0], goods=[0, 0], wage_bill=5)]))


def test_type_shares():
    s = type_shares(rec(**LAYOUT))
    # employed: capitalist staff 3; co-op 4,5,9 = 3; state 6,7,8 = 3 -> 9 people
    assert s == {"capitalist": pytest.approx(3 / 9), "cooperative": pytest.approx(3 / 9),
                 "state": pytest.approx(3 / 9)}


def test_one_person_coop_and_one_person_state_firm_have_size_one():
    for t, name in ((COOPERATIVE, "cooperative"), (STATE, "state")):
        r = rec({0: t}, {}, [0])
        assert firm_sizes(r).tolist() == [1]
        shares = type_shares(r)
        assert shares[name] == 1.0
        assert all(v == 0.0 for k, v in shares.items() if k != name)


def test_type_shares_nan_when_nobody_is_employed():
    s = type_shares(rec({}, {}, [0, 0]))
    assert set(s) == {"capitalist", "cooperative", "state"} and all(np.isnan(v) for v in s.values())


def test_tail_exponent_recovers_a_pareto_exponent():
    rng = np.random.default_rng(0)
    sizes = rng.pareto(2.0, 20000) + 1  # Pareto(alpha=2); rounding to integers would bias the tail
    assert size_tail_exponent(sizes, 0.1) == pytest.approx(2.0, rel=0.15)


def test_tail_exponent_exact():
    sizes = np.array([1, 1, 1, 1, 1, 1, 1, 1, 2, 4.0])    # k=1: threshold 2, log(4/2)
    assert size_tail_exponent(sizes, 0.1) == pytest.approx(1 / np.log(2))


@pytest.mark.parametrize("bad", [0.0, 1.0, -0.1, float("nan")])
def test_tail_exponent_rejects_bad_fraction(bad):
    with pytest.raises(ValueError, match="tail_fraction"):
        size_tail_exponent(np.arange(1, 50.0), bad)


def test_tail_exponent_rejects_bad_sizes():
    for bad in ([], [1.0, 1.0, 1.0, 1.0], [0.0, 1, 2, 3]):
        with pytest.raises(ValueError, match="sizes"):
            size_tail_exponent(np.array(bad), 0.25)


def test_empty_records_raise_naming_records():
    with pytest.raises(ValueError, match="records"):
        firm_exit_hazard([])
    with pytest.raises(ValueError, match="records"):
        firm_exit_hazard([rec({}, {}, [0])])      # one record has no pair
    with pytest.raises(ValueError, match="records"):
        labour_income_share([])
