"""Stage 19 fit on fit companies 2012-2022 -> results/companies/fit.json (plan Task 7).

Run alone after frozen_rules.json is committed:
    uv run python -m experiments.companies.run_fit

No holdout row is loaded (allow_holdout=False). --stand-in runs on a synthetic panel for smoke
testing and must write elsewhere (--out).
"""
from __future__ import annotations

import argparse
import pathlib
import time

from econostockes.companies.calibrate import load_frozen, stand_in_panel
from econostockes.companies.panel import load_company_panel
from econostockes.companies.run_fit import run_fit, write_fit
from econostockes.companies.sec_download import ROOT
from econostockes.discovery.holdout import sha256_file

RAW = ROOT / "data" / "raw" / "sec"
FACTS = ROOT / "data" / "interim" / "sec" / "facts.npz"
FROZEN = ROOT / "results" / "companies" / "frozen_rules.json"
OUT = ROOT / "results" / "companies" / "fit.json"
STAND_IN = dict(n_companies=150, seed=19_006)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--frozen", type=pathlib.Path, default=FROZEN)
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    ap.add_argument("--draws", type=int, default=None, help="override permutation draws")
    ap.add_argument("--stand-in", action="store_true", help="synthetic panel, no real data")
    args = ap.parse_args(argv)
    out = args.out.resolve()
    if args.stand_in and out == OUT.resolve():
        ap.error(f"--stand-in must not write {OUT}; pass --out")

    t0 = time.time()
    frozen = load_frozen(args.frozen)
    if args.stand_in:
        panel = stand_in_panel(**STAND_IN)
        inputs = {"stand_in": dict(STAND_IN), "frozen": str(args.frozen)}
    else:
        sub = RAW / "submissions.zip"
        panel = load_company_panel(FACTS, sub, allow_holdout=False)
        inputs = {
            "frozen": {"path": str(args.frozen), "checksum": frozen["checksum"]},
            "facts.npz": {"path": str(FACTS), "sha256": sha256_file(FACTS)},
            "submissions.zip": {"path": str(sub), "sha256": sha256_file(sub)},
        }

    fit = run_fit(panel, frozen, draws=args.draws, inputs=inputs)
    write_fit(out, fit)
    t1 = fit["test1"]
    t2 = fit["test2"]
    print(f"[{time.time() - t0:.1f}s] wrote {out}: n={fit['common_sample']['rows']}, "
          f"c={t1['estimate']:.5f} (se={t1['se']:.5f}, p_gt={t1['p_value']:.4g}), "
          f"perm p_gt={t2['p_greater']:.4g}, last_kept={fit['ladder']['last_kept']}",
          flush=True)


if __name__ == "__main__":
    main()
