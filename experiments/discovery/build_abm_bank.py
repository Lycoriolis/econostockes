"""Task 8: the agent-model (M4) prior-predictive bank (design §6 Stage 4; ruling R44).

    uv run python -m experiments.discovery.build_abm_bank --pilot --workers 4
    uv run python -m experiments.discovery.build_abm_bank --n-runs 300 --workers 4
    uv run python -m experiments.discovery.build_abm_bank --quick --out /tmp/bank

Logic and every declaration in econostockes.discovery.abm_bank. The pilot writes
results/discovery/abm_bank_pilot.json; the full run writes results/discovery/abm_bank.npz and
abm_bank_meta.json (under the repository root); --quick (2 rows, short horizon; tests) writes to
--out only. The full run exits non-zero when the bank is stopped (meta "status").
"""

import argparse
import os
import pathlib
import sys

# One BLAS thread per process: the runs are parallel across processes.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np  # noqa: E402

from econostockes.discovery import abm_bank  # noqa: E402
from econostockes.discovery.stage0_config import ROOT, jsonable, write_json  # noqa: E402

from experiments.common import log, run_pool  # noqa: E402

RESULTS = ROOT / "results" / "discovery"


def write_bank(out: pathlib.Path, arrays: dict, meta: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / "abm_bank.npz", **arrays)
    bad: list = []
    write_json(out / "abm_bank_meta.json", jsonable(meta, bad))
    if bad:
        raise ValueError(f"non-finite values in the meta: {bad}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pilot", action="store_true", help="time the pilot rows, check burn-in")
    parser.add_argument("--quick", action="store_true", help="2 rows, short horizon (tests)")
    parser.add_argument("--n-runs", type=int, default=abm_bank.N_BANK)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=pathlib.Path, default=None)
    args = parser.parse_args()
    if args.pilot:
        result = abm_bank.run_pilot(workers=args.workers, pool=run_pool)
        write_json((args.out or RESULTS) / "abm_bank_pilot.json", jsonable(result))
        log(f"pilot: {result['wall_seconds_per_run']:.1f} s per run (wall, {args.workers} "
            f"workers); size rule {result['size_rule']}; burn-in settled: "
            f"{result['burn_in_settled']}")
        return
    if args.quick and args.out is None:
        parser.error("--quick writes only to an explicit --out (never results/discovery)")
    n = abm_bank.QUICK["n_rows"] if args.quick else args.n_runs
    arrays, meta = abm_bank.build_bank(n, workers=args.workers, quick=args.quick, pool=run_pool)
    write_bank(args.out or RESULTS, arrays, meta)
    log(f"bank: {meta['status']}; {meta['n_rows']} of {meta['n_rows_attempted']} rows kept, "
        f"{meta['n_failed']} failed; {meta['runtime_seconds']:.0f} s")
    if meta["status"] != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
