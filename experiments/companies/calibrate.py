"""Stage 19 calibration -> results/companies/frozen_rules.json (plan Task 6, spec 6 and 7.1).

Full run, once, alone, in the background, after build_panel and data_counts:
    uv run python -m experiments.companies.calibrate > results/companies/calibrate.log 2>&1

--quick (5 worlds per block, a small grid) and --stand-in (a synthetic panel in place of the
real one) are smoke runs; they must write elsewhere (--out). The frozen file is written once:
the run refuses to replace an existing one.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import time

from econostockes.companies.calibrate import calibrate, stand_in_panel, write_frozen
from econostockes.companies.panel import load_company_panel
from econostockes.companies.sec_download import ROOT

RAW = ROOT / "data" / "raw" / "sec"
FACTS = ROOT / "data" / "interim" / "sec" / "facts.npz"
DATA_COUNTS = ROOT / "results" / "companies" / "data_counts.json"
OUT = ROOT / "results" / "companies" / "frozen_rules.json"
STAND_IN = dict(n_companies=150, seed=19_006)


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def real_inputs() -> dict:
    files = {"facts.npz": FACTS, "submissions.zip": RAW / "submissions.zip",
             "data_counts.json": DATA_COUNTS}
    missing = [str(p) for p in files.values() if not p.exists()]
    if missing:
        raise SystemExit(f"missing inputs {missing}: run download_sec, build_panel and "
                         "data_counts first")
    counts = json.loads(DATA_COUNTS.read_text())
    return {name: {"path": str(p.relative_to(ROOT)), "sha256": sha256(p)}
            for name, p in files.items()} | {
        "data_counts_git_sha": counts.get("git_sha"),
        "data_counts_design_version": counts.get("design_version")}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quick", action="store_true", help="5 worlds per block, a small grid")
    ap.add_argument("--stand-in", action="store_true", help="a synthetic panel, no real data")
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    args = ap.parse_args(argv)
    out = args.out.resolve()
    if (args.quick or args.stand_in) and out == OUT.resolve():
        ap.error(f"--quick and --stand-in runs must not write {OUT}; give --out")
    if out == OUT.resolve() and out.exists():
        ap.error(f"{OUT} exists: the rules are frozen once; refusing to replace it")
    t0 = time.time()

    def say(msg: str) -> None:
        print(f"[{time.time() - t0:7.1f}s] {msg}", flush=True)

    if args.stand_in:
        panel, inputs = stand_in_panel(**STAND_IN), {"stand_in": dict(STAND_IN)}
    else:
        inputs = real_inputs()
        panel = load_company_panel(FACTS, RAW / "submissions.zip", allow_holdout=False)
    body = calibrate(panel, quick=args.quick, stand_in=args.stand_in, inputs=inputs,
                     progress=say)
    cfg = write_frozen(out, body)
    vr = cfg["verdict_rules"]
    say(f"wrote {out}: c_min {cfg['c_min']:.4g}, power at c_min {vr['power_at_c_min']:.3f} "
        f"(testable: {vr['testable']}), checksum {cfg['checksum']}")


if __name__ == "__main__":
    main()
