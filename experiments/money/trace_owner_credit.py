"""Number trace for docs/results/14-owner-credit.md: recomputes every number the document quotes
from `results/owner_credit.json` (written by `uv run python -m experiments.money.owner_credit --workers
8 --out results`), and from `results/public_finance.json` and `results/survival_b.json` for the
references. Nothing here runs the model.

"a ± b" is the mean and sample sd (ddof 1) over the seeds where the field is finite; "(n = k)"
is added when k < 5. Steps are seed-paired against the previous rung (arm − baseline per seed,
then mean ± sd): the JSON's `steps`, recomputed here from `rows`. Shares, rates, survival and
hazards are printed in percent (field × 100); money is in coins.

Usage: uv run python -m experiments.money.trace_owner_credit [owner_credit.json [public_finance.json
[survival_b.json]]]
"""

import math
import os
import statistics
import sys

from experiments.money.trace_survival_b import MAIN, Trace, _ms, _num, _steps_table, _table

PF = tuple(f"{a}_pf" for a in MAIN)
RUNGS = ("", "_legal", "_legal_uw", "_legal_uw_recap")
P = 100
CREDIT = [
    ("bank failures a run", "credit.bank_failures", 1),
    ("failure episodes", "credit.failure_episodes", 1),
    ("zero-equity bank-months (of 1,200)", "credit.zero_equity_bank_months", 1),
    ("credit-dead months (of 240)", "credit.credit_dead_months", 1),
]
BOOKS = [
    ("household write-offs (coins)", "credit.hh_write_offs", 1),
    ("firm write-offs (coins)", "credit.firm_write_offs", 1),
    ("mean loans (coins)", "credit.mean_loans", 1),
    ("mean money stock (coins)", "credit.mean_money_stock", 1),
]
SURV = [
    ("employer firms 12 m %", "survival_employer_firms_12m", P),
    ("employer firms 60 m %", "survival_employer_firms_60m", P),
    ("employer firms 120 m %", "survival_employer_firms_120m", P),
    ("survival 12 m, all firms %", "survival_12m", P),
    ("hazard 0–12 m %/month", "hazard_age.0_12", P),
    ("hazard 12–24 m (age 1) %/month", "hazard_age.12_24", P),
    ("hazard 24–60 m %/month", "hazard_age.24_60", P),
    ("hazard 60–120 m %/month", "hazard_age.60_120", P),
    ("hazard 120–240 m %/month", "hazard_age.120_240", P),
    ("exit rate %/month", "exit_rate", P),
    ("median life, months", "median_life", 1),
]
HEADS = [
    ("firm heads % of agents", "heads_share", P),
    ("solo share of firms %", "solo_share", P),
    ("labour-force u %", "labour_force_u", P),
    ("workers % of agents", "worker_share", P),
]
PUBLIC = [
    ("UI % of GDP", "public_shares.ui_gdp", P),
    ("assistance % of GDP", "public_shares.assistance_gdp", P),
    ("public wages % of GDP", "public_shares.public_wages_gdp", P),
    ("purchases % of GDP", "public_shares.purchases_gdp", P),
    ("public employment % of jobs", "public_shares.public_employment_share", P),
    ("replacement gross %", "public_shares.replacement_gross", P),
    ("replacement net %", "public_shares.replacement_net", P),
    ("shortfall months", "public_shares.shortfall_months", 1),
    ("treasury % of money", "public_shares.treasury_share_of_money", P),
    ("treasury % of money, max", "public_shares.treasury_share_of_money_max", P),
    ("treasury ÷ budget (months)", "public_shares.treasury_over_budget", 1),
    ("government spending (pool)", "pool.government_spending", 1),
]
POOL = [("profit", "pool.profit", 1), ("owner spending", "pool.owner_spending", 1),
        ("investment", "pool.investment", 1),
        ("non-owner net saving", "pool.nonowner_net_saving", 1),
        ("capitalist revenue", "pool.capitalist_revenue", 1), ("margin %", "pool.margin", P)]
