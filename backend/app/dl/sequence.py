"""Next-category prediction: baselines and a Markov chain (the bar the GRU must clear)."""
import numpy as np
import pandas as pd

MIN_TRANSITIONS = 500
MARGIN = 0.02


def sequences(df: pd.DataFrame) -> list[list[str]]:
    """One sequence per session, with consecutive repeats collapsed."""
    result = []
    for _, group in df.groupby("session", sort=True):
        values = group["category"]
        collapsed = values[values != values.shift()].tolist()
        if len(collapsed) > 1:
            result.append(collapsed)
    return result


def evaluate(df: pd.DataFrame) -> dict:
    data = sequences(df)
    labels = sorted({c for s in data for c in s})
    total = sum(len(s) - 1 for s in data)
    if total < MIN_TRANSITIONS or len(labels) < 3:
        return {"available": False, "reason": f"Need {MIN_TRANSITIONS} category switches, found {total}."}
    index = {c: i for i, c in enumerate(labels)}
    encoded = [[index[c] for c in s] for s in data]
    a, b = int(len(encoded) * 0.7), int(len(encoded) * 0.85)  # chronological split
    train, valid, test = encoded[:a], encoded[a:b], encoded[b:]

    counts = np.ones((len(labels), len(labels)))
    np.fill_diagonal(counts, 0)
    for s in train:
        for x, y in zip(s, s[1:]):
            counts[x, y] += 1
    transition = counts / counts.sum(axis=1, keepdims=True)
    frequent = np.bincount([c for s in train for c in s], minlength=len(labels))
    pairs = [(x, y) for s in test for x, y in zip(s, s[1:])]
    order = np.argsort(frequent)[::-1]
    # "Most frequent" must differ from the current category, since repeats were collapsed.
    frequency_accuracy = np.mean([y == next(c for c in order if c != x) for x, y in pairs])
    scores = {
        "most_frequent": round(float(frequency_accuracy), 3),
        "markov": round(float(np.mean([transition[x].argmax() == y for x, y in pairs])), 3),
    }
    result = {"available": True, "test_transitions": len(pairs), "labels": labels, "accuracy": scores,
              "selected": "markov", "transition_matrix": transition.round(3).tolist()}
    try:
        from app.dl.gru import train_and_score
    except ImportError:
        result["note"] = "PyTorch is not installed, so the GRU was not trained."
        return result
    scores["gru"] = round(train_and_score(train, valid, test, len(labels)), 3)
    if scores["gru"] >= scores["markov"] + MARGIN:
        result["selected"] = "gru"
    result["note"] = f"GRU is selected only if it beats Markov by {MARGIN:.2f} accuracy."
    return result
