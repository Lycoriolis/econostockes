"""companyfacts.zip -> data/interim/sec/facts.npz (gitignored), one annual row per company-year.

Streams the zip one member at a time (facts.extract_all). Run alone, in the background: the
real file holds every filer's XBRL facts.
"""
from __future__ import annotations

import json
import time

import numpy as np

from econostockes.companies.facts import extract_all
from econostockes.companies.sec_download import ROOT

RAW = ROOT / "data" / "raw" / "sec" / "companyfacts.zip"
OUT = ROOT / "data" / "interim" / "sec" / "facts.npz"


def main() -> None:
    t0 = time.time()
    table = extract_all(RAW)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.save(OUT)
    print(json.dumps({"path": str(OUT), "rows": len(table),
                      "companies": int(np.unique(table.cik).size),
                      "first_fy": int(table.fy.min()) if len(table) else None,
                      "last_fy": int(table.fy.max()) if len(table) else None,
                      "seconds": round(time.time() - t0, 1)}, indent=2))


if __name__ == "__main__":
    main()
