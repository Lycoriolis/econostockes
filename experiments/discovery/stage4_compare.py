"""Task 9: Stage 0b, then the Stage 4 whole-model comparison on the fit window (design §6 Stage 4).

    uv run python -m experiments.discovery.stage4_compare --pilot --workers 4
    uv run python -m experiments.discovery.stage4_compare --stage0b --workers 4
    uv run python -m experiments.discovery.stage4_compare --stage0b --enlarged --workers 4
    uv run python -m experiments.discovery.stage4_compare --compare
    uv run python -m experiments.discovery.stage4_compare --quick --out /tmp/stage4

Logic in econostockes.discovery.stage4 (declarations: stage4_design). --stage0b runs Stage 0b on
synthetic worlds and the banks only and writes the filled section into
results/discovery/frozen_config.json (its Stage 0a part byte for byte unchanged), or, when a bank
is not adequate, writes the first run to results/discovery/stage4_stage0b_run1.json and stops
for the declared enlargement (--stage0b --enlarged after the 500-row M4 bank is built).
--compare reads the filled config and writes stage4_abc_fit.json and stage4_checkpoint.json.
--quick (tests) runs both steps on tiny settings on a copy of the config, into --out only.
"""

import argparse
import json
import os
import pathlib
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot", action="store_true", help="time and extrapolate")
    mode.add_argument("--stage0b", action="store_true", help="Stage 0b (synthetic + banks)")
    mode.add_argument("--compare", action="store_true", help="the real fit-window comparison")
    mode.add_argument("--quick", action="store_true", help="both steps, tiny settings (tests)")
    parser.add_argument("--enlarged", action="store_true", help="Stage 0b rerun, 500-row banks")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=pathlib.Path, default=None)
    args = parser.parse_args()
    if args.quick and args.out is None:
        parser.error("--quick writes only to an explicit --out (never results/discovery)")
    if args.workers > 1:
        # one BLAS / rayon thread per process: the worlds run in parallel across processes
        for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                    "RAYON_NUM_THREADS"):
            os.environ.setdefault(var, "1")

    from econostockes.discovery import stage4
    from econostockes.discovery import stage4_design as d4
    from econostockes.discovery.stage0_config import ROOT, jsonable, write_json

    from experiments.common import log

    results = ROOT / "results" / "discovery"
    config = results / "frozen_config.json"

    if args.quick:
        out = args.out
        out.mkdir(parents=True, exist_ok=True)
        cfg = stage4.pending_copy(json.loads(config.read_text()))
        quick_config = out / "frozen_config.json"
        write_json(quick_config, cfg)
        ctx = stage4.prepare(config_path=quick_config, status="pending", quick=True)
        built = stage4.build_models(ctx, log=log)
        section = stage4.stage0b_step(ctx, built, workers=args.workers, log=log)
        stage4.write_filled_config(ctx, section, quick_config)
        ctx = stage4.prepare(config_path=quick_config, status="filled", quick=True)
        stage4.save_m3_bank(out / "stage4_m3_bank.npz", built)
        stage4.compare_step(ctx, built, out_dir=out, m3_bank_path=out / "stage4_m3_bank.npz",
                            log=log)
        return

    if args.pilot:
        ctx = stage4.prepare(config_path=config, status="pending", quick=False)
        built = stage4.build_models(ctx, log=log)
        result = stage4.pilot(ctx, built, workers=args.workers, log=log)
        write_json(args.out or ROOT / d4.PILOT, result)
        log(f"pilot: Stage 0b {result['stage0b_extrapolated_hours']:.2f} h, comparison "
            f"{result['compare_extrapolated_hours']:.2f} h ({args.workers} workers)")
        return

    if args.stage0b:
        ctx = stage4.prepare(config_path=config, status="pending", quick=False)
        built = stage4.build_models(ctx, enlarged=args.enlarged, log=log)
        section = stage4.stage0b_step(ctx, built, workers=args.workers, log=log)
        run1 = ROOT / d4.STAGE0B_RUN1
        if args.enlarged:
            section["first_run"] = json.loads(run1.read_text())
        elif not stage4.adequate(section):
            write_json(run1, jsonable(section))
            log(f"bank adequacy: {section['bank_adequacy']}; not adequate -> first run written "
                f"to {run1}; enlarge the banks to 500 rows and rerun with --enlarged")
            sys.exit(3)
        stage4.save_m3_bank(ROOT / d4.M3_BANK_FILE, built)
        stage4.write_filled_config(ctx, section, config)
        log(f"Stage 0b filled; bank adequacy {section['bank_adequacy']}")
        return

    ctx = stage4.prepare(config_path=config, status="filled", quick=False)
    enlarged = "first_run" in ctx.cfg["stage0b"]
    built = stage4.build_models(ctx, enlarged=enlarged, log=log)
    stage4.compare_step(ctx, built, out_dir=results, m3_bank_path=ROOT / d4.M3_BANK_FILE,
                        log=log)


if __name__ == "__main__":
    main()
