import sqlite3
import os

path = os.path.expanduser(
    "~/Library/Application Support/Google/Chrome/Default/History"
)

conn = sqlite3.connect(
    f"file:{path}?mode=ro", uri=True
)

query = """
SELECT
    urls.url,
    urls.title,
    urls.visit_count,
    datetime(
        (urls.last_visit_time / 1000000) - 11644473600,
        'unixepoch',
        'localtime'
    ) AS last_visited
FROM urls
ORDER BY last_visit_time DESC
LIMIT 20
"""

rows = conn.execute(query).fetchall()

for row in rows:
    print(row)

conn.close()