"""Application logic. Routers call this; it has no web framework dependency."""
import json
import threading
from datetime import date
from pathlib import Path

import pandas as pd

from app.analytics import engine
from app.core.config import Settings
from app.db.database import Database
from app.dl import sequence
from app.genai import assistant
from app.genai.llm import LLMClient, LLMError
from app.genai.privacy import Pseudonymiser
from app.ingestion import chrome_paths, chrome_reader, sample_data
from app.ml import behaviour, clustering
from app.ml.categories import CATEGORIES, group_of
from app.ml.classifier import Categoriser
from app.preprocessing.pipeline import add_sessions, clean
from app.reports.pdf import build_pdf


class AppError(Exception):
    status = 400


class ConsentRequired(AppError):
    status = 403


class NoData(AppError):
    status = 404


class BrowseService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.db = Database(settings.data_dir / "browsewise.db")
        self._categoriser = None
        self._lock = threading.Lock()
        self.llm = None
        if settings.llm_provider != "none":
            if not (settings.llm_base_url and settings.llm_model):
                raise AppError("Set BROWSEWISE_LLM_BASE_URL and BROWSEWISE_LLM_MODEL in .env.")
            self.llm = LLMClient(settings.llm_base_url, settings.llm_model, settings.llm_api_key.get_secret_value())

    @property
    def categoriser(self) -> Categoriser:
        with self._lock:
            if self._categoriser is None:
                self._categoriser = Categoriser(self.settings.model_dir)
        return self._categoriser

    @property
    def source(self) -> str:
        return self.db.get_state("source")

    # ---- data ----
    def profiles(self) -> list[dict]:
        return chrome_paths.find_history_files()

    def connect(self, path: str, consent: bool) -> dict:
        if not consent:
            raise ConsentRequired("Consent is required before reading browsing history.")
        file = Path(path).expanduser()
        if file.name != "History" or not file.is_file():
            raise AppError("Choose a Chrome file named 'History' that exists.")
        self.db.set_state("path", str(file))
        self.db.set_state("consent", "yes")
        return {"connected": True, "profile": file.parent.name}

    def _store(self, source: str, profile: str, rows: list[dict]) -> dict:
        cleaned = clean(rows)
        added = self.db.insert_visits([
            (source, profile, r["visit_id"], r["ts"], r["url"], r["domain"], r["title"], r["transition"])
            for r in cleaned])
        self.db.set_state("source", source)
        return {"source": source, "read": len(rows), "kept": len(cleaned), "new": added}

    def analyse(self) -> dict:
        if self.db.get_state("consent") != "yes":
            raise ConsentRequired("Connect a history file and give consent first.")
        path = Path(self.db.get_state("path"))
        try:
            rows = chrome_reader.read_history(path)
        except chrome_reader.HistoryError as exc:
            raise AppError(str(exc)) from exc
        return self._store("chrome", str(path.parent), rows)

    def load_sample(self) -> dict:
        self.db.execute("DELETE FROM visits WHERE source='sample'")
        return self._store("sample", "synthetic", sample_data.generate())

    def delete_data(self) -> None:
        self.db.delete_all()

    def frame(self, start: date | None = None, end: date | None = None) -> tuple[pd.DataFrame, dict]:
        rows = self.db.query("SELECT ts, url, domain, title FROM visits WHERE source=?", (self.source,))
        if not rows:
            raise NoData("No data yet. Load the sample or import your history on the Data page.")
        df = add_sessions(pd.DataFrame(rows), self.settings.session_gap_minutes, self.settings.visit_cap_minutes)
        if start:
            df = df[df["date"] >= start]
        if end:
            df = df[df["date"] <= end]
        if df.empty:
            raise NoData("No visits in the selected date range.")
        overrides = {r["domain"]: r["category"] for r in self.db.query("SELECT * FROM overrides")}
        titles = df.drop_duplicates("domain", keep="last").set_index("domain")["title"].to_dict()
        info = self.categoriser.categorise(titles, overrides)
        df = df.assign(category=df["domain"].map(lambda d: info[d]["category"]))
        df["group"] = df["category"].map(group_of)
        return df, info

    # ---- analytics and ML ----
    def overview(self, start=None, end=None) -> dict:
        return {"source": self.source, **engine.overview(self.frame(start, end)[0])}

    def websites(self, start=None, end=None) -> dict:
        df, info = self.frame(start, end)
        return {"sites": engine.websites(df, info), "groups": engine.site_groups(df), "categories": CATEGORIES}

    def trend(self, domain: str, start=None, end=None) -> list[dict]:
        return engine.site_trend(self.frame(start, end)[0], domain)

    def set_override(self, domain: str, category: str) -> None:
        if category not in CATEGORIES:
            raise AppError("Unknown category.")
        self.db.execute("INSERT INTO overrides VALUES(?,?) ON CONFLICT(domain) DO UPDATE SET category=excluded.category",
                        (domain.lower(), category))

    def clusters(self, start=None, end=None) -> dict:
        return clustering.cluster_sessions(self.frame(start, end)[0])

    def behaviour(self, start=None, end=None) -> dict:
        df = self.frame(start, end)[0]
        return {"unusual_days": behaviour.unusual_days(df), "weekday_weekend": behaviour.weekday_weekend(df)}

    def sequence(self, start=None, end=None) -> dict:
        return sequence.evaluate(self.frame(start, end)[0])

    def classifier_metrics(self) -> dict:
        return self.categoriser.metrics

    # ---- GenAI ----
    def _tools(self, df, info):
        names = df["domain"].value_counts().index.tolist()
        sensitive = {d for d, i in info.items() if i["category"] == "Sensitive"}
        alias = Pseudonymiser(names, sensitive)
        sites = engine.websites(df, info)

        def public(rows):
            return [{"site": alias.alias[s["domain"]], "category": s["category"], "visits": s["visits"],
                     "visit_share_percent": s["visit_share_percent"], "estimated_minutes": s["estimated_minutes"]}
                    for s in rows if s["domain"] in alias.alias]

        def run(name: str):
            if name == "top_sites":
                return public(sites)[:10]
            if name == "distractions":
                found = [s for s in sites if s["group"] == "distracting"]
                return public(sorted(found, key=lambda s: s["estimated_minutes"], reverse=True))[:5]
            if name == "compare_periods":
                result = engine.compare_periods(df, 30)
                for part in ("current", "previous"):
                    result[part]["minutes_per_active_day"].pop("Sensitive", None)
                return result
            if name == "weekday_weekend":
                return behaviour.weekday_weekend(df)
            full = engine.overview(df)
            keep = ("total_visits", "unique_sites", "active_days", "estimated_minutes_per_day", "score",
                    "group_share_percent", "unknown_share_percent")
            return {k: full[k] for k in keep} | {"categories": [c for c in full["categories"] if c["category"] != "Sensitive"]}

        return run, alias

    def report(self, start=None, end=None) -> dict:
        df, info = self.frame(start, end)
        run, alias = self._tools(df, info)
        context = {name: run(name) for name in ("overview", "distractions", "top_sites", "compare_periods")}
        report, mode = assistant.build_report(self.llm, context)
        restored = {k: alias.restore(v) if isinstance(v, str) else [alias.restore(x) for x in v]
                    for k, v in report.model_dump().items()}
        return {"report": restored, "mode": mode, "sent_to_llm": context if self.llm else None}

    def report_pdf(self, report: dict, mode: str) -> bytes:
        return build_pdf(report, mode)

    def chat(self, question: str) -> dict:
        df, info = self.frame()
        run, alias = self._tools(df, info)
        history = self.chat_history()
        masked = [{"role": m["role"], "content": alias.mask(m["content"])} for m in history]
        answer, mode, used = assistant.answer_question(self.llm, alias.mask(question), masked, run)
        text = alias.restore(answer.facts)
        if answer.suggestions:
            text += "\n\n**Suggestions**\n" + "\n".join(f"- {alias.restore(s)}" for s in answer.suggestions)
        for role, content in (("user", question), ("assistant", text)):
            self.db.execute("INSERT INTO chat(source, role, content) VALUES(?,?,?)", (self.source, role, content))
        return {"answer": text, "mode": mode, "data_used": used}

    def chat_history(self) -> list[dict]:
        return self.db.query("SELECT role, content FROM chat WHERE source=? ORDER BY id", (self.source,))

    # ---- goals ----
    def add_goal(self, category: str, direction: str, minutes_per_day: float) -> dict:
        if category not in CATEGORIES:
            raise AppError("Unknown category.")
        goal_id = self.db.execute("INSERT INTO goals(category, direction, minutes_per_day) VALUES(?,?,?)",
                                  (category, direction, minutes_per_day))
        return {"id": goal_id, "category": category, "direction": direction, "minutes_per_day": minutes_per_day}

    def goals(self) -> list[dict]:
        return self.db.query("SELECT * FROM goals ORDER BY id")

    def delete_goal(self, goal_id: int) -> None:
        self.db.execute("DELETE FROM goals WHERE id=?", (goal_id,))

    def progress(self, days: int = 7) -> dict:
        df, _ = self.frame()
        return {"goals": engine.goal_progress(df, self.goals(), days), "comparison": engine.compare_periods(df, days),
                "latest_date": str(df["date"].max())}

    def goal_suggestions(self) -> dict:
        items = self.progress()["goals"]
        tips = []
        for g in items:
            if g["met"]:
                tips.append(f"{g['category']}: on target. Keep it for another week before tightening it.")
            else:
                step = round((g["current"] + g["minutes_per_day"]) / 2)
                tips.append(f"{g['category']}: try an intermediate target of about {step} estimated minutes per day.")
        mode = "rules"
        safe = [{k: g[k] for k in ("category", "direction", "minutes_per_day", "current", "previous", "met")}
                for g in items if g["category"] != "Sensitive"]
        if self.llm and safe:
            try:
                answer = self.llm.structured(assistant.RULES, f"Suggest how to improve these goals.\nData: {json.dumps(safe)}",
                                             assistant.Answer)
                if answer.suggestions:
                    tips, mode = answer.suggestions, "llm"
            except LLMError:
                mode = "rules (LLM unavailable)"
        return {"suggestions": tips or ["Add a goal to get suggestions."], "mode": mode}
