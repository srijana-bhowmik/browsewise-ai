"""Website classifier: override, then domain rule, then TF-IDF model, then Unknown."""
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from app.ml.categories import SENSITIVE_HINTS, matching_suffix
from app.ml.training_data import DOMAIN_RULES, EXAMPLES

MIN_CONFIDENCE = 0.25


def build_pipeline(estimator) -> Pipeline:
    features = ColumnTransformer([
        ("domain", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)), 0),
        ("title", TfidfVectorizer(stop_words="english"), 1),
    ])
    return Pipeline([("features", features), ("model", estimator)])


def _matrix(domains, titles):
    return np.array([domains, titles], dtype=object).T


def train(model_dir: Path) -> dict:
    """Cross-validate by domain, fit the best probabilistic model and save it."""
    domains, titles, labels = (list(column) for column in zip(*EXAMPLES))
    X, y = _matrix(domains, titles), np.array(labels)
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    candidates = {
        "logistic_regression": LogisticRegression(C=10, max_iter=2000),
        "naive_bayes": MultinomialNB(alpha=0.3),
        "linear_svm": LinearSVC(),
    }
    scores, predictions = {}, {}
    for name, estimator in candidates.items():
        predicted = cross_val_predict(build_pipeline(estimator), X, y, cv=folds, groups=domains)
        predictions[name] = predicted
        scores[name] = {"macro_f1": round(float(f1_score(y, predicted, average="macro")), 3),
                        "accuracy": round(float(accuracy_score(y, predicted)), 3)}
    # Only models with predict_proba can be deployed, because we need a confidence.
    best = max(("logistic_regression", "naive_bayes"), key=lambda n: scores[n]["macro_f1"])
    model = build_pipeline(candidates[best]).fit(X, y)
    names = model.named_steps["features"].get_feature_names_out()
    estimator = model.named_steps["model"]
    weights = estimator.coef_ if best == "logistic_regression" else estimator.feature_log_prob_ - estimator.feature_log_prob_.mean(axis=0)
    top = {label: [str(names[i]) for i in np.argsort(row)[::-1][:8]]
           for label, row in zip(estimator.classes_, weights)}
    classes = sorted(set(labels))
    metrics = {
        "selected": best, "examples": len(y), "scores": scores, "classes": classes,
        "confusion_matrix": confusion_matrix(y, predictions[best], labels=classes).tolist(),
        "top_features": top,
        "note": "5-fold cross-validation on domains unseen in training. Small hand-written dataset.",
    }
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_dir / "classifier.joblib")
    (model_dir / "classifier_metrics.json").write_text(json.dumps(metrics))
    return metrics


class Categoriser:
    def __init__(self, model_dir: Path):
        self.model_dir = Path(model_dir)
        if not (self.model_dir / "classifier.joblib").exists():
            train(self.model_dir)
        # Only load model files this application created; joblib can execute code.
        self.model = joblib.load(self.model_dir / "classifier.joblib")

    @property
    def metrics(self) -> dict:
        return json.loads((self.model_dir / "classifier_metrics.json").read_text())

    def categorise(self, sites: dict[str, str], overrides: dict[str, str]) -> dict[str, dict]:
        """sites maps domain to a sample title."""
        result, unknown = {}, []
        for domain in sites:
            if domain in overrides:
                result[domain] = {"category": overrides[domain], "method": "user", "confidence": 1.0}
            elif any(hint in domain for hint in SENSITIVE_HINTS):
                result[domain] = {"category": "Sensitive", "method": "rule", "confidence": 1.0}
            elif rule := matching_suffix(domain, DOMAIN_RULES):
                result[domain] = {"category": rule, "method": "rule", "confidence": 1.0}
            else:
                unknown.append(domain)
        if unknown:
            probabilities = self.model.predict_proba(_matrix(unknown, [sites[d] for d in unknown]))
            for domain, row in zip(unknown, probabilities):
                best = int(np.argmax(row))
                confident = row[best] >= MIN_CONFIDENCE
                result[domain] = {
                    "category": str(self.model.classes_[best]) if confident else "Unknown",
                    "method": "model", "confidence": round(float(row[best]), 3)}
        return result
