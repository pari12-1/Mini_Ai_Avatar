import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from settings import DATA_DIR

@contextmanager
def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA_DIR / "lite.sqlite3", timeout=8)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS turns(s, q, a, stamp)")
            db.execute("CREATE INDEX IF NOT EXISTS sessions ON turns(s)")
            db.execute("CREATE TABLE IF NOT EXISTS docs(s, id, name, body, PRIMARY KEY(s,id))")
            yield db
    finally:
        db.close()

def terms(text):
    return set(re.findall(r'\w{3,}', text.casefold())) - set("the for what are and this that from how pdf document".split())

def rank(query, items, limit):
    words = terms(query)
    return sorted(range(len(items)), key=lambda i: -len(words & terms(items[i])))[:limit]

def save_memory(session_id, user_message, assistant_response):
    with connect() as db:
        db.execute("INSERT INTO turns VALUES(?,?,?,?)", (session_id,user_message,assistant_response[:4000],datetime.now(timezone.utc).isoformat()))
        db.execute("DELETE FROM turns WHERE s=? AND rowid NOT IN (SELECT rowid FROM turns WHERE s=? ORDER BY rowid DESC LIMIT 50)",(session_id,session_id))

def search_memory(session_id, query):
    with connect() as db:
        rows = db.execute("SELECT q,a,stamp FROM turns WHERE s=? ORDER BY rowid DESC LIMIT 50",(session_id,)).fetchall()
    return [dict(user_message=rows[i][0], assistant_response=rows[i][1], timestamp=rows[i][2])
            for i in rank(query,[row[0] for row in rows],3)]
