import sqlite3
import glob
import os

base = os.path.expanduser(
    "~/Library/Application Support/Google/Chrome"
)

for path in glob.glob(base + "/*/History"):
    try:
        conn = sqlite3.connect(
            f"file:{path}?mode=ro", uri=True
        )

        count = conn.execute(
            "SELECT COUNT(*) FROM urls"
        ).fetchone()[0]

        print(f"{os.path.basename(os.path.dirname(path))}: {count} visits")
        conn.close()

    except Exception as e:
        print(f"Error: {path}: {e}")