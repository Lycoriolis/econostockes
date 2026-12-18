import gzip
import hashlib
import io
import json
import zipfile
import zlib

import pytest

from econostockes.companies.sec_download import SEC_URLS, download_bulk


def zip_bytes(payload="x"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("CIK0000000001.json", json.dumps({"cik": 1, "pad": payload}))
    return buf.getvalue()


ZIP = zip_bytes()


class _Resp:
    def __init__(self, data, fail=False, headers=None):
        self.data, self.fail, self.pos = data, fail, 0
        self.headers = headers or {}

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


def fake_opener(data, seen=None, headers=None):
    def opener(req):
        if seen is not None:
            seen.update({"-".join(p.capitalize() for p in k.split("-")): v for k, v in req.header_items()})
            seen["url"] = req.full_url
        return _Resp(data, headers=headers)
    return opener


def failing_opener():
    return lambda req: _Resp(b"x" * 10, fail=True)


def test_refuses_without_user_agent(tmp_path, monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError, match="SEC_USER_AGENT"):
        download_bulk("companyfacts", tmp_path, opener=fake_opener(ZIP),
                      user_agent_file=tmp_path / "none")


def test_user_agent_file_fallback(tmp_path, monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    ua = tmp_path / "USER_AGENT"
    ua.write_text("\n  Org admin@example.org \nsecond\n")
    seen = {}
    download_bulk("companyfacts", tmp_path, opener=fake_opener(ZIP, seen), user_agent_file=ua)
    assert seen["User-Agent"] == "Org admin@example.org"


def test_env_beats_file(tmp_path, monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Env a@example.org")
    ua = tmp_path / "USER_AGENT"
    ua.write_text("File b@example.org\n")
    seen = {}
    download_bulk("submissions", tmp_path, opener=fake_opener(ZIP, seen), user_agent_file=ua)
    assert seen["User-Agent"] == "Env a@example.org"


def test_sends_user_agent_and_records_manifest(tmp_path):
    seen = {}
    rec = download_bulk("submissions", tmp_path, user_agent="Org admin@example.org",
                        opener=fake_opener(ZIP, seen))
    assert seen["User-Agent"] == "Org admin@example.org"
    assert seen["Accept-Encoding"] == "gzip, deflate"
    assert seen["url"] == SEC_URLS["submissions"]
    assert rec["sha256"] == "sha256:" + hashlib.sha256(ZIP).hexdigest()
    assert json.loads((tmp_path / "manifest.json").read_text())["submissions"]["bytes"] == len(ZIP)


def test_manifest_one_entry_per_name_replaced(tmp_path):
    big = zip_bytes("y" * 5000)
    download_bulk("submissions", tmp_path, user_agent="x y@z.org", opener=fake_opener(ZIP))
    download_bulk("companyfacts", tmp_path, user_agent="x y@z.org", opener=fake_opener(ZIP))
    download_bulk("submissions", tmp_path, user_agent="x y@z.org", opener=fake_opener(big))
    m = json.loads((tmp_path / "manifest.json").read_text())
    assert set(m) == {"submissions", "companyfacts"} and m["submissions"]["bytes"] == len(big)


def test_partial_download_leaves_no_file(tmp_path):
    with pytest.raises(OSError):
        download_bulk("companyfacts", tmp_path, user_agent="x y@z.org", opener=failing_opener())
    assert not any(tmp_path.glob("companyfacts*"))


# ---- ruling R5: Content-Encoding decoded, the saved file must be a zip ----------------------

def _deflate(data, wbits):
    c = zlib.compressobj(wbits=wbits)
    return c.compress(data) + c.flush()


@pytest.mark.parametrize("encoding,body", [
    ("gzip", gzip.compress(ZIP)),
    ("x-gzip", gzip.compress(ZIP)),
    ("deflate", _deflate(ZIP, zlib.MAX_WBITS)),       # zlib-wrapped, as the standard says
    ("deflate", _deflate(ZIP, -zlib.MAX_WBITS)),      # raw deflate, as some servers send
    ("identity", ZIP),
])
def test_content_encoding_is_decoded(tmp_path, monkeypatch, encoding, body):
    monkeypatch.setattr("econostockes.companies.sec_download.CHUNK", 7)   # many small chunks
    rec = download_bulk("companyfacts", tmp_path, user_agent="x y@z.org",
                        opener=fake_opener(body, headers={"Content-Encoding": encoding}))
    saved = (tmp_path / "companyfacts.zip").read_bytes()
    assert saved == ZIP and zipfile.is_zipfile(tmp_path / "companyfacts.zip")
    assert rec["sha256"] == "sha256:" + hashlib.sha256(ZIP).hexdigest()
    assert rec["content_encoding"] == encoding


def test_concatenated_gzip_members_are_decoded(tmp_path):
    body = gzip.compress(ZIP[:100]) + gzip.compress(ZIP[100:])
    download_bulk("companyfacts", tmp_path, user_agent="x y@z.org",
                  opener=fake_opener(body, headers={"Content-Encoding": "gzip"}))
    assert (tmp_path / "companyfacts.zip").read_bytes() == ZIP


@pytest.mark.parametrize("headers,body", [
    ({}, gzip.compress(ZIP)),                             # gzip body without the header
    ({"Content-Encoding": "gzip"}, gzip.compress(ZIP)[:-20]),   # truncated stream
    ({"Content-Encoding": "br"}, ZIP),                    # an encoding we never asked for
    ({}, b"<html>Request Rate Threshold Exceeded</html>"),
])
def test_non_zip_result_leaves_no_file(tmp_path, headers, body):
    with pytest.raises(ValueError):
        download_bulk("submissions", tmp_path, user_agent="x y@z.org",
                      opener=fake_opener(body, headers=headers))
    assert not any(tmp_path.glob("submissions*"))
    assert not (tmp_path / "manifest.json").exists()


def test_unknown_name_is_refused(tmp_path):
    with pytest.raises(KeyError):
        download_bulk("nope", tmp_path, user_agent="x y@z.org", opener=fake_opener(ZIP))
