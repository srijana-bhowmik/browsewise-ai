import sqlite3
from datetime import datetime

import pytest

from app.core.config import Settings
from app.ingestion.chrome_reader import unix_to_chrome_time
from app.services import BrowseService


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("models")


@pytest.fixture
def service(tmp_path, model_dir):
    return BrowseService(Settings(data_dir=tmp_path / "data", model_dir=model_dir))


@pytest.fixture
def chrome_db(tmp_path):
    """A minimal fake Chrome History file."""
    path = tmp_path / "Default" / "History"
    path.parent.mkdir()
    con = sqlite3.connect(path)
    con.executescript("CREATE TABLE urls(id INTEGER PRIMARY KEY, url TEXT, title TEXT);"
                      "CREATE TABLE visits(id INTEGER PRIMARY KEY, url INTEGER, visit_time INTEGER, transition INTEGER);")
    start = datetime(2026, 1, 5, 10, 0).timestamp()
    urls = ["https://user:pw@www.github.com/a?token=secret#x", "chrome://settings", "https://youtube.com/watch?v=1"]
    for i, url in enumerate(urls, 1):
        con.execute("INSERT INTO urls VALUES(?,?,?)", (i, url, f"title {i}"))
        con.execute("INSERT INTO visits VALUES(?,?,?,?)", (i, i, unix_to_chrome_time(start + i * 60), 0x30000001))
    con.commit()
    con.close()
    return path
