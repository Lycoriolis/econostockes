import hashlib
import json

import pytest

from econostockes.companies.sec_download import SEC_URLS, download_bulk


class _Resp:
    def __init__(self, data, fail=False):
        self.data, self.fail, self.pos = data, fail, 0

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n=-1):
        if self.fail and self.pos > 0:
            raise OSError("connection reset")
        chunk = self.data[self.pos:self.pos + (n if n > 0 else len(self.data))]
        self.pos += len(chunk)
        return chunk


def fake_opener(data, seen=None):
    def opener(req):
        if seen is not None:
            seen.update({"-".join(p.capitalize() for p in k.split("-")): v for k, v in req.header_items()})
            seen["url"] = req.full_url
        return _Resp(data)
    return opener


def failing_opener():
    return lambda req: _Resp(b"x" * 10, fail=True)


def test_refuses_without_user_agent(tmp_path, monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError, match="SEC_USER_AGENT"):
        download_bulk("companyfacts", tmp_path, opener=fake_opener(b"zip"),
                      user_agent_file=tmp_path / "none")


def test_user_agent_file_fallback(tmp_path, monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    ua = tmp_path / "USER_AGENT"
    ua.write_text("\n  Org admin@example.org \nsecond\n")
    seen = {}
    download_bulk("companyfacts", tmp_path, opener=fake_opener(b"z", seen), user_agent_file=ua)
    assert seen["User-Agent"] == "Org admin@example.org"


def test_env_beats_file(tmp_path, monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Env a@example.org")
    ua = tmp_path / "USER_AGENT"
    ua.write_text("File b@example.org\n")
    seen = {}
    download_bulk("submissions", tmp_path, opener=fake_opener(b"z", seen), user_agent_file=ua)
    assert seen["User-Agent"] == "Env a@example.org"


def test_sends_user_agent_and_records_manifest(tmp_path):
    seen = {}
    rec = download_bulk("submissions", tmp_path, user_agent="Org admin@example.org",
                        opener=fake_opener(b"abc", seen))
    assert seen["User-Agent"] == "Org admin@example.org"
    assert seen["Accept-Encoding"] == "gzip, deflate"
    assert seen["url"] == SEC_URLS["submissions"]
    assert rec["sha256"] == "sha256:" + hashlib.sha256(b"abc").hexdigest()
    assert json.loads((tmp_path / "manifest.json").read_text())["submissions"]["bytes"] == 3


def test_manifest_one_entry_per_name_replaced(tmp_path):
    download_bulk("submissions", tmp_path, user_agent="x y@z.org", opener=fake_opener(b"abc"))
    download_bulk("companyfacts", tmp_path, user_agent="x y@z.org", opener=fake_opener(b"q"))
    download_bulk("submissions", tmp_path, user_agent="x y@z.org", opener=fake_opener(b"abcdef"))
    m = json.loads((tmp_path / "manifest.json").read_text())
    assert set(m) == {"submissions", "companyfacts"} and m["submissions"]["bytes"] == 6


def test_partial_download_leaves_no_file(tmp_path):
    with pytest.raises(OSError):
        download_bulk("companyfacts", tmp_path, user_agent="x y@z.org", opener=failing_opener())
    assert not any(tmp_path.glob("companyfacts*"))
