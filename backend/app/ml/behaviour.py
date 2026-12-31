"""Unusual days and the weekday/weekend comparison."""
import numpy as np
import pandas as pd


def daily_table(df: pd.DataFrame) -> pd.DataFrame:
    daily = df.groupby("date").agg(visits=("domain", "size"), minutes=("minutes", "sum"), weekend=("weekend", "first"))
    daily["distracting"] = df["minutes"].where(df["group"] == "distracting", 0).groupby(df["date"]).sum()
    return daily


def unusual_days(df: pd.DataFrame, threshold: float = 3.5) -> list[dict]:
    """Median-based z-score per metric. No labels exist, so no accuracy is claimed."""
    daily = daily_table(df)
    if len(daily) < 14:
        return []
    found = []
    for metric in ("visits", "minutes", "distracting"):
        median = daily[metric].median()
        mad = (daily[metric] - median).abs().median()
        if mad == 0:
            continue
        z = 0.6745 * (daily[metric] - median) / mad
        for date, score in z[z.abs() > threshold].items():
            found.append({"date": str(date), "metric": metric, "value": round(float(daily.loc[date, metric]), 1),
                          "typical": round(float(median), 1), "robust_z": round(float(score), 1)})
    return sorted(found, key=lambda r: r["date"], reverse=True)


def weekday_weekend(df: pd.DataFrame, permutations: int = 2000, seed: int = 42) -> dict:
    daily = daily_table(df)
    weekend = daily["weekend"].to_numpy(bool)
    result = {"weekday_days": int((~weekend).sum()), "weekend_days": int(weekend.sum()), "metrics": {}}
    if weekend.sum() < 2 or (~weekend).sum() < 2:
        return result
    rng = np.random.default_rng(seed)
    for metric in ("visits", "minutes", "distracting"):
        values = daily[metric].to_numpy(float)
        observed = values[weekend].mean() - values[~weekend].mean()
        hits = 0
        for _ in range(permutations):
            shuffled = rng.permutation(weekend)
            hits += abs(values[shuffled].mean() - values[~shuffled].mean()) >= abs(observed)
        result["metrics"][metric] = {
            "weekday_mean": round(float(values[~weekend].mean()), 1),
            "weekend_mean": round(float(values[weekend].mean()), 1),
            "p_value": round(float((hits + 1) / (permutations + 1)), 4)}
    return result
