import pandas as pd

from app.analytics import engine
from app.ml.categories import matching_suffix


def test_score_formula():
    df = pd.DataFrame({"group": ["productive", "neutral", "distracting", "unknown"], "minutes": [50, 20, 30, 99]})
    assert engine.productivity_score(df) == 60.0


def test_suffix_rule():
    assert matching_suffix("m.youtube.com", {"youtube.com": "Entertainment"}) == "Entertainment"
    assert matching_suffix("notyoutube.com", {"youtube.com": "Entertainment"}) is None


def test_sample_analysis_end_to_end(service):
    service.load_sample()
    assert service.overview()["total_visits"] > 1000
    clusters = service.clusters()
    assert clusters["available"] and 2 <= clusters["k"] <= 6
    assert sum(c["sessions"] for c in clusters["clusters"]) == len(clusters["points"])
    sequence = service.sequence()
    assert sequence["available"] and 0 <= sequence["accuracy"]["markov"] <= 1
    assert service.behaviour()["weekday_weekend"]["weekend_days"] > 0
    assert service.websites()["groups"]


def test_override_wins(service):
    service.load_sample()
    service.set_override("youtube.com", "Learning")
    site = next(s for s in service.websites()["sites"] if s["domain"] == "youtube.com")
    assert (site["category"], site["method"]) == ("Learning", "user")


def test_classifier_reports_real_scores(service):
    metrics = service.classifier_metrics()
    assert set(metrics["scores"]) == {"logistic_regression", "naive_bayes", "linear_svm"}
    assert sum(map(sum, metrics["confusion_matrix"])) == metrics["examples"]


def test_goals_persist(service):
    service.load_sample()
    goal = service.add_goal("Entertainment", "at_most", 1000)
    assert service.progress()["goals"][0]["met"]
    service.delete_goal(goal["id"])
    assert service.goals() == []
