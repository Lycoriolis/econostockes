"""Stage 19: SEC bulk-file downloader (companyfacts.zip, submissions.zip).

SEC fair access: identify yourself with a User-Agent and stay under 10 requests/second.
The User-Agent comes from the `user_agent` argument, else the environment variable
SEC_USER_AGENT, else the first non-empty line of data/raw/sec/USER_AGENT (gitignored).
Nothing is ever filled in by default.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import urllib.request

from econostockes.discovery.holdout import sha256_file

SEC_URLS = {
    "companyfacts": "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip",
    "submissions": "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip",
}
ROOT = pathlib.Path(__file__).resolve().parents[3]
USER_AGENT_FILE = ROOT / "data" / "raw" / "sec" / "USER_AGENT"
CHUNK = 1 << 20


def resolve_user_agent(user_agent: str | None = None,
                       file: pathlib.Path = USER_AGENT_FILE) -> str:
    if user_agent and user_agent.strip():
        return user_agent.strip()
    env = os.environ.get("SEC_USER_AGENT", "").strip()
    if env:
        return env
    if file.is_file():
        for line in file.read_text().splitlines():
            if line.strip():
                return line.strip()
    raise RuntimeError("SEC requires a User-Agent with contact details: set the environment "
                       f"variable SEC_USER_AGENT or put it in the first line of {file}")


def download_bulk(name: str, dest_dir: pathlib.Path, *, user_agent: str | None = None,
                  opener=urllib.request.urlopen, user_agent_file: pathlib.Path = USER_AGENT_FILE
                  ) -> dict:
    """One request; streams to <name>.zip.part, renames atomically; updates manifest.json."""
    if name not in SEC_URLS:
        raise KeyError(f"unknown SEC bulk file {name!r}; expected one of {sorted(SEC_URLS)}")
    ua = resolve_user_agent(user_agent, user_agent_file)
    dest_dir = pathlib.Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    url = SEC_URLS[name]
    final = dest_dir / f"{name}.zip"
    part = dest_dir / f"{name}.zip.part"
    req = urllib.request.Request(url, headers={"User-Agent": ua,
                                               "Accept-Encoding": "gzip, deflate"})
    try:
        with opener(req) as resp, open(part, "wb") as f:
            while chunk := resp.read(CHUNK):
                f.write(chunk)
        part.replace(final)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    rec = {"name": name, "url": url, "path": str(final), "bytes": final.stat().st_size,
           "sha256": sha256_file(final),
           "downloaded_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    mpath = dest_dir / "manifest.json"
    manifest = json.loads(mpath.read_text()) if mpath.exists() else {}
    manifest[name] = rec
    tmp = dest_dir / "manifest.json.part"
    tmp.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    tmp.replace(mpath)
    return rec
