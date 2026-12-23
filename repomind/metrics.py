"""Keep timing and quality counters, never prompts or source text."""
import os
import sqlite3
from pathlib import Path
from contextlib import closing
from statistics import mean
from math import ceil


class Metrics:
    def __init__(self, path):
        self.path = path
        self.dsn = os.getenv("REPOMIND_DATABASE_URL")
        self.run("CREATE TABLE IF NOT EXISTS events (project TEXT, kind TEXT, ms REAL, hits INTEGER, created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

    def run(self, sql, args=()):
        if self.dsn:
            import psycopg
            db = psycopg.connect(self.dsn)
            sql = sql.replace("?", "%s")
        else:
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            db = sqlite3.connect(self.path, timeout=10)
        with closing(db), db:
            cursor = db.execute(sql,args)
            return cursor.fetchall() if cursor.description else []

    def record(self, project, kind, ms, hits):
        self.run("INSERT INTO events(project, kind, ms, hits) VALUES(?,?,?,?)",
                 (project,kind,ms,hits))

    def stats(self, project):
        rows = self.run("SELECT ms, hits FROM events WHERE project=? AND kind='search' ORDER BY created DESC LIMIT 500",(project,))
        times = sorted(t for t,_ in rows)
        return dict(queries=len(rows),p95=round(times[ceil(len(times)*.95)-1],2) if rows else None,
                    match=round(mean(int(h>0) for _,h in rows)*100) if rows else None)
