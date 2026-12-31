# BrowseWise AI

Local-first analysis of Chrome browsing history: analytics, ML, an optional LLM coach and goal tracking.

## Run it (Python 3.11+)
    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pip install -r requirements-dl.txt # optional: trains the GRU
    cp .env.example .env               # Windows: copy .env.example .env
    uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
    streamlit run frontend/app.py      # second terminal, from the project root

Open the Streamlit page, go to **Data and privacy**, then **Load sample data**.
Swagger: http://127.0.0.1:8000/docs (every route except /api/health needs the
`X-API-Token` header; the token is in `data/.api_token`).

    pytest -v                  # tests
    python scripts/train.py    # retrain and evaluate the classifier

## Architecture
```mermaid
flowchart LR
    UI[Streamlit] -->|REST + token| API[FastAPI routers] --> S[BrowseService]
    S --> I[Ingestion and preprocessing] --> DB[(SQLite)]
    S --> A[Analytics]
    S --> M[ML and sequence models]
    S --> G[Privacy gateway] -->|aliases and aggregates| L[LLM, optional]
    H[(Chrome History)] -->|temporary copy| I
```

| Folder | Responsibility |
|---|---|
| backend/app/api | routes, validation, auth |
| backend/app/services.py | application logic |
| ingestion, preprocessing, db | read, clean, store |
| analytics, ml, dl | statistics and models |
| genai, reports | privacy, LLM, grounding, PDF |
| frontend | Streamlit pages |

## Models
- **Category:** user override, then domain rules, then TF-IDF (domain character n-grams and title words)
  with Logistic Regression or Naive Bayes, whichever cross-validates better. Linear SVM is a comparison.
- **Clusters:** K-Means on sessions, K from 2 to 6 by silhouette; bootstrap stability and GMM agreement shown.
- **Unusual days:** median-based z-score. **Weekday vs weekend:** permutation test.
- **Sequence:** next category, Markov chain vs GRU, chronological 70/15/15 split.

## Limitations
- Durations are estimates from gaps between visits.
- The classifier's 128 labelled examples were written for this project, with descriptive titles.
  Its cross-validation score is likely optimistic for real history.
- Scores from synthetic data say nothing about real behaviour.
- Domain-only categories are coarse (a YouTube lecture counts as entertainment unless corrected).
- The number check confirms a figure exists in the data, not that it is described correctly.
  LLM suggestions are not number-checked.
- Single user, one active dataset (sample or Chrome) at a time.

## Privacy
- History is read from a temporary copy, only after consent. Chrome's file is never written.
- URL query strings, fragments and credentials are removed before storage.
- `data/browsewise.db` is **not encrypted** and is kept until you press "Delete my data".
- A cloud LLM receives aggregates with `site_N` aliases, recent chat and your question after masking.
  Masking cannot catch every private detail you type.

## Deployment
Meant to run on your own computer. A hosted server cannot read your local Chrome file.
For a public demo, expose only the Streamlit app with synthetic data, keep the API private and
remove the import form first: this project has no multi-user accounts.