ECON = [("policy rate %/yr", "policy_rate", P), ("mean price", "mean_price", 1),
        ("entrants a run", "entrants", 1), ("employer firms a run", "employer_firms", 1)]
LEVELS = ("books_pf", "founding_pf")


def _vals(t: Trace, arm: str, field: str) -> list:
    return [x for x in t.vals(arm, field) if x is not None and math.isfinite(x)]


def _mean_over(t: Trace, arms, field: str, scale: float = 1.0) -> str:
    """Per-seed mean of `field` over `arms` (computed), then mean ± sd over seeds."""
    cols = [t.vals(a, field) for a in arms]
    return _ms([statistics.fmean(c[i] for c in cols) for i in range(len(cols[0]))], scale)


def _row(cells) -> str:
    return "| " + " | ".join(cells) + " |"


def tables(t: Trace) -> dict:
    """The markdown tables of the document, keyed by name (printed by `main`)."""
    allb = MAIN + PF
    top = "_legal_uw_recap"
    out: dict = {}

    def table(head, rows):
        return "\n".join([_row(head), "|---" * len(head) + "|"] + [_row(r) for r in rows])

    out["fail"] = table(
        ["base", "bank failures", "failure episodes", "zero-equity bank-months", "credit-dead months"],
        [[f"`{b}`"] + [t.s(b, f) for f in ("credit.bank_failures", "credit.failure_episodes",
                                          "credit.zero_equity_bank_months",
                                          "credit.credit_dead_months")] for b in allb])
    for name, bases in (("pooled", MAIN), ("pf", PF)):
        rows = []
        for label, field, sc in CREDIT + BOOKS:
            rows.append([label] + [_mean_over(t, [b + r for b in bases], field, sc)
                                   for r in RUNGS])
        out[f"ladder_{name}"] = table(["mean over the 8 bases"] + [
            "rung 0" if not r else f"`{r}`" for r in RUNGS], rows)
    for name, key, label in (("wo", ("credit.hh_write_offs", "credit.firm_write_offs"), ""),
                             ("loans", ("credit.mean_loans", "credit.mean_money_stock"), "")):
        head = ["base"] + [f"{lab} {r or 'rung 0'}" for lab in ("hh" if name == "wo" else
                                                              "loans", "firm" if name == "wo"
                                                              else "money") for r in RUNGS[:3]]
        rows = [[f"`{b}`"] + [t.s(b + r, f) for f in key for r in RUNGS[:3]] for b in allb]
        out[name] = table(head, rows)
    f3 = ("survival_employer_firms_12m", "survival_employer_firms_60m",
          "survival_employer_firms_120m")
    for name, bases in (("pooled", MAIN), ("pf", PF)):
        rows = []
        for b in bases:
            rows.append([f"`{b}`", " / ".join(t.s(b, f, P) for f in f3),
                         " / ".join(t.s(b + top, f, P) for f in f3),
                         t.pair(b + top, b, f3[0], P), t.pair(b + top, b, f3[1], P),
                         t.pair(b + top, b, f3[2], P)])
        out[f"surv_{name}"] = table(["base", "rung 0, employer 12 / 60 / 120 m %",
                                     "top rung, 12 / 60 / 120 m %", "step 12 m", "step 60 m",
                                     "step 120 m"], rows)
        rows = [[f"`{b}`"] + [t.pair(b + RUNGS[i], b + RUNGS[i - 1], f, P) for i in (1, 2)
                              for f in f3[:2]] for b in bases]
        out[f"survsteps_{name}"] = table(["base", "`_legal` 12 m", "`_legal` 60 m",
                                          "`_legal_uw` 12 m", "`_legal_uw` 60 m"], rows)
    for key, field in (("heads", "heads_share"), ("solo", "solo_share"),
                       ("u", "labour_force_u")):
        rows = [[f"`{b}`"] + [t.s(b + r, field, P) for r in RUNGS[:3]]
                + [t.pair(b + top, b, field, P)] for b in allb]
        out[key] = table(["base", "rung 0", "`_legal`", "`_legal_uw`", "step, top − rung 0"], rows)
    items = (SURV[:3] + [SURV[5]] + HEADS[:3] + CREDIT + BOOKS[:3])
    gl = ("founding", "founding_pf", "learning_pf")
    out["glance"] = table(
        ["measure"] + [f"`{a}` {c}" for a in gl for c in ("rung 0", "top", "step")],
        [[lab_] + [x for a in gl for x in (t.s(a, f, sc), t.s(a + top, f, sc),
                                         t.pair(a + top, a, f, sc))]
                for lab_, f, sc in items])
    pub = PUBLIC[:9]
    out["pub_top"] = table(["measure"] + [f"`{b}`" for b in PF],
                           [[lab_] + [t.s(b + top, f, sc) for b in PF] for lab_, f, sc in pub])
    out["pub_step"] = table(["measure"] + [f"`{b}`" for b in PF],
                            [[lab_] + [t.pair(b + top, b, f, sc) for b in PF] for lab_, f, sc in pub])
    out["pool_top"] = table(["measure"] + [f"`{b}`" for b in PF],
                            [[lab_] + [t.s(b + top, f, sc) for b in PF]
                             for lab_, f, sc in POOL + ECON[:2]])
    out["pool_step"] = table(["measure"] + [f"`{b}`" for b in PF],
                             [[lab_] + [t.pair(b + top, b, f, sc) for b in PF]
                              for lab_, f, sc in POOL + ECON[:2]])
    return out


