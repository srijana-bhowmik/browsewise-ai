"""Read Chrome history from a temporary copy. The original is only ever read."""
import shutil
import sqlite3
import tempfile
from pathlib import Path

CHROME_EPOCH_OFFSET = 11_644_473_600  # seconds from 1601-01-01 to 1970-01-01


class HistoryError(ValueError):
    pass


def chrome_time_to_unix(microseconds: int) -> float:
    return microseconds / 1_000_000 - CHROME_EPOCH_OFFSET


def unix_to_chrome_time(seconds: float) -> int:
    return int((seconds + CHROME_EPOCH_OFFSET) * 1_000_000)


def read_history(path: str | Path) -> list[dict]:
    source = Path(path).expanduser()
    if not source.is_file():
        raise HistoryError("History file not found.")
    with tempfile.TemporaryDirectory(prefix="browsewise-") as tmp:
        copy = Path(tmp) / "History"
        try:
            shutil.copyfile(source, copy)
            # Recent writes may live in side files; copy them so SQLite can replay them.
            for suffix in ("-journal", "-wal"):
                side = source.with_name(source.name + suffix)
                if side.exists():
                    shutil.copyfile(side, copy.with_name(copy.name + suffix))
        except OSError as exc:
            raise HistoryError("Could not copy the file. Close Chrome and try again.") from exc
        con = None
        try:
            # The copy is disposable, so opening it read-write lets SQLite recover a journal.
            con = sqlite3.connect(copy)
            con.execute("PRAGMA query_only=ON")
            rows = con.execute(
                "SELECT v.id, v.visit_time, u.url, COALESCE(u.title,''), v.transition "
                "FROM visits v JOIN urls u ON u.id = v.url ORDER BY v.visit_time"
            ).fetchall()
        except sqlite3.DatabaseError as exc:
            raise HistoryError("Not a readable Chrome History database.") from exc
        finally:
            if con is not None:
                con.close()  # required before Windows can delete the copy
    return [
        {"visit_id": r[0], "ts": chrome_time_to_unix(r[1]), "url": r[2], "title": r[3], "transition": r[4]}
        for r in rows
        if r[1] and r[1] > 0
    ]
