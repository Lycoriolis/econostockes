"""Task 10: the single-shot holdout 2015Q1-2026Q3 (design §6 Stage 4; ruling R48).

    uv run python -m experiments.discovery.run_holdout --rehearsal
    uv run python -m experiments.discovery.run_holdout --confirm-frozen

Logic in econostockes.discovery.holdout (declarations: holdout_design).
--rehearsal runs the full path on the last 47 fit quarters 2003Q2-2014Q4 (allow_holdout=False,
in-sample) and writes results/discovery/holdout_rehearsal.json.
--confirm-frozen is the real run, once: it verifies every pinned checksum and a clean tree
before any 2015+ quarter is read, scores the holdout, writes
results/discovery/holdout_results.json, re-verifies and records both checks. It refuses when
that file exists (there is no second run).
"""

import argparse
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--rehearsal", action="store_true",
                      help="in-sample rehearsal on 2003Q2-2014Q4 (allow_holdout=False)")
    mode.add_argument("--confirm-frozen", action="store_true",
                      help="the real holdout run (once; every frozen input verified first)")
    args = parser.parse_args(argv)
    if not (args.rehearsal or args.confirm_frozen):
        parser.error("refusing to run: pass --rehearsal, or --confirm-frozen for the single "
                     "real holdout run")

    from econostockes.discovery import holdout

    from experiments.common import log

    out = holdout.run(rehearsal=args.rehearsal, log=log)
    log(f"summary: {out['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
