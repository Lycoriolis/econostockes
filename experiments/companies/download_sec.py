"""Download SEC companyfacts.zip and submissions.zip into data/raw/sec/ (gitignored).

Needs SEC_USER_AGENT (or data/raw/sec/USER_AGENT). Two requests in all, run in sequence.
"""
from __future__ import annotations

import json

from econostockes.companies.sec_download import ROOT, SEC_URLS, download_bulk

DEST = ROOT / "data" / "raw" / "sec"


def main() -> None:
    for name in SEC_URLS:
        print(json.dumps(download_bulk(name, DEST), indent=2))


if __name__ == "__main__":
    main()
