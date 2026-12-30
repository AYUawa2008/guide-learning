"""Publish local browser files while holding the SQLite writer lock."""
import json
import os
import tempfile
from pathlib import Path
from views import payload, template


def atomic(path, body):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(body)
            f.close()
            os.replace(tmp, path)
        finally:
            f.close()
            tmp.unlink(missing_ok=True)


def publish(db, home, today, replay, key=None):
    directory = home / "dashboard"
    directory.mkdir(exist_ok=True, mode=0o700)
    index = directory / "index.html"
    active = db.execute("SELECT course FROM active WHERE id=1").fetchone()
    catalog = {}
    for course, version in db.execute("SELECT course,MAX(rev) FROM journal GROUP BY course"):
        target = directory / f"course-{course}.js"
        if key in (None, course) or not target.exists():
            events = [json.loads(v) for v, in db.execute(
                "SELECT event FROM journal WHERE course=? ORDER BY rev", (course,))]
            state, log = replay(events)
            data = payload(state, log, today)
            data.update(key=course, version=version, updated=events[-1]["time"])
            atomic(target, "receive(" + json.dumps(data) + ");")
        title = db.execute("SELECT event FROM journal WHERE course=? AND "
                           "json_extract(event,'$.op') IN ('create','revise') ORDER BY rev DESC LIMIT 1",
                           (course,)).fetchone()
        catalog[course] = [json.loads(title[0])["plan"]["name"], version]
    body = template().replace("__DATA__", "null")
    if not index.exists() or index.read_text(encoding="utf-8") != body:
        atomic(index, body)
    atomic(directory / "catalog.js", "syncCatalog(" + json.dumps(
        dict(active=active and active[0], courses=catalog)) + ");")
    return str(index.resolve())
