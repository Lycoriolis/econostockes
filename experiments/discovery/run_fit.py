"""Task 7: real-data role discovery on the fit window 1953Q3-2014Q4 (design §6 Stages 1-3).

    uv run python -m experiments.discovery.run_fit --pilot --workers 4
    uv run python -m experiments.discovery.run_fit --workers 4
    uv run python -m experiments.discovery.run_fit --quick --out /tmp/fit
    uv run python -m experiments.discovery.run_fit --revise FIRST_RUN.json --workers 4

Logic in econostockes.discovery.run_fit (pre-registration: fit_design). The full run writes
results/discovery/fit_roles.json, the pilot results/discovery/fit_pilot.json (under the
repository root); --quick (tests: tiny counts) writes to --out only. The frozen Stage 0 config
is refused on a checksum mismatch. --revise (fix round 1, fit_design.FIX_ROUND_1) reruns
test 3 with the matched VARX on top of the first run's fit_roles.json (given as a file, e.g.
from `git show 3fb9561:results/discovery/fit_roles.json`) and writes the revised fit_roles.json.
"""

import argparse
import os
import pathlib

# One BLAS / rayon thread per process: the units run in parallel across processes.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

from econostockes.discovery.fit_pilot import run_pilot  # noqa: E402
from econostockes.discovery.fit_revise import revise  # noqa: E402
from econostockes.discovery.run_fit import run_fit  # noqa: E402
from econostockes.discovery.stage0_config import ROOT, jsonable, write_json  # noqa: E402

from experiments.common import log  # noqa: E402

RESULTS = ROOT / "results" / "discovery"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true", help="tiny counts (tests)")
    parser.add_argument("--pilot", action="store_true", help="time one unit of each heavy step")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=pathlib.Path, default=None)
    parser.add_argument("--config", type=pathlib.Path, default=None,
                        help="frozen config to verify and use (default: the committed one)")
    parser.add_argument("--revise", type=pathlib.Path, default=None,
                        help="the first run's fit_roles.json: fix round 1 on top of it")
    args = parser.parse_args()
    if args.revise is not None:
        revise(workers=args.workers, out_dir=args.out or RESULTS, log=log, first_run=args.revise)
        return
    if args.pilot:
        out = args.out or RESULTS
        write_json(out / "fit_pilot.json", jsonable(run_pilot(workers=args.workers, log=log)))
        return
    if args.quick and args.out is None:
        parser.error("--quick writes only to an explicit --out (never results/discovery)")
    run_fit(quick=args.quick, workers=args.workers, out_dir=args.out or RESULTS, log=log,
            config_path=args.config)


if __name__ == "__main__":
    main()
