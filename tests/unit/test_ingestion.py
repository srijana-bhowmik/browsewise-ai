import hashlib

import pytest

from app.ingestion import chrome_paths, chrome_reader
from app.preprocessing.pipeline import add_sessions, clean
from app.services import ConsentRequired


def test_timestamp_round_trip():
    assert chrome_reader.chrome_time_to_unix(11_644_473_600_000_000) == 0
    assert chrome_reader.unix_to_chrome_time(0) == 11_644_473_600_000_000


def test_read_does_not_modify_original(chrome_db):
    before = hashlib.sha256(chrome_db.read_bytes()).hexdigest()
    assert len(chrome_reader.read_history(chrome_db)) == 3
    assert hashlib.sha256(chrome_db.read_bytes()).hexdigest() == before


def test_invalid_file(tmp_path):
    bad = tmp_path / "History"
    bad.write_text("not a database")
    with pytest.raises(chrome_reader.HistoryError):
        chrome_reader.read_history(bad)


def test_profile_detection(chrome_db):
    assert chrome_paths.find_history_files([chrome_db.parent.parent])[0]["profile"] == "Default"


def test_cleaning_strips_secrets_and_internal_pages(chrome_db):
    rows = clean(chrome_reader.read_history(chrome_db))
    assert [r["domain"] for r in rows] == ["github.com", "youtube.com"]
    assert rows[0]["url"] == "https://www.github.com/a"


def test_reloads_and_redirect_hops_removed():
    base = {"url": "https://a.com/x", "title": "", "transition": 0x30000001}
    hop = {**base, "url": "https://hop.com", "transition": 0x10000001, "ts": 200}
    assert len(clean([{**base, "ts": 100}, {**base, "ts": 101}, hop])) == 1


def test_duration_cap_and_sessions():
    import pandas as pd
    df = add_sessions(pd.DataFrame({"ts": [1000, 1060, 1960, 100000]}))
    assert df["session"].tolist() == [0, 0, 0, 1]
    assert df["minutes"].tolist() == [1.0, 5.0, 1.0, 1.0]


def test_import_needs_consent_and_is_idempotent(service, chrome_db):
    with pytest.raises(ConsentRequired):
        service.analyse()
    with pytest.raises(ConsentRequired):
        service.connect(str(chrome_db), False)
    service.connect(str(chrome_db), True)
    assert service.analyse()["new"] == 2
    assert service.analyse()["new"] == 0
