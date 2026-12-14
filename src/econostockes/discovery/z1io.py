"""Raw readers for the Fed Z.1 financial accounts and FRED series in data/raw (gitignored).

Moved here from experiments/realdata/ns_checks.py, which re-imports them unchanged. Quarter
index = year * 4 + quarter - 1.
"""

import csv
import glob
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3] / "data" / "raw"
SECTORS = {"households": "15", "nonfin corporate": "10", "nonfin noncorporate": "11",
           "federal government": "31", "state and local": "21", "banks": "70",
           "other financial": None, "rest of world": "26"}


def load_z1() -> dict:
    """Every quarterly Z.1 series, code -> {quarter index: value}; quarter index = year*4 + q-1."""
    out = {}
    for f in sorted(glob.glob(str(ROOT / "z1" / "csv" / "*.csv"))):
        with open(f) as fh:
            rows = list(csv.reader(fh))
        if not rows or rows[0][0] != "date" or len(rows) < 2 or ":Q" not in rows[1][0]:
            continue
        head = rows[0]
        for j, code in enumerate(head[1:], 1):
            if code in out:
                continue
            series = {}
            for r in rows[1:]:
                y, q = r[0].split(":Q")
                try:
                    series[int(y) * 4 + int(q) - 1] = float(r[j])
                except (ValueError, IndexError):
                    pass
            out[code] = series
    return out


def load_fred(name: str, last_quarter: int | None = None) -> dict:
    """Quarterly mean of a FRED series, quarter index -> value.

    Observations after quarter index `last_quarter` are skipped before averaging, so a caller
    held out of later quarters never computes on them.
    """
    acc = {}
    with open(ROOT / "fred" / f"{name}.csv") as fh:
        r = csv.reader(fh)
        next(r)
        for d, v in r:
            try:
                x = float(v)
            except ValueError:
                continue
            y, m = int(d[:4]), int(d[5:7])
            k = y * 4 + (m - 1) // 3
            if last_quarter is None or k <= last_quarter:
                acc.setdefault(k, []).append(x)
    return {k: float(np.mean(v)) for k, v in acc.items()}
