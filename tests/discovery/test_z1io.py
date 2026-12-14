"""Raw Z.1 / FRED readers: FRED quarterly means stop at a last quarter before averaging."""

import pytest
from econostockes.discovery import z1io


@pytest.fixture
def fred_dir(tmp_path, monkeypatch):
    (tmp_path / "fred").mkdir()
    (tmp_path / "fred" / "X.csv").write_text(
        "observation_date,X\n2014-10-01,1.0\n2014-11-03,.\n2014-12-31,3.0\n2015-01-02,100.0\n")
    monkeypatch.setattr(z1io, "ROOT", tmp_path)


def test_fred_quarterly_mean_skips_missing_values(fred_dir):
    assert z1io.load_fred("X") == {2014 * 4 + 3: 2.0, 2015 * 4: 100.0}


def test_fred_stops_at_last_quarter_before_averaging(fred_dir):
    assert z1io.load_fred("X", last_quarter=2014 * 4 + 3) == {2014 * 4 + 3: 2.0}
