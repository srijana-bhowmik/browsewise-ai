"""Cleaning, deduplication, sessionisation and duration estimation."""
from datetime import datetime
from urllib.parse import urlsplit, urlunsplit

import pandas as pd

CHAIN_START, CHAIN_END = 0x10000000, 0x20000000


def sanitise_url(url: str) -> tuple[str, str] | None:
    """Return (url without credentials, query or fragment, domain), or None."""
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").lower().rstrip(".")
    except (ValueError, AttributeError):
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    domain = host.removeprefix("www.")
    return urlunsplit((parts.scheme, host, parts.path[:200], "", "")), domain


def clean(rows: list[dict]) -> list[dict]:
    """Drop invalid rows, iframe loads, redirect hops and rapid reloads."""
    output, last_seen = [], {}
    for row in sorted(rows, key=lambda r: r["ts"]):
        transition = row.get("transition", 0)
        if (transition & 0xFF) in (3, 4):  # subframe navigations
            continue
        if transition & (CHAIN_START | CHAIN_END) and not transition & CHAIN_END:
            continue
        parsed = sanitise_url(row.get("url", ""))
        if parsed is None or row["ts"] <= 0:
            continue
        url, domain = parsed
        previous = last_seen.get(url)
        last_seen[url] = row["ts"]
        if previous is not None and row["ts"] - previous < 2:
            continue
        output.append({**row, "url": url, "domain": domain, "title": (row.get("title") or "")[:300]})
    return output


def add_sessions(df: pd.DataFrame, gap_minutes: int = 30, cap_minutes: int = 5) -> pd.DataFrame:
    """Add local time, session ids and ESTIMATED minutes (not measured active time).

    A visit lasts until the next one, capped at cap_minutes. The last visit of a
    session gets 1 minute.
    """
    df = df.sort_values("ts").reset_index(drop=True)
    gap = df["ts"].shift(-1) - df["ts"]
    df["session"] = (df["ts"].diff().fillna(0) > gap_minutes * 60).cumsum()
    last = df["session"] != df["session"].shift(-1)
    df["minutes"] = (gap / 60).clip(upper=cap_minutes).where(~last, 1.0).fillna(1.0)
    df["time"] = pd.to_datetime([datetime.fromtimestamp(t) for t in df["ts"]])
    df["date"] = df["time"].dt.date
    df["hour"] = df["time"].dt.hour
    df["weekend"] = df["time"].dt.dayofweek >= 5
    return df
