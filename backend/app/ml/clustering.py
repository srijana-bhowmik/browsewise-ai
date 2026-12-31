"""K-Means over browsing sessions."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

MIN_SESSIONS = 30


def session_features(df: pd.DataFrame) -> pd.DataFrame:
    grouped = df.groupby("session")
    start = grouped["time"].first()
    hours = start.dt.hour + start.dt.minute / 60
    features = pd.DataFrame({
        "log_minutes": np.log1p(grouped["minutes"].sum()),
        "log_visits": np.log1p(grouped.size()),
        "unique_sites": grouped["domain"].nunique() / grouped.size(),
        "switch_rate": grouped["category"].agg(lambda s: (s != s.shift()).iloc[1:].mean() if len(s) > 1 else 0.0),
        "hour_sin": np.sin(2 * np.pi * hours / 24),
        "hour_cos": np.cos(2 * np.pi * hours / 24),
        "weekend": grouped["weekend"].first().astype(float),
    })
    for name in ("productive", "distracting", "neutral"):
        features[f"share_{name}"] = df["group"].eq(name).groupby(df["session"]).mean()
    return features.fillna(0.0)


def _label(members: pd.DataFrame, hours: pd.Series) -> str:
    shares = members[["share_productive", "share_distracting", "share_neutral"]].mean()
    focus = shares.idxmax().removeprefix("share_") if shares.max() > 0.5 else "mixed"
    hour = int(hours.median())
    part = "morning" if 5 <= hour < 12 else "afternoon" if hour < 17 else "evening" if hour < 21 else "night"
    length = "long" if np.expm1(members["log_minutes"]).median() >= 25 else "short"
    return f"{length.title()} {focus} {part} sessions"


def cluster_sessions(df: pd.DataFrame, seed: int = 42) -> dict:
    features = session_features(df)
    if len(features) < MIN_SESSIONS:
        return {"available": False, "reason": f"Need {MIN_SESSIONS} sessions, found {len(features)}."}
    X = StandardScaler().fit_transform(features)
    trials = []
    for k in range(2, 7):
        labels = KMeans(k, n_init=10, random_state=seed).fit_predict(X)
        trials.append((silhouette_score(X, labels), k, labels))
    silhouette, k, labels = max(trials, key=lambda t: t[0])

    rng = np.random.default_rng(seed)
    stability = []
    for run in range(10):
        sample = rng.choice(len(X), len(X), replace=True)
        model = KMeans(k, n_init=5, random_state=run).fit(X[sample])
        stability.append(adjusted_rand_score(labels, model.predict(X)))

    gmm = GaussianMixture(k, covariance_type="diag", random_state=seed).fit_predict(X)
    tree = DecisionTreeClassifier(max_depth=3, random_state=seed).fit(features, labels)
    starts = df.groupby("session")["hour"].first()
    clusters = []
    for index in range(k):
        mask = labels == index
        members = features[mask]
        clusters.append({
            "id": index, "name": _label(members, starts[mask]), "sessions": int(mask.sum()),
            "median_minutes": round(float(np.expm1(members["log_minutes"]).median()), 1),
            "productive_share": round(float(members["share_productive"].mean()), 3),
            "distracting_share": round(float(members["share_distracting"].mean()), 3),
            "median_start_hour": int(starts[mask].median()),
        })
    points = PCA(2, random_state=seed).fit_transform(X)
    return {
        "available": True, "k": k, "clusters": clusters,
        "evaluation": {
            "silhouette": round(float(silhouette), 3),
            "davies_bouldin": round(float(davies_bouldin_score(X, labels)), 3),
            "stability_ari": round(float(np.mean(stability)), 3),
            "gmm_agreement_ari": round(float(adjusted_rand_score(labels, gmm)), 3),
            "silhouette_by_k": {str(t[1]): round(float(t[0]), 3) for t in trials},
        },
        # Explains the cluster assignments; it is not evidence that the clusters are right.
        "feature_importance": {n: round(float(v), 3) for n, v in zip(features.columns, tree.feature_importances_)},
        "points": [{"x": float(x), "y": float(y), "cluster": clusters[c]["name"]} for (x, y), c in zip(points, labels)],
    }
