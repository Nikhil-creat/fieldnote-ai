import sqlite3, time
from .config import S
from .pii import redact

def _c():
    S.data_dir.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(S.data_dir / "fieldnote.db"))
    c.execute("create table if not exists audit(ts real, user text, route text, provider text, ms integer, confidence real)")
    c.execute("create table if not exists feedback(ts real, user text, rating integer, query text, answer text, provider text, note text)")
    return c

def log_audit(user, route, provider, ms, confidence):
    with _c() as c: c.execute("insert into audit values(?,?,?,?,?,?)", (time.time(), user, route, provider, ms, confidence))

def add_feedback(user, rating, query, answer, provider, note=""):
    with _c() as c: c.execute("insert into feedback values(?,?,?,?,?,?,?)", (time.time(), user, rating, redact(query), redact(answer), provider, redact(note)))

def export_feedback():
    with _c() as c:
        rows = c.execute("select ts,user,rating,query,answer,provider,note from feedback order by ts").fetchall()
    return [dict(zip(("ts", "user", "rating", "query", "answer", "provider", "note"), r)) for r in rows]

def stats():
    with _c() as c:
        n, ms, conf = c.execute("select count(*), avg(ms), avg(confidence) from audit").fetchone()
        fb, rating = c.execute("select count(*), avg(rating) from feedback").fetchone()
    r = lambda v: None if v is None else round(v, 2)
    return {"requests": n, "avg_ms": r(ms), "avg_confidence": r(conf), "feedback": fb, "avg_rating": r(rating)}
