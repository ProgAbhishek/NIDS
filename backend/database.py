"""Keep the last 1,000 decisions locally. Raw inputs never enter the history."""
import sqlite3
from contextlib import closing


class History:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    time_utc TEXT DEFAULT CURRENT_TIMESTAMP,
                    model_hash TEXT NOT NULL,
                    attack_score REAL NOT NULL,
                    prediction TEXT NOT NULL,
                    unknown_category INTEGER NOT NULL
                )
            """)

    def append(self, rows, model_hash):
        # Use a separate connection per request because FastAPI uses worker threads.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executemany(
                """INSERT INTO predictions(model_hash, attack_score, prediction, unknown_category)
                   VALUES (?, ?, ?, ?)""",
                [(model_hash, row["attack_score"], row["prediction"], row["unknown_category"])
                 for row in rows],
            )
            db.execute("DELETE FROM predictions WHERE id <= (SELECT MAX(id) - 1000 FROM predictions)")

    def recent(self, limit):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (limit,))
            return [dict(row, unknown_category=bool(row["unknown_category"])) for row in rows]
