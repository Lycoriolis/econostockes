"""Number trace for docs/results/12-survival-b.md: recomputes every number the document quotes
from `results/survival_b.json` (written by `uv run python -m experiments.money.survival_b --workers 8
--out results`). Nothing here runs the model.

"a ± b" is the mean and sample sd (ddof 1) over the seeds where the field is finite; "(n = k)"
is added when k < 5. Steps are seed-paired (arm − baseline per seed, then mean ± sd): the JSON's
`steps` for an arm and its baseline, or computed here from `rows` for other pairs. Shares,
rates, survival and hazards are printed in percent (field × 100).

Usage: uv run python -m experiments.money.trace_survival_b [path/to/survival_b.json]
"""

import json
import math
import statistics
import sys

MAIN = ("books", "books_owner", "types", "types_flat", "learning", "learning_no_owner",
        "customers", "founding")


def _flat(row: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in row.items():
        if isinstance(v, dict):
            out |= _flat(v, f"{prefix}{k}.")
        else:
            out[f"{prefix}{k}"] = v
    return out


def _num(x: float, sig: int) -> str:
    if x == 0:
        return "0"
    digits = sig - 1 - math.floor(math.log10(abs(x)))
    if digits <= 0 or abs(x) >= 1000:
        return f"{round(x):,}"
    return f"{x:.{digits}f}"


def _ms(values: list[float], scale: float = 1.0) -> str:
    v = [x * scale for x in values if x is not None and math.isfinite(x)]
    if not v:
        return "–"
    m = statistics.fmean(v)
    if len(v) < 2:
        return f"{_num(m, 3)} ± – (n = {len(v)})"
    sd = statistics.stdev(v)
    sds = f"{round(sd):,}" if abs(m) >= 1000 and sd >= 1 else _num(sd, 2)
    tail = f" (n = {len(v)})" if len(v) < 5 else ""
    return f"{_num(m, 3)} ± {sds}{tail}"


class Trace:
    def __init__(self, path: str):
        self.d = json.load(open(path))
        self.rows = {a: [_flat(r) for r in rs] for a, rs in self.d["rows"].items()}

    def vals(self, arm: str, field: str) -> list:
        return [r.get(field) for r in self.rows[arm]]

    def s(self, arm: str, field: str, scale: float = 1.0) -> str:
        """Mean ± sd of `field` in `arm` (recomputed from rows; equals `summary`)."""
        return _ms(self.vals(arm, field), scale)

    def pair(self, arm: str, base: str, field: str, scale: float = 1.0) -> str:
        """Seed-paired arm − base (equals `steps` when base is the arm's baseline)."""
        a, b = self.vals(arm, field), self.vals(base, field)
        return _ms([x - y for x, y in zip(a, b) if x is not None and y is not None
                    and math.isfinite(x) and math.isfinite(y)], scale)

    def ratio(self, arm: str, num: str, den: str) -> str:
        a, b = self.vals(arm, num), self.vals(arm, den)
        return _ms([x / y for x, y in zip(a, b) if x is not None and y and math.isfinite(x)])

    def per_seed(self, arm: str, field: str, scale: float = 1.0) -> str:
        return ", ".join(_num(x * scale, 3) for x in self.vals(arm, field))

    def mean(self, arm: str, field: str) -> float:
        return statistics.fmean(x for x in self.vals(arm, field) if x is not None)

    def check_summary(self) -> None:
        """Every recomputed mean equals the JSON's `summary` and every step its `steps`."""
        for arm, rows in self.rows.items():
            for k, m in self.d["summary"][arm].items():
                if m.get("mean") is None:
                    continue
                v = [r[k] for r in rows if r.get(k) is not None and math.isfinite(r[k])]
                assert math.isclose(statistics.fmean(v), m["mean"], rel_tol=1e-9,
                                    abs_tol=1e-12), (arm, k)
        for arm, st in self.d["steps"].items():
            base = st["baseline"]
            for k, m in st["fields"].items():
                if m.get("mean") is None:
                    continue
                a, b = self.vals(arm, k), self.vals(base, k)
                v = [x - y for x, y in zip(a, b) if x is not None and y is not None
                     and math.isfinite(x) and math.isfinite(y)]
                assert math.isclose(statistics.fmean(v), m["mean"], rel_tol=1e-9,
                                    abs_tol=1e-12), (arm, k)


def _table(t: Trace, arms, items, header=None) -> None:
    print("| measure | " + " | ".join(f"`{a}`" for a in arms) + " |")
    print("|---" * (len(arms) + 1) + "|")
    for label, field, scale in items:
        print(f"| {label} | " + " | ".join(t.s(a, field, scale) for a in arms) + " |")


def _steps_table(t: Trace, pairs, items) -> None:
    print("| measure | " + " | ".join(f"`{a}` − `{b}`" for a, b in pairs) + " |")
    print("|---" * (len(pairs) + 1) + "|")
    for label, field, scale in items:
        print(f"| {label} | " + " | ".join(t.pair(a, b, field, scale) for a, b in pairs) + " |")


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "results/survival_b.json"
    t = Trace(path)
    d = t.d
    t.check_summary()
    print("## header")
    print("size", d["size"], "seeds", d["seeds"], "window", d["window"])
    print("runs", len(d["run_seconds"]), "arms", len(d["arms"]), "wall_time_s",
          round(d["wall_time_s"]))
    print("checks", d["checks"])
    print("summary and steps recomputed from rows: equal")

    P = 100
    print("\n## headline (all main arms)")
    _table(t, MAIN, [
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
        ("capitalist firms", "capitalist_firms", 1),
        ("firm heads % of agents", "heads_share", P),
        ("solo share of firms %", "solo_share", P),
        ("dormant share %", "dormant_share", P),
        ("labour-force u %", "labour_force_u", P),
        ("searching unemployment % of agents", "searching_unemployment", P),
        ("unemployment (class) %", "unemployment", P),
        ("workers % of agents", "worker_share", P),
        ("capitalists % of agents", "capitalist_share", P),
        ("size 0–12 m (staff)", "size_age.0_12", 1),
        ("size 12–24 m", "size_age.12_24", 1),
        ("size 24–60 m", "size_age.24_60", 1),
        ("size 60–120 m", "size_age.60_120", 1),
        ("size 120–240 m", "size_age.120_240", 1),
        ("noise ÷ spread", "noise_spread_ratio", 1),
        ("entrant type gap (log θ)", "entrant_type_gap", 1),
        ("solvent share of exits %", "exit_shares.solvent", P),
        ("outside_option share %", "exit_shares.outside_option", P),
        ("solvent_loss share %", "exit_shares.solvent_loss", P),
        ("solvent_dormant share %", "exit_shares.solvent_dormant", P),
        ("distress_wage share %", "exit_shares.distress_wage", P),
        ("distress_loan share %", "exit_shares.distress_loan", P),
        ("wage-bill share %", "wage_bill_share", P),
        ("margin %", "pool.margin", P),
        ("founding stake median (months)", "founding_stake.median", 1),
        ("buffer days employer median", "buffer_days_employer.median", 1),
        ("buffer days employer q25", "buffer_days_employer.q25", 1),
        ("buffer days employer q75", "buffer_days_employer.q75", 1),
        ("buffer days solo median", "buffer_days_solo.median", 1),
        ("buffer days (plan A) median", "buffer_days.median", 1),
        ("draws per firm-month", "draws.per_firm_month", 1),
        ("injections per firm-month", "injections.per_firm_month", 1),
        ("no-change stayers %", "wage_changes.no_change", P),
        ("cut stayers %", "wage_changes.cut", P),
        ("Phillips corr", "phillips_beveridge.corr", 1),
        ("Phillips slope", "phillips_beveridge.slope", 1),
        ("Beveridge corr", "phillips_beveridge.beveridge_corr", 1),
        ("job-to-job %", "job_to_job_rate", P),
        ("vacancies a month", "vacancies_month", 1),
        ("mean price", "mean_price", 1),
        ("price drift", "price_drift", 1),
        ("policy rate %/yr", "policy_rate", P),
        ("Taylor gap pts", "taylor_gap", P),
        ("bank failures a run", "bank_failures", 1),
        ("occupational foundings a month", "occupational_foundings.per_month", 1),
        ("foundings by employed a run", "foundings_by_status.employed", 1),
        ("foundings by unemployed a run", "foundings_by_status.unemployed", 1),
        ("foundings by owners a run", "foundings_by_status.owner", 1),
        ("owner sacrifice median", "owner_sacrifice.median", 1),
        ("owner sacrifice q25", "owner_sacrifice.q25", 1),
        ("owner sacrifice q75", "owner_sacrifice.q75", 1),
        ("welfare per recipient", "welfare_vs_wage.welfare_per_recipient", 1),
        ("net mean posted wage", "welfare_vs_wage.mean_net_wage", 1),
        ("welfare ÷ net wage", "welfare_vs_wage.ratio", 1),
        ("pool: profit", "pool.profit", 1),
        ("pool: owner spending", "pool.owner_spending", 1),
        ("pool: investment", "pool.investment", 1),
        ("pool: non-owner net saving", "pool.nonowner_net_saving", 1),
        ("pool: non-capitalist revenue", "pool.noncapitalist_revenue", 1),
        ("pool: capitalist revenue", "pool.capitalist_revenue", 1),
    ])
    print("\nbooks plan-A employer reading (first dormant month): 12 m",
          t.s("books", "survival_employer_12m", P), "| 60 m",
          t.s("books", "survival_employer_60m", P), "| 120 m",
          t.s("books", "survival_employer_120m", P))

    print("\n## chain steps (JSON steps)")
    chain = [("books_owner", "books"), ("types", "books_owner"), ("types_flat", "types"),
             ("learning", "types"), ("learning_no_owner", "learning"),
             ("customers", "learning"), ("founding", "customers")]
    _steps_table(t, chain, [
        ("survival 12 m %", "survival_12m", P),
        ("survival 60 m %", "survival_60m", P),
        ("employer firms 12 m %", "survival_employer_firms_12m", P),
        ("employer firms 60 m %", "survival_employer_firms_60m", P),
        ("hazard 0–12 m %", "hazard_age.0_12", P),
        ("hazard age 1 %", "hazard_age.12_24", P),
        ("exit rate %", "exit_rate", P),
        ("heads % of agents", "heads_share", P),
        ("solo share %", "solo_share", P),
        ("labour-force u %", "labour_force_u", P),
        ("searching u %", "searching_unemployment", P),
        ("entrant type gap", "entrant_type_gap", 1),
        ("noise ÷ spread", "noise_spread_ratio", 1),
        ("size 0–12 m", "size_age.0_12", 1),
        ("size 24–60 m", "size_age.24_60", 1),
        ("solvent share %", "exit_shares.solvent", P),
        ("wage-bill share %", "wage_bill_share", P),
        ("margin %", "pool.margin", P),
        ("profit", "pool.profit", 1),
        ("owner spending", "pool.owner_spending", 1),
        ("investment", "pool.investment", 1),
        ("non-owner net saving", "pool.nonowner_net_saving", 1),
        ("capitalist revenue", "pool.capitalist_revenue", 1),
        ("mean price", "mean_price", 1),
        ("policy rate %", "policy_rate", P),
        ("welfare ÷ net wage", "welfare_vs_wage.ratio", 1),
    ])

    print("\n## other paired differences (computed from rows)")
    for a, b, f, sc in [
        ("founding", "books", "survival_12m", P),
        ("founding", "books", "survival_employer_firms_12m", P),
        ("founding", "books", "hazard_age.12_24", P),
        ("founding", "books", "exit_rate", P),
        ("founding", "books", "heads_share", P),
        ("founding", "books", "searching_unemployment", P),
        ("founding", "books", "labour_force_u", P),
        ("founding", "learning", "survival_12m", P),
        ("founding", "learning", "heads_share", P),
        ("founding", "learning", "labour_force_u", P),
        ("types_flat", "books_owner", "solo_share", P),
        ("types_flat", "books_owner", "heads_share", P),
        ("learning", "books", "hazard_age.12_24", P),
        ("learning", "books", "exit_rate", P),
        ("books_owner", "books", "bank_failures", 1),
    ]:
        print(f"{a} − {b} {f}: {t.pair(a, b, f, sc)}")

    print("\n## per-seed values")
    for a, f, sc in [("founding", "policy_rate", P), ("founding", "mean_price", 1),
                     ("founding", "price_drift", 1), ("founding", "heads_share", P),
                     ("founding", "survival_12m", P),
                     ("founding", "survival_employer_firms_12m", P),
                     ("customers", "policy_rate", P), ("books_owner", "bank_failures", 1),
                     ("types_flat", "bank_failures", 1), ("types", "bank_failures", 1),
                     ("books", "bank_failures", 1), ("founding", "bank_failures", 1)]:
        print(f"{a} {f}: {t.per_seed(a, f, sc)}")

    print("\n## computed per seed")
    for a in MAIN:
        print(f"{a} size 24–60 ÷ 0–12: {t.ratio(a, 'size_age.24_60', 'size_age.0_12')}"
              f"; 12–24 ÷ 0–12: {t.ratio(a, 'size_age.12_24', 'size_age.0_12')}")
    for a in ("learning", "learning_no_owner", "customers", "founding"):
        print(f"{a} hazard 0–12 ÷ hazard 12–24: "
              f"{t.ratio(a, 'hazard_age.0_12', 'hazard_age.12_24')}")
    for a in ("learning", "customers", "founding"):
        print(f"{a} hazard 12–24 ÷ 2.03%: "
              + _ms([x / 0.0203 for x in t.vals(a, 'hazard_age.12_24')]))
    # foundings by status: share employed
    for a in MAIN:
        e, u = t.vals(a, "foundings_by_status.employed"), t.vals(a, "foundings_by_status.unemployed")
        print(f"{a} employed share of foundings %: " + _ms([x / (x + y) for x, y in zip(e, u)], P))
    # employer firms over entrants
    for a in MAIN:
        e, n = t.vals(a, "employer_firms"), t.vals(a, "entrants")
        print(f"{a} employer firms ÷ entrants %: " + _ms([x / y for x, y in zip(e, n)], P))
    # firm heads over heads + workers (the self-employed share of the employed)
    for a in MAIN:
        h, w = t.vals(a, "heads_share"), t.vals(a, "worker_share")
        print(f"{a} heads ÷ (heads + workers) %: " + _ms([x / (x + y) for x, y in zip(h, w)], P))
    # entrant firm-months share lower bound: entrants / (capitalist firms x window months)
    months = d["window"][1] - d["window"][0]
    for a in MAIN:
        e, n = t.vals(a, "entrants"), t.vals(a, "capitalist_firms")
        print(f"{a} entrants ÷ firm-months %: " + _ms([x / (y * months) for x, y in zip(e, n)], P))
        g = t.vals(a, "entrant_type_gap")
        if all(x is not None and math.isfinite(x) for x in g):
            print(f"{a} young − old log θ, bound gap ÷ (1 − entrants ÷ firm-months): "
                  + _ms([x / (1 - y / (z * months)) for x, y, z in zip(g, e, n)]))
    # exits by staff the month before and by age (means over seeds)
    for a in ("books_owner", "types", "learning", "learning_no_owner", "customers", "founding"):
        cause = "outside_option" if a in ("learning", "learning_no_owner", "customers",
                                          "founding") else "solvent_loss"
        sizes = ", ".join(f"{b}: {t.s(a, f'exits_size.{cause}.{b}')}"
                          for b in ("0", "1", "2_4", "5_plus"))
        ages = ", ".join(f"{b}: {t.s(a, f'exits_age.{cause}.{b}')}"
                         for b in ("0_12", "12_24", "24_60", "60_120", "120_240"))
        tot = t.s(a, f"exits.{cause}")
        print(f"{a} {cause} exits a run {tot}; by staff {sizes}; by age {ages}")
    for a in ("books_owner", "types", "types_flat"):
        print(f"{a} exits a run: " + ", ".join(
            f"{c}: {t.s(a, f'exits.{c}')}" for c in
            ("distress_wage", "distress_loan", "solvent_loss")))
    # welfare's part of a jobless agent's outside income, from window means (approximate)
    for a in MAIN:
        out = []
        for w, u, b in zip(t.vals(a, "welfare_vs_wage.mean_net_wage"),
                           t.vals(a, "labour_force_u"),
                           t.vals(a, "welfare_vs_wage.welfare_per_recipient")):
            out.append((u * b / (w * (1 - u) + u * b), (w * (1 - u) + u * b) / w))
        print(f"{a} u·b share of jobless income %: {_ms([x[0] for x in out], P)}; "
              f"jobless income ÷ net wage: {_ms([x[1] for x in out])}")
    # share of agents with h > 1 under the lognormal draw (median 0.35), not measured
    for sd in (0.25, 0.5, 1.0):
        z = math.log(1 / 0.35) / sd
        print(f"P(h > 1) at log sd {sd}: {_num(100 * 0.5 * math.erfc(z / math.sqrt(2)), 2)}%")
    # outside_h sweeps and type sweeps, h_dispersion sweeps
    print("\n## sweeps")
    sweeps = [("types_type_sd_0.15", "types"), ("types_type_sd_0.35", "types"),
              ("types_type_rho_1", "types"), ("types_type_rho_0.99", "types"),
              ("learning_outside_h_0.2", "learning"), ("learning_outside_h_0.5", "learning"),
              ("founding_h_dispersion_0.25", "founding"), ("founding_h_dispersion_1", "founding")]
    items = [("survival 12 m %", "survival_12m", P),
             ("employer firms 12 m %", "survival_employer_firms_12m", P),
             ("hazard age 1 %", "hazard_age.12_24", P), ("exit rate %", "exit_rate", P),
             ("heads %", "heads_share", P), ("solo %", "solo_share", P),
             ("labour-force u %", "labour_force_u", P),
             ("noise ÷ spread", "noise_spread_ratio", 1),
             ("entrant type gap", "entrant_type_gap", 1),
             ("occupational foundings a month", "occupational_foundings.per_month", 1)]
    for a, b in sweeps:
        print(f"{a}: " + "; ".join(f"{lab} {t.s(a, f, sc)} (step {t.pair(a, b, f, sc)})"
                                    for lab, f, sc in items))
    print("\n## targets")
    for tg in d["targets"]:
        print("-", tg["check"], "|", tg["target"], "|", tg["source"])


if __name__ == "__main__":
    main()
