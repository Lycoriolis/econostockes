"""Number trace for docs/results/13-public-finance.md: recomputes every number the document
quotes from `results/public_finance.json` (written by `uv run python -m
experiments.money.public_finance --workers 8 --out results`) and, for the pooled reference,
`results/survival_b.json`. Nothing here runs the model.

"a ± b" is the mean and sample sd (ddof 1) over the seeds where the field is finite; "(n = k)"
is added when k < 5. Steps are seed-paired (arm − baseline per seed, then mean ± sd): the JSON's
`steps` for an arm and its baseline (`<arm>_pf` against the pooled `<arm>`, the sweeps against
`founding_pf`), or computed here from `rows` for other pairs. Shares, rates, survival and
hazards are printed in percent (field × 100).

The bank-failure restatement of section 4 (failure episodes, zero-equity bank-months,
credit-dead months, the repeat share, and the first-rung survival quoted there) is not in
`public_finance.json`, which has no `credit` block. It is read from the rung-0 and `_legal` rows
of `results/owner_credit.json` (written by `experiments.money.owner_credit`), whose rung-0 rows equal
`public_finance.json`'s on every field both hold; that equality is asserted here.

Usage: uv run python -m experiments.money.trace_public_finance [public_finance.json [survival_b.json
[owner_credit.json]]]
"""

import math
import os
import sys

from experiments.money.trace_survival_b import MAIN, Trace, _ms, _steps_table, _table

PF = tuple(f"{a}_pf" for a in MAIN)
SWEEPS = ("founding_pf_ui_months_12", "founding_pf_assist_share_0.2",
          "founding_pf_assist_share_0.4", "founding_pf_release_12", "founding_pf_release_60")
P = 100


def _survival_b_equal(t: Trace, path: str) -> None:
    """The pooled rows equal plan B's rows of the same arm and seed on the fields traced here
    (the run's `pooled_matches_survival_b` checks every common field)."""
    ref = Trace(path)
    fields = ("survival_employer_firms_12m", "survival_employer_firms_60m",
              "survival_employer_firms_120m", "heads_share", "labour_force_u", "solo_share",
              "hazard_age.12_24", "pool.profit")
    for arm in MAIN:
        for f in fields:
            a, b = t.vals(arm, f), ref.vals(arm, f)
            assert all((x is None and y is None) or x == y or (
                isinstance(x, float) and isinstance(y, float) and math.isnan(x)
                and math.isnan(y)) for x, y in zip(a, b)), (arm, f)
    print(f"pooled rows equal {path} on {len(fields)} traced fields in all {len(MAIN)} arms")


