"""Synthetic browsing history. It is invented and proves nothing about real users."""
import random
from datetime import datetime, timedelta

SITES = {
    "Programming": [("github.com", "Pull request review"), ("stackoverflow.com", "Python list question"),
                    ("leetcode.com", "Two Sum problem"), ("docs.python.org", "asyncio documentation")],
    "Learning": [("coursera.org", "Machine learning lecture"), ("nptel.ac.in", "Operating systems course"),
                 ("geeksforgeeks.org", "DBMS interview questions"), ("kaggle.com", "Intro to pandas")],
    "Productivity": [("docs.google.com", "Project report"), ("notion.so", "Semester planner"),
                     ("calendar.google.com", "My calendar")],
    "Communication": [("mail.google.com", "Inbox"), ("web.whatsapp.com", "Chats")],
    "Social Media": [("instagram.com", "Feed"), ("reddit.com", "Front page"), ("x.com", "Home timeline")],
    "Entertainment": [("youtube.com", "Funny video compilation"), ("netflix.com", "Watch series"),
                      ("hotstar.com", "Live match")],
    "Shopping": [("amazon.in", "Headphones deals"), ("flipkart.com", "Phone offers")],
    "Search": [("google.com", "Search results")],
}
# Probability of each category by part of day; this is what gives sessions structure.
MODES = {
    "study": {"Programming": 5, "Learning": 3, "Search": 2, "Productivity": 1},
    "admin": {"Communication": 4, "Productivity": 3, "Search": 1},
    "leisure": {"Entertainment": 4, "Social Media": 4, "Shopping": 1},
}
TRANSITION = 0x30000001  # typed-style navigation that starts and ends its own chain


def generate(days: int = 90, seed: int = 42, end: datetime | None = None) -> list[dict]:
    rng = random.Random(seed)
    end = (end or datetime.now()).replace(hour=0, minute=0, second=0, microsecond=0)
    rows, visit_id = [], 0
    for offset in range(days, 0, -1):
        day = end - timedelta(days=offset)
        weekend = day.weekday() >= 5
        for hour in sorted(rng.sample(range(8, 24), rng.randint(3, 6))):
            if hour >= 21:
                weights = (2, 1, 6)
            elif weekend:
                weights = (3, 1, 5)
            else:
                weights = (6, 3, 2)
            mode = MODES[rng.choices(list(MODES), weights)[0]]
            moment = day + timedelta(hours=hour, minutes=rng.randint(0, 20))
            category = None
            for _ in range(rng.randint(4, 25)):
                if category is None or rng.random() > 0.6:  # tends to stay in a category
                    category = rng.choices(list(mode), list(mode.values()))[0]
                domain, title = rng.choice(SITES[category])
                visit_id += 1
                rows.append({"visit_id": visit_id, "ts": moment.timestamp(),
                             "url": f"https://{domain}/page/{rng.randint(1, 40)}",
                             "title": title, "transition": TRANSITION})
                moment += timedelta(seconds=rng.randint(10, 240))
    return rows
