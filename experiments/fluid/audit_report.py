"""Summarize post-review physics fixes and controlled ablations for capitalfluid v2.

Reads results/fluid/react/audit_*.json (plus existing economy_*.json and prevention_audit.json
when present) and writes results/fluid/react/audit_summary.json.

Usage: uv run python -m experiments.fluid.audit_report [--dir results/fluid/react]
"""
from __future__ import annotations

import argparse
import glob
import json
import pathlib

import numpy as np

from experiments.fluid.react_report import after_fire, clustering, events, late


def summarize_economy_run(r: dict, rng: np.random.Generator) -> dict:
    fires = events(r["fires"])
    burnt, total_fail = after_fire(r)
    row = {
        "seed": r["seed"],
        "credit": r["credit"],
        "hype": r["hype_per_volume"],
        "eq_lending": r.get("eq_lending", False),
        "money_only_hype": r.get("money_only_hype", False),
        "n": r["n"],
        "size": r.get("size", 0.6),
        "apart": r.get("apart", 1.4),
        "drift": r["drift"],
        "fires": len(fires),
        "share_on_fire": round(late(r, "on_fire") / r["firms"], 4),
        "misplaced": round(late(r, "misplaced"), 4),
        "failures": total_fail,
        "failures_after_fire": burnt,
    }
    if len(fires) >= 10:
        cl = clustering(r, rng)
        chance = float(cl["chance_pairs"].mean())
        row |= {
            "linked_pairs": cl["pairs"],
            "chance_pairs": round(chance, 1),
            "cluster_ratio": round(cl["pairs"] / chance, 2) if chance > 0 else None,
            "p_chance": round((1 + int((cl["chance_pairs"] >= cl["pairs"]).sum())) / 301, 4),
            "largest": int(cl["sizes"].max()),
        }
    return row


def summarize_one(d: pathlib.Path) -> dict:
    path = d / "audit_one.json"
    if not path.exists():
        return {}
    rows = json.loads(path.read_text())
    out = []
    for r in rows:
        k0 = r["calm"] * 10
        out.append({
            "credit": r["credit"],
            "news": r["news"],
            "hype": r["hype_per_volume"],
            "eq_lending": r["eq_lending"],
            "money_only_hype": r["money_only_hype"],
            "fires": len(r["fires"]),
            "max_T": round(max(r["temp"]), 3),
            "M0": round(r["money"][k0], 4),
            "min_M_after": round(min(r["money"][k0:]), 4),
            "end_M": round(r["money"][-1], 4),
            "peak_hype": round(max(r["hype"][k0:]), 4),
        })
    return {"one": out}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--dir", type=pathlib.Path, default=pathlib.Path("results/fluid/react"))
    a = p.parse_args()
    rng = np.random.default_rng(0)
    out = summarize_one(a.dir)

    for key, pattern in (
        ("economy_ablation", "audit_economy_*.json"),
        ("refine_120", "audit_refine_*.json"),
        ("no_overlap", "audit_no_overlap_*.json"),
    ):
        files = sorted(glob.glob(str(a.dir / pattern)))
        if files:
            rows = [r for f in files for r in json.loads(pathlib.Path(f).read_text())]
            out[key] = [summarize_economy_run(r, rng) for r in rows]

    # Compare seed-0 fixed-PDE orig runs directly against saved Dec-21 economy_0.json
    saved0 = a.dir / "economy_0.json"
    if saved0.exists() and "economy_ablation" in out:
        old = {
            r["credit"]: summarize_economy_run(r, rng)
            for r in json.loads(saved0.read_text())
            if r["credit"] in (0, 1, 2, 4)
        }
        out["saved_economy_0"] = [old[c] for c in sorted(old)]

    prev_audit = a.dir / "prevention_audit.json"
    if prev_audit.exists():
        out["prevention_audit"] = json.loads(prev_audit.read_text())

    (a.dir / "audit_summary.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