def _bank_failure_restatement(t: Trace, oc_path: str) -> None:
    """Section 4's episodes, zero-equity and credit-dead counts, from owner_credit.json."""
    if not os.path.exists(oc_path):
        print(f"\n## bank failures as episodes: {oc_path} not found, section skipped")
        return
    oc = Trace(oc_path)
    n = 0
    for arm in MAIN + PF:
        for f in oc.rows[arm][0]:
            if f in t.rows[arm][0]:
                assert oc.vals(arm, f) == t.vals(arm, f) or all(
                    x == y or (isinstance(x, float) and math.isnan(x) and math.isnan(y))
                    for x, y in zip(oc.vals(arm, f), t.vals(arm, f))), (arm, f)
                n += 1
    print(f"\n## bank failures as episodes (from {oc_path}, rung 0)")
    print(f"rung-0 rows equal this file's on {n} (arm, field) pairs in all 16 arms; this file "
          f"has `credit`: {'credit.bank_failures' in t.rows['books_pf'][0]}")
    cols = [("failure episodes", "credit.failure_episodes"),
            ("zero-equity bank-months (of 1,200)", "credit.zero_equity_bank_months"),
            ("credit-dead months (of 240)", "credit.credit_dead_months"),
            ("mean loans (coins)", "credit.mean_loans")]
    for label, field in cols:
        print(f"{label}, pf arms: " + " | ".join(f"{a} {oc.s(a, field)}" for a in PF))
        print(f"{label}, pooled arms: " + " | ".join(f"{a} {oc.s(a, field)}" for a in MAIN))
    print("bank_failures, pf arms (oc): " + " | ".join(f"{a} {oc.s(a, 'credit.bank_failures')}"
                                                       for a in PF))
    f_ = [sum(oc.vals(a, "credit.bank_failures")[i] for a in PF) for i in range(5)]
    e_ = [sum(oc.vals(a, "credit.failure_episodes")[i] for a in PF) for i in range(5)]
    print("repeat share of pf failures % (computed, per seed over the 8 pf arms): "
          + _ms([(x - y) / x for x, y in zip(f_, e_)], P))
    print("seeds with every bank credit-dead for all 240 months:")
    for a in PF:
        cd = oc.vals(a, "credit.credit_dead_months")
        print(f"  {a}: {sum(1 for x in cd if x == 240)} of 5 (months {min(cd):.0f}–{max(cd):.0f})")
    print("founding_pf per seed: failures " + oc.per_seed("founding_pf", "credit.bank_failures")
          + "; episodes " + oc.per_seed("founding_pf", "credit.failure_episodes")
          + "; zero-equity " + oc.per_seed("founding_pf", "credit.zero_equity_bank_months")
          + "; credit-dead " + oc.per_seed("founding_pf", "credit.credit_dead_months"))
    print("first rung of owner credit, employer firms 12 / 60 / 120 m %:")
    for a in ("learning_pf", "founding_pf"):
        print(f"  {a}_legal: " + " / ".join(oc.s(a + "_legal", f, P) for f in (
            "survival_employer_firms_12m", "survival_employer_firms_60m",
            "survival_employer_firms_120m")))
    print("all pf failures at the first rung of owner credit and above: "
          + str(sorted({x for a in PF for r in ("_legal", "_legal_uw", "_legal_uw_recap")
                        for x in oc.vals(a + r, "credit.bank_failures")})))


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "results/public_finance.json"
    ref_path = sys.argv[2] if len(sys.argv) > 2 else "results/survival_b.json"
    oc_path = sys.argv[3] if len(sys.argv) > 3 else "results/owner_credit.json"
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
    _survival_b_equal(t, ref_path)
    pol = d["policy"]["founding_pf"]
    print("pf policy:", {k: pol[k] for k in (
        "public_finance", "ui_replacement", "ui_months", "assist_share", "assist_asset_test",
        "public_wage_share", "budget_release")})
    for s in SWEEPS:
        print(s, {k: d["policy"][s][k] for k in ("ui_months", "assist_share", "budget_release")})

    print("\n## public finance (pf arms)")
    _table(t, PF, [
        ("UI % of GDP", "public_shares.ui_gdp", P),
        ("assistance % of GDP", "public_shares.assistance_gdp", P),
        ("public wages % of GDP", "public_shares.public_wages_gdp", P),
        ("purchases % of GDP", "public_shares.purchases_gdp", P),
        ("purchases refunded % of paid", "public_shares.purchases_refund_share", P),
        ("public employment % of jobs", "public_shares.public_employment_share", P),
        ("replacement gross %", "public_shares.replacement_gross", P),
        ("replacement net %", "public_shares.replacement_net", P),
        ("shortfall months", "public_shares.shortfall_months", 1),
        ("shortfall share %", "public_shares.shortfall_share", P),
        ("treasury ÷ budget (months)", "public_shares.treasury_over_budget", 1),
        ("treasury % of money", "public_shares.treasury_share_of_money", P),
        ("treasury % of money, max", "public_shares.treasury_share_of_money_max", P),
        ("public vacancies a month", "public_shares.public_vacancies", 1),
        ("public hires a month", "public_shares.public_hires", 1),
        ("narrative S_n", "public_shares.narrative_saving", 1),
        ("narrative public net", "public_shares.narrative_public_net", 1),
        ("UI per recipient, net", "welfare_vs_wage.ui_per_recipient", 1),
        ("UI per recipient, gross", "welfare_vs_wage.ui_per_recipient_gross", 1),
        ("assistance per recipient", "welfare_vs_wage.assistance_per_recipient", 1),
        ("net mean posted wage", "welfare_vs_wage.mean_net_wage", 1),
        ("UI ÷ net wage", "welfare_vs_wage.ui_ratio", 1),
        ("assistance ÷ net wage", "welfare_vs_wage.assistance_ratio", 1),
        ("welfare per recipient (mixed)", "welfare_vs_wage.welfare_per_recipient", 1),
        ("government spending (pool)", "pool.government_spending", 1),
    ])
    print("\npooled welfare per recipient ÷ net wage (plan B's b):")
    _table(t, MAIN, [("welfare ÷ net wage", "welfare_vs_wage.ratio", 1),
                     ("welfare per recipient", "welfare_vs_wage.welfare_per_recipient", 1),
                     ("net mean posted wage", "welfare_vs_wage.mean_net_wage", 1)])
    # government consumption = public wages + purchases, % of GDP (computed per seed)
    for a in PF:
        g = [x + y for x, y in zip(t.vals(a, "public_shares.public_wages_gdp"),
                                   t.vals(a, "public_shares.purchases_gdp"))]
        b = [x + y for x, y in zip(t.vals(a, "public_shares.ui_gdp"),
                                   t.vals(a, "public_shares.assistance_gdp"))]
        print(f"{a} public wages + purchases % of GDP (computed): {_ms(g, P)}; "
              f"UI + assistance % of GDP: {_ms(b, P)}")
    for a in PF:
        ps = "public_shares."
        print(f"{a} per seed: public share % {t.per_seed(a, ps + 'public_employment_share', P)}"
              f"; UI % GDP {t.per_seed(a, ps + 'ui_gdp', P)}"
              f"; treasury % money {t.per_seed(a, ps + 'treasury_share_of_money', P)}"
              f"; shortfall months {t.per_seed(a, ps + 'shortfall_months')}")

    print("\n## survival and the plan B measures, pooled against pf")
    items = [
        ("survival 12 m, all firms %", "survival_12m", P),
        ("survival 60 m, all firms %", "survival_60m", P),
        ("survival 120 m, all firms %", "survival_120m", P),
        ("employer firms 12 m %", "survival_employer_firms_12m", P),
        ("employer firms 60 m %", "survival_employer_firms_60m", P),
        ("employer firms 120 m %", "survival_employer_firms_120m", P),
        ("median life, months", "median_life", 1),
        ("hazard 0–12 m %/month", "hazard_age.0_12", P),
        ("hazard 12–24 m (age 1) %/month", "hazard_age.12_24", P),
        ("hazard 24–60 m %/month", "hazard_age.24_60", P),
        ("hazard 60–120 m %/month", "hazard_age.60_120", P),
        ("hazard 120–240 m %/month", "hazard_age.120_240", P),
        ("hazard, 0 employees %/month", "hazard_size_b.0", P),
        ("hazard, 1–4 employees %/month", "hazard_size_b.1_4", P),
        ("hazard, 5+ employees %/month", "hazard_size_b.5_plus", P),
        ("exit rate %/month", "exit_rate", P),
        ("entry rate %/month", "entry_rate", P),
        ("entrants a run", "entrants", 1),
        ("employer firms a run", "employer_firms", 1),
        ("firm heads % of agents", "heads_share", P),
        ("solo share of firms %", "solo_share", P),
        ("labour-force u %", "labour_force_u", P),
        ("searching unemployment % of agents", "searching_unemployment", P),
        ("workers % of agents", "worker_share", P),
        ("solvent share of exits %", "exit_shares.solvent", P),
        ("outside_option share %", "exit_shares.outside_option", P),
        ("occupational foundings a month", "occupational_foundings.per_month", 1),
        ("owner sacrifice median", "owner_sacrifice.median", 1),
        ("mean price", "mean_price", 1),
        ("policy rate %/yr", "policy_rate", P),
        ("bank failures a run", "bank_failures", 1),
        ("size 0–12 m (staff)", "size_age.0_12", 1),
        ("size 24–60 m", "size_age.24_60", 1),
    ]
    for a in MAIN:
        print(f"\n### {a}")
        _table(t, (a, f"{a}_pf"), items)
        _steps_table(t, [(f"{a}_pf", a)], items)

    print("\n## heads ÷ (heads + workers) %, computed per seed")
    for a in MAIN + PF:
        h, w = t.vals(a, "heads_share"), t.vals(a, "worker_share")
        print(f"{a}: " + _ms([x / (x + y) for x, y in zip(h, w)], P))
    print("\n## employer firms ÷ entrants %, computed per seed")
    for a in ("founding", "founding_pf"):
        e, n = t.vals(a, "employer_firms"), t.vals(a, "entrants")
        print(f"{a}: " + _ms([x / y for x, y in zip(e, n)], P))
    print("\n## founding_pf hazard 12–24 ÷ 2.03%, computed per seed")
    for a in ("founding", "founding_pf", "learning_pf", "customers_pf"):
        print(f"{a}: " + _ms([x / 0.0203 for x in t.vals(a, "hazard_age.12_24")
                              if x is not None and math.isfinite(x)]))
    print("\n## per-seed values")
    for a, f, sc in [("founding_pf", "survival_employer_firms_12m", P),
                     ("founding_pf", "survival_employer_firms_60m", P),
                     ("founding_pf", "survival_employer_firms_120m", P),
                     ("founding_pf", "policy_rate", P), ("founding_pf", "mean_price", 1),
                     ("founding_pf", "heads_share", P), ("founding_pf", "labour_force_u", P),
                     ("founding", "policy_rate", P)]:
        print(f"{a} {f}: {t.per_seed(a, f, sc)}")
    for a in MAIN + PF + SWEEPS:
        print(f"{a} bank_failures: {t.per_seed(a, 'bank_failures')}")

    _bank_failure_restatement(t, oc_path)

    print("\n## the profit pool")
    pool = [("profit", "pool.profit", 1), ("owner spending", "pool.owner_spending", 1),
            ("investment", "pool.investment", 1),
            ("government spending", "pool.government_spending", 1),
            ("non-owner net saving", "pool.nonowner_net_saving", 1),
            ("non-capitalist revenue", "pool.noncapitalist_revenue", 1),
            ("capitalist revenue", "pool.capitalist_revenue", 1),
            ("margin %", "pool.margin", P), ("wage-bill share %", "wage_bill_share", P)]
    _table(t, MAIN, pool)
    _table(t, PF, pool)
    _steps_table(t, [(f"{a}_pf", a) for a in MAIN], pool)
    for a in PF:
        g, r = t.vals(a, "pool.government_spending"), t.vals(a, "pool.capitalist_revenue")
        print(f"{a} government spending ÷ capitalist revenue % (computed): "
              + _ms([x / y for x, y in zip(g, r)], P))

    print("\n## sweeps (against founding_pf)")
    sw = [("employer firms 12 m %", "survival_employer_firms_12m", P),
          ("employer firms 60 m %", "survival_employer_firms_60m", P),
          ("survival 12 m %", "survival_12m", P), ("hazard age 1 %", "hazard_age.12_24", P),
          ("exit rate %", "exit_rate", P), ("heads %", "heads_share", P),
          ("solo %", "solo_share", P), ("labour-force u %", "labour_force_u", P),
          ("UI % GDP", "public_shares.ui_gdp", P),
          ("assistance % GDP", "public_shares.assistance_gdp", P),
          ("public share %", "public_shares.public_employment_share", P),
          ("purchases % GDP", "public_shares.purchases_gdp", P),
          ("treasury % money", "public_shares.treasury_share_of_money", P),
          ("treasury % money max", "public_shares.treasury_share_of_money_max", P),
          ("treasury ÷ budget", "public_shares.treasury_over_budget", 1),
          ("shortfall months", "public_shares.shortfall_months", 1)]
    _table(t, ("founding_pf",) + SWEEPS, sw)
    _steps_table(t, [(s, "founding_pf") for s in SWEEPS], sw)

    print("\n## targets")
    for tg in d["targets"]:
        print("-", tg["check"], "|", tg["target"], "|", tg["source"])


if __name__ == "__main__":
    main()
