"""SQLite persistence. A connection per operation keeps it safe across API threads."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS visits(
  source TEXT NOT NULL, profile TEXT NOT NULL, visit_id INTEGER NOT NULL,
  ts REAL NOT NULL, url TEXT NOT NULL, domain TEXT NOT NULL, title TEXT NOT NULL,
  transition INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(source, profile, visit_id, ts));
CREATE TABLE IF NOT EXISTS overrides(domain TEXT PRIMARY KEY, category TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS goals(
  id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL, direction TEXT NOT NULL,
  minutes_per_day REAL NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS chat(
  id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class Database:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path, timeout=15)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA secure_delete=ON")  # overwrite deleted rows
            with con:  # commit or roll back
                yield con
        finally:
            con.close()

    def execute(self, sql: str, params: tuple = ()) -> int:
        with self.connect() as con:
            return con.execute(sql, params).lastrowid

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self.connect() as con:
            return [dict(row) for row in con.execute(sql, params)]

    def insert_visits(self, rows: list[tuple]) -> int:
        with self.connect() as con:
            before = con.total_changes
            con.executemany("INSERT OR IGNORE INTO visits VALUES(?,?,?,?,?,?,?,?)", rows)
            return con.total_changes - before

    def get_state(self, key: str, default: str = "") -> str:
        rows = self.query("SELECT value FROM state WHERE key=?", (key,))
        return rows[0]["value"] if rows else default

    def set_state(self, key: str, value: str) -> None:
        self.execute("INSERT INTO state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (key, value))

    def delete_all(self) -> None:
        with self.connect() as con:
            for table in ("visits", "overrides", "goals", "chat", "state"):
                con.execute(f"DELETE FROM {table}")
