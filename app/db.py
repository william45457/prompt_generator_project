import json, sqlite3, time
from contextlib import contextmanager
from .config import settings

@contextmanager
def conn():
    c = sqlite3.connect(settings.db_path)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS prompts(
            id INTEGER PRIMARY KEY AUTOINCREMENT, created REAL, task TEXT,
            pattern TEXT, prompt TEXT, score INTEGER, mode TEXT, request TEXT)""")

def save(task, pattern, prompt, score, mode, request: dict) -> int:
    with conn() as c:
        cur = c.execute("INSERT INTO prompts(created,task,pattern,prompt,score,mode,request) VALUES(?,?,?,?,?,?,?)",
                        (time.time(), task, pattern, prompt, score, mode, json.dumps(request)))
        return cur.lastrowid

def history(limit=20):
    with conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT id,created,task,pattern,score,mode FROM prompts ORDER BY id DESC LIMIT ?", (limit,))]

def get(pid: int):
    with conn() as c:
        r = c.execute("SELECT * FROM prompts WHERE id=?", (pid,)).fetchone()
        return dict(r) if r else None
