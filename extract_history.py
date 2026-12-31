import sqlite3
import pandas as pd
import os

DB_PATH = os.path.expanduser(
    "~/Library/Application Support/Google/Chrome/Profile 17//History"
)


def extract_history():

    conn = sqlite3.connect(
        f"file:{DB_PATH}?mode=ro",
        uri=True
    )

    query = """
    SELECT
        url,
        title,
        visit_count,
        datetime(
            (last_visit_time / 1000000) - 11644473600,
            'unixepoch',
            'localtime'
        ) AS last_visited
    FROM urls
    WHERE url IS NOT NULL
    ORDER BY last_visit_time DESC
    """

    df = pd.read_sql_query(query, conn)

    conn.close()

    return df


if __name__ == "__main__":

    df = extract_history()

    print("Total records:", len(df))
    print(df.head(10).to_string(index=False))