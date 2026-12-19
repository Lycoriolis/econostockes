"""Stage 19 single-shot holdout CLI -> results/companies/holdout.json (plan Task 8).

Runs ONCE on explicit owner confirmation:
    uv run python -m experiments.companies.run_holdout --confirm-frozen
"""
from __future__ import annotations

import argparse
import pathlib
import time

from econostockes.companies.holdout import run_single_shot
from econostockes.companies.panel import load_company_panel
from econostockes.companies.sec_download import ROOT

RAW = ROOT / "data" / "raw" / "sec"
FACTS = ROOT / "data" / "interim" / "sec" / "facts.npz"
FROZEN = ROOT / "results" / "companies" / "frozen_rules.json"
FIT = ROOT / "results" / "companies" / "fit.json"
OUT = ROOT / "results" / "companies" / "holdout.json"
LOG = ROOT / "results" / "companies" / "holdout_attempts.jsonl"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--confirm-frozen", action="store_true",
                    help="confirm rules and fit are frozen and execute the single-shot holdout")
    args = ap.parse_args(argv)
    t0 = time.time()
    res = run_single_shot(
        frozen_path=FROZEN,
        fit_path=FIT,
        out_path=OUT,
        log_path=LOG,
        facts_path=FACTS,
        confirm_frozen=args.confirm_frozen,
        loader=lambda: load_company_panel(FACTS, RAW / "submissions.zip", allow_holdout=True),
        require_clean=True,
    )
    v = res["verdict"]
    print(f"[{time.time() - t0:.1f}s] wrote {OUT}: verdict={v['verdict']!r} "
          f"(if_testable={v['verdict_if_testable']!r}), "
          f"best A={res['best_model_A']}, best B={res['best_model_B']}", flush=True)


if __name__ == "__main__":
    main()
