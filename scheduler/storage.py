import csv
import sqlite3
from contextlib import closing
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "scheduler.db"


class Storage:
    def __init__(self, path=DEFAULT_PATH):
        self.path = path
        self._write("CREATE TABLE IF NOT EXISTS jobs "
                    "(name TEXT, task TEXT, interval INTEGER, repeat INTEGER, paused INTEGER)")
        self._write("CREATE TABLE IF NOT EXISTS runs "
                    "(finished_at TEXT, job TEXT, status TEXT, duration REAL, message TEXT)")
        self._write("CREATE TABLE IF NOT EXISTS evals "
                    "(finished_at TEXT, suite TEXT, model TEXT, score REAL, latency REAL, "
                    "cost REAL, alert INTEGER)")

    def _write(self, sql, params=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(sql, params)

    def _read(self, sql, params=()):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(sql, params).fetchall()

    def save_jobs(self, rows):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM jobs")
            db.executemany("INSERT INTO jobs VALUES (?, ?, ?, ?, ?)", rows)

    def load_jobs(self):
        return self._read("SELECT * FROM jobs")

    def log_run(self, finished_at, job, status, duration, message):
        self._write("INSERT INTO runs VALUES (?, ?, ?, ?, ?)",
                    (finished_at, job, status, duration, message))

    def history(self, status="All"):
        where, params = ("", ()) if status == "All" else ("WHERE status = ?", (status,))
        return self._read(f"SELECT * FROM runs {where} ORDER BY finished_at DESC LIMIT 500",
                          params)

    def log_eval(self, finished_at, suite, model, score, latency, cost, alert):
        self._write("INSERT INTO evals VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (finished_at, suite, model, score, latency, cost, int(alert)))

    def last_score(self, suite):
        rows = self._read("SELECT score FROM evals WHERE suite = ? "
                          "ORDER BY finished_at DESC, rowid DESC LIMIT 1", (suite,))
        return rows[0][0] if rows else None

    def eval_history(self, limit=200):
        rows = self._read("SELECT * FROM evals ORDER BY finished_at DESC, rowid DESC LIMIT ?",
                          (limit,))
        return rows[::-1]  # oldest first, for the chart

    def export_csv(self, target):
        with open(target, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["finished_at", "job", "status", "duration_seconds", "message"])
            writer.writerows(self._read("SELECT * FROM runs ORDER BY finished_at"))
