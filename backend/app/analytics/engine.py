"""All user-facing statistics are computed here."""
from itertools import combinations

import pandas as pd

from app.ml.categories import group_of

SCORE_METHOD = ("100 x (productive + 0.5 x neutral) / (productive + neutral + distracting), "
                "using estimated minutes. Unknown and sensitive sites are excluded.")


def productivity_score(df: pd.DataFrame) -> float | None:
    totals = df.groupby("group")["minutes"].sum()
    p, n, d = (float(totals.get(g, 0.0)) for g in ("productive", "neutral", "distracting"))
    return round(100 * (p + 0.5 * n) / (p + n + d), 1) if p + n + d else None


def _share(part: float, whole: float) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


def overview(df: pd.DataFrame) -> dict:
    total_minutes = float(df["minutes"].sum())
    days = df["date"].nunique()
    groups = df.groupby("group")["minutes"].sum()
    daily = df.groupby("date").agg(visits=("domain", "size"), minutes=("minutes", "sum"))
    weekly = df.groupby(df["time"].dt.to_period("W").dt.start_time).agg(visits=("domain", "size"), minutes=("minutes", "sum"))
    hourly = df.groupby("hour").size().reindex(range(24), fill_value=0)
    categories = df.groupby("category").agg(visits=("domain", "size"), minutes=("minutes", "sum"))
    return {
        "total_visits": int(len(df)), "unique_sites": int(df["domain"].nunique()), "active_days": int(days),
        "estimated_minutes": round(total_minutes), "estimated_minutes_per_day": round(total_minutes / days, 1),
        "score": productivity_score(df), "score_method": SCORE_METHOD,
        "unknown_share_percent": _share(float(groups.get("unknown", 0)), total_minutes),
        "group_share_percent": {g: _share(float(v), total_minutes) for g, v in groups.items()},
        "categories": [{"category": c, "visits": int(r.visits), "estimated_minutes": round(float(r.minutes), 1),
                        "visit_share_percent": _share(r.visits, len(df))} for c, r in categories.iterrows()],
        "daily": [{"date": str(d), "visits": int(r.visits), "estimated_minutes": round(float(r.minutes), 1)} for d, r in daily.iterrows()],
        "weekly": [{"week": str(w.date()), "visits": int(r.visits), "estimated_minutes": round(float(r.minutes), 1)} for w, r in weekly.iterrows()],
        "hourly": [{"hour": int(h), "visits": int(v)} for h, v in hourly.items()],
    }


def websites(df: pd.DataFrame, info: dict[str, dict]) -> list[dict]:
    table = df.groupby("domain").agg(visits=("ts", "size"), minutes=("minutes", "sum"), days=("date", "nunique"))
    return [{"domain": d, **info[d], "group": group_of(info[d]["category"]), "visits": int(r.visits),
             "visit_share_percent": _share(r.visits, len(df)), "estimated_minutes": round(float(r.minutes), 1),
             "active_days": int(r.days)}
            for d, r in table.sort_values("visits", ascending=False).iterrows()]


def site_trend(df: pd.DataFrame, domain: str) -> list[dict]:
    counts = df[df["domain"] == domain].groupby("date").size()
    return [{"date": str(d), "visits": int(v)} for d, v in counts.items()]


def site_groups(df: pd.DataFrame, limit: int = 10) -> list[dict]:
    """Pairs of frequent sites that appear in the same sessions (Jaccard similarity)."""
    top = df["domain"].value_counts().head(25).index
    sessions = {d: set(df.loc[df["domain"] == d, "session"]) for d in top}
    pairs = []
    for a, b in combinations(top, 2):
        together = len(sessions[a] & sessions[b])
        if together >= 3:
            pairs.append({"sites": [a, b], "shared_sessions": together,
                          "similarity": round(together / len(sessions[a] | sessions[b]), 3)})
    return sorted(pairs, key=lambda p: p["similarity"], reverse=True)[:limit]


def compare_periods(df: pd.DataFrame, days: int = 30) -> dict:
    """Last N calendar days against the N before them, per active day."""
    end = df["date"].max()
    cut = end - pd.Timedelta(days=days)
    previous_cut = cut - pd.Timedelta(days=days)
    current, previous = df[df["date"] > cut], df[(df["date"] > previous_cut) & (df["date"] <= cut)]

    def summary(part):
        active = part["date"].nunique()
        minutes = part.groupby("category")["minutes"].sum()
        return {"active_days": int(active), "score": productivity_score(part) if active else None,
                "minutes_per_active_day": {c: round(float(v) / active, 1) for c, v in minutes.items()} if active else {}}

    now, before = summary(current), summary(previous)
    # Warn when history does not reach back far enough for a fair comparison.
    enough = before["active_days"] >= max(3, days // 3) and df["date"].min() <= previous_cut + pd.Timedelta(days=days // 2)
    return {"period_days": days, "current": now, "previous": before, "comparable": bool(enough)}


def goal_progress(df: pd.DataFrame, goals: list[dict], days: int = 7) -> list[dict]:
    comparison = compare_periods(df, days)
    result = []
    for goal in goals:
        now = comparison["current"]["minutes_per_active_day"].get(goal["category"], 0.0)
        before = (comparison["previous"]["minutes_per_active_day"].get(goal["category"], 0.0)
                  if comparison["previous"]["active_days"] else None)
        at_most = goal["direction"] == "at_most"
        target = goal["minutes_per_day"]
        met = now <= target if at_most else now >= target
        ratio = 1.0 if met else (target / now if at_most else now / target) if (now and target) else 0.0
        result.append({**goal, "current": now, "previous": before, "met": bool(met),
                       "progress": round(float(ratio), 3), "period_days": days})
    return result
