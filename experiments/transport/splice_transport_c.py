"""Splice a partial rerun of stage 4c into the full result (doc 16's erratum of 2026-12-11).

The first full run (`results/transport_c.json`, kept as `results/transport_c_first.json`) used
`swing.pattern_classes` before the eigenvector fix: for a repeated eigenvalue it stored one
pattern twice and lost another. Only the experiments that use the patterns were rerun after the
fix (`experiments/transport_c.py --only pilot swing threshold --out results/rerun_4c`): the pilot
(readout (b)), the swing (S1) and the threshold (readout (b), mu_min). Returns and noise do not
call `econostockes.swing`, so their sections are kept from the first run unchanged.

This script writes the new full result: the first run's file with the sections named in
`RERUN` replaced by the rerun's, `verdicts["swing"]` taken from the rerun (read there from its
swing and threshold, as the full run reads it) and `verdicts["returns"]`, `verdicts["noise"]`
kept from the first run. It then checks that every kept section is byte-for-byte the first run's
(as serialised by `transport_c.py`, `json.dumps(..., indent=1)`), and recomputes the three
verdicts from the spliced file with the script's own readers and checks them against the stored
ones. Key order follows the first run's file.

Usage: uv run python -m experiments.transport.splice_transport_c [--first results/transport_c_first.json]
       [--rerun results/rerun_4c/transport_c.json] [--out results/transport_c.json]
"""

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import transport_c as tc  # noqa: E402

RERUN = ("pilot", "swing", "threshold")
KEPT = ("returns", "noise")


def _dump(obj) -> str:
    return json.dumps(obj, indent=1)


def splice(first: dict, rerun: dict) -> dict:
    missing = [e for e in RERUN if e not in rerun]
    if missing:
        raise ValueError(f"the rerun lacks {missing}")
    out: dict = {}
    for key, value in first.items():
        if key in RERUN:
            out[key] = rerun[key]
        elif key == "verdicts":
            out[key] = {name: (rerun["verdicts"][name] if name == "swing" else v)
                        for name, v in value.items()}
        else:
            out[key] = value
    return out


def check(first: dict, spliced: dict) -> list[str]:
    problems = []
    for e in KEPT:
        if _dump(spliced[e]) != _dump(first[e]):
            problems.append(f"section {e} differs from the first run")
    for name in ("returns", "noise"):
        if _dump(spliced["verdicts"][name]) != _dump(first["verdicts"][name]):
            problems.append(f"verdict {name} differs from the first run")
    recomputed = {"swing": tc.read_verdict(spliced["swing"], spliced["threshold"]),
                  "returns": tc.read_returns(spliced["returns"]),
                  "noise": tc.read_noise(spliced["noise"])}
    for name, v in recomputed.items():
        if _dump(json.loads(json.dumps(tc._clean(v, [])))) != _dump(spliced["verdicts"][name]):
            problems.append(f"verdict {name} recomputed differs from the stored one")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--first", type=pathlib.Path,
                        default=pathlib.Path("results/transport_c_first.json"))
    parser.add_argument("--rerun", type=pathlib.Path,
                        default=pathlib.Path("results/rerun_4c/transport_c.json"))
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results/transport_c.json"))
    args = parser.parse_args()
    first = json.loads(args.first.read_text())
    spliced = splice(first, json.loads(args.rerun.read_text()))
    problems = check(first, spliced)
    for p in problems:
        print("PROBLEM:", p)
    if problems:
        sys.exit(1)
    args.out.write_text(_dump(spliced))
    for name, v in spliced["verdicts"].items():
        before = first["verdicts"][name]
        print(f"verdict {name}: {'unchanged' if _dump(v) == _dump(before) else 'changed'}")
    print(f"wrote {args.out}: {', '.join(RERUN)} from {args.rerun}; {', '.join(KEPT)} kept")


if __name__ == "__main__":
    main()