def _same(t: Trace, a: str, b: str, fields) -> bool:
    return all(t.vals(a, f) == t.vals(b, f) for f in fields)


def _rung0_vs_public_finance(t: Trace, pf: Trace) -> None:
    """Rung-0 rows equal public_finance.json's on every shared field (flattened)."""
    n = 0
    for arm in MAIN + PF:
        shared = [f for f in t.rows[arm][0] if f in pf.rows[arm][0]]
        for f in shared:
            a, b = t.vals(arm, f), pf.vals(arm, f)
            assert all(x == y or (isinstance(x, float) and isinstance(y, float)
                                  and math.isnan(x) and math.isnan(y))
                       for x, y in zip(a, b)), (arm, f)
            n += 1
    print(f"rung-0 rows equal public_finance.json on {n} (arm, field) pairs in all 16 bases; "
          f"public_finance.json has `credit`: {'credit.bank_failures' in pf.rows['books_pf'][0]}")


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "results/owner_credit.json"
    pf_path = sys.argv[2] if len(sys.argv) > 2 else "results/public_finance.json"
    sb_path = sys.argv[3] if len(sys.argv) > 3 else "results/survival_b.json"
    t = Trace(path)
    d = t.d
    t.check_summary()
    print("## header")
    print("size", d["size"], "seeds", d["seeds"], "window", d["window"])
    print("runs", len(d["run_seconds"]), "arms", len(d["arms"]), "wall_time_s",
          round(d["wall_time_s"]))
    print("checks", d["checks"])
    print("min treasury over all runs", min(d["min_treasury"].values()))
    print("summary and steps recomputed from rows: equal")
    if os.path.exists(pf_path):
        _rung0_vs_public_finance(t, Trace(pf_path))
    if os.path.exists(sb_path):
        ref = Trace(sb_path)
        fields = ("survival_employer_firms_12m", "survival_employer_firms_60m",
                  "survival_employer_firms_120m", "heads_share", "labour_force_u", "solo_share")
        for arm in MAIN:
            for f in fields:
                a, b = t.vals(arm, f), ref.vals(arm, f)
                assert all(x == y or (isinstance(x, float) and math.isnan(x) and math.isnan(y))
                           for x, y in zip(a, b)), (arm, f)
        print(f"rung-0 pooled rows equal {sb_path} on {len(fields)} traced fields")
    sw = d["survival"]["books_legal"]
    print("legal_form", sw["legal_form"], "guarantee", sw["guarantee"], "| books_legal_uw "
          "self_employed_underwriting", d["money"]["books_legal_uw"]["self_employed_underwriting"],
          "underwriting_months", d["money"]["books_legal_uw"].get("underwriting_months"),
          "| recap bail_in_amount", d["banking"]["books_legal_uw_recap"]["bail_in_amount"],
          "capital_ratio_min", d["money"]["books"]["capital_ratio_min"],
          "bank_equity_init", d["money"]["books"]["bank_equity_init"],
          "n_banks", d["banking"]["books"]["n_banks"])

    groups = {"pooled": MAIN, "pf": PF}
    for gname, bases in groups.items():
        print(f"\n## {gname}: mean over the 8 bases, per seed (computed)")
        print("| measure | " + " | ".join(f"`+{r or 'rung 0'}`" for r in RUNGS) + " |")
        print("|---|---|---|---|---|")
        for label, field, sc in CREDIT + BOOKS:
            print(f"| {label} | " + " | ".join(
                _mean_over(t, [b + r for b in bases], field, sc) for r in RUNGS) + " |")
        print(f"\n### {gname} total over the 8 bases, per seed (computed)")
        for label, field, sc in CREDIT + BOOKS[:2]:
            print(f"| {label} | " + " | ".join(
                _ms([sum(t.vals(b + r, field)[i] for b in bases) for i in range(5)], sc)
                for r in RUNGS) + " |")
        print(f"\n### {gname}: how many bases have a nonzero count (computed)")
        for field in ("credit.bank_failures", "credit.failure_episodes",
                      "credit.zero_equity_bank_months", "credit.credit_dead_months"):
            print(field, [sum(1 for b in bases
                              if statistics.fmean(t.vals(b + r, field)) > 0) for r in RUNGS])

    print("\n## bank failures by base and rung")
    for field, label in (("credit.bank_failures", "bank failures a run"),
                         ("credit.failure_episodes", "failure episodes"),
                         ("credit.zero_equity_bank_months", "zero-equity bank-months"),
                         ("credit.credit_dead_months", "credit-dead months")):
        print(f"\n### {label}")
        print("| base | " + " | ".join(f"`+{r or 'rung 0'}`" for r in RUNGS) + " |")
        print("|---|---|---|---|---|")
        for b in MAIN + PF:
            print(f"| `{b}` | " + " | ".join(t.s(b + r, field) for r in RUNGS) + " |")
    print("\n### per-seed counts at rung 0, PF bases")
    for b in PF + MAIN:
        for f in ("credit.bank_failures", "credit.failure_episodes",
                  "credit.zero_equity_bank_months", "credit.credit_dead_months"):
            print(f"{b} {f}: {t.per_seed(b, f)}")
    print("\n### rung-0 failures per zero-equity bank-month and per episode (computed, PF sums)")
    for b in PF:
        print(b, "failures − episodes per seed:",
              [int(x - y) for x, y in zip(t.vals(b, "credit.bank_failures"),
                                          t.vals(b, "credit.failure_episodes"))])
        print(b, "repeat share of failures % per seed:",
              [round(P * (1 - y / x), 1) if x else None for x, y in zip(
                  t.vals(b, "credit.bank_failures"), t.vals(b, "credit.failure_episodes"))])
    print("\n### repeat share of all PF failures, rung 0 (computed): (failures − episodes) ÷ "
          "failures, summed over the 8 pf bases per seed")
    f_, e_ = ([sum(t.vals(b, k)[i] for b in PF) for i in range(5)]
              for k in ("credit.bank_failures", "credit.failure_episodes"))
    print(_ms([(x - y) / x for x, y in zip(f_, e_)], P), "| failures", _ms(f_), "| episodes",
          _ms(e_))
    f_, e_ = ([sum(t.vals(b, k)[i] for b in MAIN) for i in range(5)]
              for k in ("credit.bank_failures", "credit.failure_episodes"))
    print("pooled:", _ms([(x - y) / x for x, y in zip(f_, e_)], P), "| failures", _ms(f_),
          "| episodes", _ms(e_))
    print("seeds with every bank credit-dead for the whole window (240 months), by pf base:")
    for b in PF:
        cd = t.vals(b, "credit.credit_dead_months")
        print(f"  {b}: {sum(1 for x in cd if x == 240)} of 5; mean loans at rung 0 "
              f"{t.s(b, 'credit.mean_loans')}; range of months {min(cd):.0f}–{max(cd):.0f}")
    print("\n## rung 0 → +recap rung equal? (rows identical on every field)")
    for b in MAIN + PF:
        a, c = b + "_legal_uw", b + "_legal_uw_recap"
        eq = all(t.rows[a][i] == t.rows[c][i] for i in range(5))
        print(f"{b}: _legal_uw rows == _legal_uw_recap rows: {eq}")
    print("bank failures + episodes + zero-equity in all 16 `_legal` rungs, all seeds:",
          sorted({x for b in MAIN + PF for r in RUNGS[1:]
                  for f in ("credit.bank_failures", "credit.failure_episodes",
                            "credit.zero_equity_bank_months", "credit.credit_dead_months")
                  for x in t.vals(b + r, f)}))

    print("\n## the books, by base and rung")
    for b in MAIN + PF:
        print(f"\n### {b}")
        _table(t, [b + r for r in RUNGS], BOOKS)
        _steps_table(t, [(b + RUNGS[i], b + RUNGS[i - 1]) for i in (1, 2, 3)], BOOKS)
    print("\n## write-off ratios (computed per seed)")
    for b in MAIN + PF:
        print(b, "hh write-offs, rung 0 → _legal:",
              t.s(b, "credit.hh_write_offs"), "→", t.s(b + "_legal", "credit.hh_write_offs"),
              "| firm:", t.s(b, "credit.firm_write_offs"), "→",
              t.s(b + "_legal", "credit.firm_write_offs"))
    for gname, bases in groups.items():
        for r in RUNGS:
            hh = [sum(t.vals(b + r, "credit.hh_write_offs")[i] for b in bases) for i in range(5)]
            fm = [sum(t.vals(b + r, "credit.firm_write_offs")[i] for b in bases)
                  for i in range(5)]
            print(f"{gname} `{r or 'rung 0'}` total hh {_ms(hh)}, firm {_ms(fm)}, "
                  f"hh share of write-offs % {_ms([x / (x + y) for x, y in zip(hh, fm)], P)}")

    print("\n## survival, by base: rung 0 and each rung, with steps")
    for b in MAIN + PF:
        print(f"\n### {b}")
        _table(t, [b + r for r in RUNGS], SURV)
        _steps_table(t, [(b + RUNGS[i], b + RUNGS[i - 1]) for i in (1, 2, 3)], SURV)
        _steps_table(t, [(b + "_legal_uw_recap", b)], SURV[:3])
    print("\n## survival: the `_legal` step against rung 0, employer 12 m / 60 m / 120 m")
    for b in MAIN + PF:
        print(f"{b}: " + " | ".join(t.pair(b + "_legal", b, f, P) for f in (
            "survival_employer_firms_12m", "survival_employer_firms_60m",
            "survival_employer_firms_120m")))
    print("\n## the top rung against rung 0, employer 12 m / 60 m / 120 m")
    for b in MAIN + PF:
        print(f"{b}: " + " | ".join(t.s(b + "_legal_uw_recap", f, P) for f in (
            "survival_employer_firms_12m", "survival_employer_firms_60m",
            "survival_employer_firms_120m")) + " | step vs rung 0: " + " | ".join(
            t.pair(b + "_legal_uw_recap", b, f, P) for f in (
                "survival_employer_firms_12m", "survival_employer_firms_60m",
                "survival_employer_firms_120m")))

    print("\n## heads, solo share, labour-force u")
    for b in MAIN + PF:
        print(f"\n### {b}")
        _table(t, [b + r for r in RUNGS], HEADS)
        _steps_table(t, [(b + RUNGS[i], b + RUNGS[i - 1]) for i in (1, 2, 3)], HEADS)
        _steps_table(t, [(b + "_legal_uw_recap", b)], HEADS)

    print("\n## the public-finance measures, pf bases, by rung")
    for b in PF:
        print(f"\n### {b}")
        _table(t, [b + r for r in RUNGS], PUBLIC)
        _steps_table(t, [(b + RUNGS[i], b + RUNGS[i - 1]) for i in (1, 2, 3)], PUBLIC)
        _steps_table(t, [(b + "_legal_uw_recap", b)], PUBLIC)
    print("\n## the profit pool, economy, by rung")
    for b in MAIN + PF:
        print(f"\n### {b}")
        _table(t, [b + r for r in RUNGS], POOL + ECON)
        _steps_table(t, [(b + "_legal_uw_recap", b)], POOL + ECON)

    print("\n## ranges over bases of the top-rung − rung-0 step (computed from per-base means)")
    for gname, bases in groups.items():
        for label, field, sc in SURV[:3] + HEADS[:3] + PUBLIC[:5]:
            if gname == "pooled" and field.startswith("public_shares") or \
                    gname == "pooled" and field == "pool.government_spending":
                continue
            ds = [statistics.fmean(_vals(t, b + "_legal_uw_recap", field))
                  - statistics.fmean(_vals(t, b, field)) for b in bases]
            print(f"{gname} {label}: min {_num(min(ds) * sc, 3)}, max {_num(max(ds) * sc, 3)}")

    top = [b + "_legal_uw_recap" for b in MAIN + PF]
    print("\n## top rung, all 16 bases (section tables)")
    for group, arms_, items in (
            ("survival and heads", top, SURV[:6] + HEADS),
            ("public finance (pf bases)", top[8:], PUBLIC[:9]),
            ("pool and economy", top, POOL[:1] + POOL[3:5] + ECON[:2])):
        print(f"\n### {group}")
        _table(t, arms_, items)
    print("\n### rung 0 against the top rung, pf bases (rung 0 columns)")
    _table(t, PF, PUBLIC[:9] + POOL + ECON)
    print("\n### top − rung 0 steps, all 16 bases")
    _steps_table(t, [(a, a.removesuffix("_legal_uw_recap")) for a in top],
                 SURV[:6] + HEADS + POOL[:1] + POOL[3:5] + ECON[:2])
    _steps_table(t, [(a, a.removesuffix("_legal_uw_recap")) for a in top[8:]], PUBLIC[:9])

    print("\n## survival against plan B's targets (computed: target − value, points)")
    tg = {"survival_employer_firms_12m": 79.6, "survival_employer_firms_60m": 50.6,
          "survival_employer_firms_120m": 34.7}
    for b in ("founding", "learning", "founding_pf", "learning_pf"):
        for r in ("", "_legal_uw_recap"):
            # seeds where no employer firm is at risk at that age (NaN, null in the JSON) are left
            # out, as in `_vals`
            vals = [statistics.fmean(_vals(t, b + r, f)) * P for f in tg]
            print(f"{b + r}: " + " / ".join(_num(v, 3) for v in vals) + " | gap to target "
                  + " / ".join(_num(g - v, 3) for g, v in zip(tg.values(), vals)))
    print("hazard at age 1 over 2.03%, computed per seed (mean ± sd):")
    for a in ("founding_pf", "founding_pf_legal_uw_recap", "learning_pf",
              "learning_pf_legal_uw_recap", "founding", "founding_legal_uw_recap"):
        print(f"  {a}: " + _ms([x / 0.0203 for x in _vals(t, a, "hazard_age.12_24")]))

    print("\n## counts of top-rung steps beyond the spread (|mean| > sd), computed")
    top_ = "_legal_uw_recap"
    for f in ("survival_employer_firms_12m", "survival_employer_firms_60m",
              "survival_employer_firms_120m"):
        neg, pos = [], []
        for b in MAIN + PF:
            dv = [x - y for x, y in zip(t.vals(b + top_, f), t.vals(b, f))
                  if x is not None and y is not None and math.isfinite(x) and math.isfinite(y)]
            if len(dv) < 2:
                continue
            m, sd = statistics.fmean(dv), statistics.stdev(dv)
            if abs(m) > sd:
                (neg if m < 0 else pos).append(b)
        print(f"{f}: negative beyond spread {neg}; positive beyond spread {pos}")
    for rung_i, lab in ((2, "_legal_uw vs _legal"), (3, "recap vs _legal_uw")):
        for f in ("credit.mean_loans", "credit.hh_write_offs", "credit.firm_write_offs"):
            neg, pos = [], []
            for b in MAIN + PF:
                a_, c_ = b + RUNGS[rung_i], b + RUNGS[rung_i - 1]
                dv = [x - y for x, y in zip(t.vals(a_, f), t.vals(c_, f))]
                m, sd = statistics.fmean(dv), statistics.stdev(dv)
                if abs(m) > sd:
                    (neg if m < 0 else pos).append(b)
            print(f"{lab} {f}: negative beyond spread {len(neg)}; positive beyond {len(pos)}")
    for f in ("credit.hh_write_offs", "credit.firm_write_offs", "credit.mean_loans"):
        neg, pos = [], []
        for b in MAIN + PF:
            dv = [x - y for x, y in zip(t.vals(b + "_legal", f), t.vals(b, f))]
            m, sd = statistics.fmean(dv), statistics.stdev(dv)
            if abs(m) > sd:
                (neg if m < 0 else pos).append(b)
        print(f"_legal vs rung 0 {f}: negative beyond spread {len(neg)} {neg}; "
              f"positive beyond {len(pos)} {pos}")
    print("\n## government consumption, public wages + purchases % of GDP (computed)")
    for b in PF:
        for r in ("", top_):
            g = [x + y for x, y in zip(t.vals(b + r, "public_shares.public_wages_gdp"),
                                       t.vals(b + r, "public_shares.purchases_gdp"))]
            print(f"{b + r}: {_ms(g, P)}")

    print("\n## document tables")
    for name, md in tables(t).items():
        print(f"\n### table {name}\n{md}")

    print("\n## per-seed values")
    for a, f, sc in [("founding_pf", "survival_employer_firms_12m", P),
                     ("founding_pf_legal_uw_recap", "survival_employer_firms_12m", P),
                     ("founding_pf_legal_uw_recap", "survival_employer_firms_120m", P),
                     ("founding_pf_legal_uw_recap", "labour_force_u", P),
                     ("founding_pf_legal_uw_recap", "public_shares.ui_gdp", P)]:
        print(f"{a} {f}: {t.per_seed(a, f, sc)}")
    print("\n## calm-time reference (several-banks spec, section 8: about 0.1 a decade for ten banks)")
    n_banks = d["banking"]["books"]["n_banks"]
    years = (d["window"][1] - d["window"][0]) / 12
    per_run = 0.1 * (years / 10) * (n_banks / 10)
    runs_up = len(MAIN + PF) * len(d["seeds"]) * 3
    print(f"{n_banks} banks, {years:.0f} years: {per_run:.1f} failures a run (computed, linear "
          f"in banks and years); over {runs_up} runs at rungs 1 to 3: {per_run * runs_up:.0f}")
    print("diagnosis (spec, Why; development diagnostic): 78-96% of household write-offs, "
          "heads default on 48-67% of household loans")
    print("\n## targets (plan B)")
    print("employer firms 12 / 60 / 120 m: 79.6 / 50.6 / 34.7 %; hazard age 1: 2.03 %/month")


if __name__ == "__main__":
    main()
