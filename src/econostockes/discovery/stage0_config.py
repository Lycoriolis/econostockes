"""frozen_config.json plumbing: canonical form, sha256 checksum, holdout scan, git SHA, writing.

The checksum is sha256 of the canonical JSON (sorted keys, no spaces, no NaN) of the config
without its "checksum" field, so any change to any value breaks it and key order does not.
The holdout scan looks for quarter labels (YYYYQn) and ISO dates (YYYY-MM-DD) from 2015 on in
every key and string value outside the "holdout" block, which holds the declaration only.
"""

import hashlib
import json
import math
import pathlib
import re
import subprocess

HOLDOUT_START_YEAR = 2015
_QUARTER = re.compile(r"(?<!\d)(\d{4})Q[1-4](?!\d)")
_DATE = re.compile(r"(?<!\d)(\d{4})-\d{2}-\d{2}(?!\d)")
ROOT = pathlib.Path(__file__).resolve().parents[3]


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def checksum(cfg: dict) -> str:
    body = {k: v for k, v in cfg.items() if k != "checksum"}
    return "sha256:" + hashlib.sha256(canonical_json(body).encode()).hexdigest()


def finalise(cfg: dict) -> dict:
    """The config with its checksum (refuses NaN / inf values)."""
    out = {k: v for k, v in cfg.items() if k != "checksum"}
    out["checksum"] = checksum(out)
    return out


def verify_checksum(cfg: dict) -> bool:
    return cfg.get("checksum") == checksum(cfg)


def stage0a_checksum(cfg: dict) -> str:
    """The checksum of the config as Stage 0a froze it (its "stage0b" block still pending).

    For a config whose Stage 0b section was filled by `fill_stage0b`, the pending block it
    replaced is put back before hashing, so the result equals the Stage 0a checksum exactly when
    every other key is unchanged. Raises if a filled section's recorded Stage 0a checksum does
    not match the rebuilt one.
    """
    s0b = cfg["stage0b"]
    if s0b.get("status") == "pending":
        return checksum(cfg)
    body = {k: v for k, v in cfg.items() if k != "checksum"}
    body["stage0b"] = s0b["replaced_pending"]
    got = checksum(body)
    if got != s0b.get("stage0a_checksum"):
        raise RuntimeError("the Stage 0a part of the config changed after Stage 0b was filled")
    return got


def fill_stage0b(cfg: dict, section: dict) -> dict:
    """The config with its pending "stage0b" block replaced by the filled `section` (same key
    position, so every other key is written byte for byte as before) and a new checksum. The
    section keeps the pending block and the Stage 0a checksum for `stage0a_checksum`."""
    if not verify_checksum(cfg):
        raise RuntimeError("the config's checksum does not verify; refusing to fill Stage 0b")
    if cfg["stage0b"].get("status") != "pending":
        raise RuntimeError("Stage 0b is already filled")
    filled = {**section, "stage0a_checksum": cfg["checksum"], "replaced_pending": cfg["stage0b"]}
    body = {k: (filled if k == "stage0b" else v) for k, v in cfg.items() if k != "checksum"}
    return finalise(body)


def _late(text: str) -> bool:
    years = [int(m) for m in _QUARTER.findall(text) + _DATE.findall(text)]
    return any(y >= HOLDOUT_START_YEAR for y in years)


def holdout_mentions(obj, path: str = "", skip: str = "holdout") -> list[str]:
    """Paths of keys or string values naming a holdout quarter or date (outside `skip`)."""
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            sub = f"{path}.{key}" if path else str(key)
            if not path and key == skip:
                continue
            if _late(str(key)):
                found.append(sub)
            else:
                found.extend(holdout_mentions(value, sub, skip))
    elif isinstance(obj, (list, tuple)):
        for i, value in enumerate(obj):
            found.extend(holdout_mentions(value, f"{path}[{i}]", skip))
    elif isinstance(obj, str) and _late(obj):
        found.append(path)
    return found


def git_state() -> tuple[str, bool]:
    """(HEAD SHA, whether tracked code under src/experiments/tests/rust differs from HEAD)."""
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                         check=True).stdout.strip()
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--",
                             "src", "experiments", "tests", "rust"], cwd=ROOT,
                            capture_output=True, text=True, check=True).stdout.strip()
    return sha, bool(status)


def jsonable(obj, bad: list | None = None, path: str = ""):
    """A JSON-ready copy: numpy scalars and arrays to Python, tuples to lists, non-finite floats
    to None (their paths appended to `bad`)."""
    if isinstance(obj, dict):
        return {str(k): jsonable(v, bad, f"{path}.{k}" if path else str(k))
                for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v, bad, f"{path}[{i}]") for i, v in enumerate(obj)]
    if hasattr(obj, "tolist") and not isinstance(obj, (str, bytes)):
        return jsonable(obj.tolist(), bad, path)
    if isinstance(obj, bool) or obj is None or isinstance(obj, (str, int)):
        return obj
    if isinstance(obj, float):
        if not math.isfinite(obj):
            if bad is not None:
                bad.append(path)
            return None
        return obj
    raise TypeError(f"{path}: {type(obj).__name__} is not JSON data")


def write_json(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, allow_nan=False) + "\n")
