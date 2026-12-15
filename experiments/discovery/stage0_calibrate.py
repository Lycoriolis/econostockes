"""Stage 0a calibration (design §6 Stage 0; plan Phase 4): writes frozen_config.json.

    uv run python -m experiments.discovery.stage0_calibrate --pilot --workers 4
    uv run python -m experiments.discovery.stage0_calibrate --workers 4
    uv run python -m experiments.discovery.stage0_calibrate --quick --out /tmp/stage0

Logic in econostockes.discovery.stage0 (pre-declared grids and seeds: stage0_design). The
full run writes results/discovery/frozen_config.json and stage0_report.json, the pilot
results/discovery/stage0_pilot.json (all under the repository root); --quick (tests)
writes to --out only. A "no-go" gate stops the run after the real fit-window part unless
--continue-after-no-go is given.
"""

import argparse
import os
import pathlib

# One BLAS / rayon thread per process: the units run in parallel across processes.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

from econostockes.discovery.stage0 import run_stage0  # noqa: E402
from econostockes.discovery.stage0_config import ROOT, jsonable, write_json  # noqa: E402

from experiments.common import log  # noqa: E402

RESULTS = ROOT / "results" / "discovery"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--quick", action="store_true", help="tiny grids (tests)")
    parser.add_argument("--pilot", action="store_true", help="time one unit of each sweep")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=pathlib.Path, default=None)
    parser.add_argument("--continue-after-no-go", action="store_true")
    args = parser.parse_args()
    if args.pilot:
        from econostockes.discovery.stage0_pilot import run_pilot

        out = args.out or RESULTS
        write_json(out / "stage0_pilot.json", jsonable(run_pilot(workers=args.workers, log=log)))
        return
    if args.quick and args.out is None:
        parser.error("--quick writes only to an explicit --out (never results/discovery)")
    run_stage0(quick=args.quick, workers=args.workers, out_dir=args.out or RESULTS, log=log,
               continue_after_no_go=args.continue_after_no_go)


if __name__ == "__main__":
    main()
