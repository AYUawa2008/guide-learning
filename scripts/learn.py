"""Local, append-only course journal. Python 3.9+."""
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOME = Path(os.environ.get("GUIDE_LEARNING_HOME") or Path.home() / ".guide-learning")
TZ = timezone(timedelta(hours=8))
FLAGS = dict(taught="已讲解", understood="已理解", practiced="已实践",
             independent="可独立实践", mastered="熟练掌握", skip="已跳过")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def required(data, key):
    v = data[key]
    check(isinstance(v, str) and v.strip(), "缺少有效文本 " + key)
    return v


def route(plan):
    for k in ("name", "goal", "background"):
        required(plan, k)
    nodes = {}
    for n in plan["nodes"]:
        i = required(n, "id")
        check(re.fullmatch("[A-Z][A-Za-z0-9_]{0,39}", i) and not re.fullmatch("Q[0-9]+", i)
              and i not in nodes, "节点编号重复或非法 " + i)
        for k in ("title", "stage", "chapter", "why"):
            required(n, k)
        deps = n["deps"]
        check(isinstance(n.get("optional", False), bool) and isinstance(deps, list)
              and all(d in nodes for d in deps), "依赖必须引用排在前面的节点 " + i)
        nodes[i] = n
    check(any(not n.get("optional") for n in nodes.values()), "至少需要一个主线节点")
    return nodes


def finished(s, i):
    return bool({"skip", "taught"}.intersection(s["marks"].get(i, {})))


def pending(s):
    return [i for i, n in s["nodes"].items() if not n.get("optional") and not finished(s, i)]


def focus(s):
    return s["stack"][-1] if s["stack"] else s["current"]


def apply(s, e):
    op = e["op"]
    if op == "create":
        check(not s, "课程已存在")
        p = e["plan"]
        nodes = route(p)
        start = next(i for i, n in nodes.items() if not n.get("optional"))
        s.update(plan=p, nodes=nodes, current=start, point="从本节开头开始",
                 stack=[], questions={}, marks={}, paused=False)
    check(s, "找不到课程")
    i = s["current"]
    at = focus(s)
    if op == "revise":
        required(e, "reason")
        nodes = route(e["plan"])
        check(not s["stack"] and all(k in nodes and nodes[k]["title"] == n["title"]
              for k, n in s["nodes"].items()), "请先返回主线，并保留旧编号与主题")
        s.update(plan=e["plan"], nodes=nodes)
    elif op == "ask":
        q = "Q" + str(len(s["questions"]) + 1)
        kind = e.get("kind", "插问")
        check(kind in ("插问", "前置", "推导", "拓展"), "未知分支类型")
        s["questions"][q] = dict(title=required(e, "title"), parent=at, main=i,
                                 resume=e.get("resume") or s["point"], kind=kind, status="补充中")
        required(s["questions"][q], "resume")
        s["stack"].append(q)
        s.update(point="待解答 " + e["title"], paused=False)
        at = q
    elif op in ("resolve", "defer"):
        check(s["stack"], "当前没有插问")
        q = s["questions"][s["stack"].pop()]
        q.update(status="已解决" if op == "resolve" else "待解决", note=required(e, "note"))
        s.update(point=q["resume"], paused=False)
    elif op == "reopen":
        at = e["id"]
        q = s["questions"][at]
        check(q["status"] == "待解决" and q["parent"] == focus(s), "请在原父节点重开")
        q.update(status="补充中", resume=s["point"])
        s["stack"].append(at)
        s.update(point=q["note"], paused=False)
    elif op in FLAGS:
        j = e.get("id", i)
        check(j in s["nodes"] and (op not in ("skip", "taught") or
              (not s["stack"] and j == i)), "不可在分支或其他节点推进主线")
        s["marks"].setdefault(j, {})[op] = required(e, "note")
        at = j
        if j == i and not s["stack"] and op in ("skip", "taught"):
            s.update(point="本节结束，等待继续", paused=False)
    elif op == "move":
        j = e["id"]
        check(not s["stack"] and j in s["nodes"], "先退出分支并检查目标编号")
        if not e.get("reason"):
            check(finished(s, i) and pending(s)[:1] == [j] and
                  all(finished(s, d) for d in s["nodes"][j]["deps"]), "请按顺序完成前置节点，指定跳转需用户明确要求")
        s.update(current=j, point="从本节开头开始", paused=False)
        at = j
    elif op in ("checkpoint", "pause", "end", "resume"):
        if op == "checkpoint" or "point" in e:
            s["point"] = required(e, "point")
        s["paused"] = op in ("pause", "end")
    else:
        check(op == "create", "未知操作 " + op)
    return dict(day=e["time"][:10], op=op, at=at, main=s["current"], point=s["point"], focus=focus(s),
                note=e.get("note") or e.get("reason") or "", stack=s["stack"][:])


def replay(events):
    s, log = {}, []
    for e in events:
        check(datetime.fromisoformat(e["time"]).utcoffset() == timedelta(hours=8),
              "记录须使用北京时间")
        for field in ("reason", "note"):
            if field in e:
                required(e, field)
        log.append(apply(s, e))
    check(s, "没有该课程，请先 list")
    return s, log


def summary(s, log, day):
    todo = pending(s)
    i = s["current"]
    qs = s["questions"]
    return dict(name=s["plan"]["name"], goal=s["plan"]["goal"], background=s["plan"]["background"],
                revision=len(log), focus=focus(s), last=log[-1], current=s["nodes"][i], paused=s["paused"],
                stack=[dict(id=k, **qs[k]) for k in s["stack"]],
                unresolved={k: v for k, v in qs.items() if v["status"] != "已解决"},
                next=next((s["nodes"][j] for j in todo if j != i), None),
                remaining=len(todo), marks=s["marks"], date=day,
                daily=[r for r in log if r["day"] == day],
                previous=next((r for r in reversed(log) if r["day"] < day), None))


def dump(data):
    return json.dumps(data, ensure_ascii=False)


def save(path, data):
    with Path(path).open("x", encoding="utf-8") as f:
        f.write(data)
    return str(Path(path).resolve())


def read(arg):
    raw = Path(arg[1:]).read_text(encoding="utf-8-sig") if arg.startswith("@") else arg
    return json.loads(raw)


def run(db, cmd, *args):
    now = datetime.now(TZ).isoformat(timespec="seconds")
    db.execute("CREATE TABLE IF NOT EXISTS journal(course TEXT, rev INTEGER, event TEXT, PRIMARY KEY(course,rev))")
    db.execute("CREATE TABLE IF NOT EXISTS active(id INTEGER PRIMARY KEY, course TEXT)")
    db.execute("BEGIN IMMEDIATE")
    active = db.execute("SELECT course FROM active WHERE id=1").fetchone()
    if cmd == "dashboard":
        from dashboard import publish
        return publish(db, HOME, now[:10], replay)
    if cmd == "list":
        return dict(active=active and active[0], courses={k: json.loads(v)["plan"]["name"]
                    for k, v in db.execute("SELECT course,event FROM journal WHERE rev=1")})
    if cmd == "backup":
        path = HOME / ("backup-" + datetime.now(TZ).strftime("%Y%m%d-%H%M%S-%f") + ".json")
        return save(path, dump(dict(version=1, active=active and active[0], courses={
            k: [json.loads(v) for v, in db.execute("SELECT event FROM journal WHERE course=? ORDER BY rev", (k,))]
            for k, in db.execute("SELECT DISTINCT course FROM journal")})))
    key, *rest = args
    if key == ".":
        check(active, "还没有活动课程")
        key = active[0]
    check(re.fullmatch("[a-z0-9_-]{1,64}", key), "课程编号须用小写字母、数字、- 或 _")
    events = [json.loads(v) for v, in db.execute(
        "SELECT event FROM journal WHERE course=? ORDER BY rev", (key,))]
    before = len(events)
    if cmd == "import":
        check(not events, "请导入到新编号")
        data = read(rest[0])
        check(data["version"] == 1, "版本不兼容")
        courses = data["courses"]
        check(len(rest) > 1 or len(courses) == 1, "指定备份中的原课程编号")
        original = rest[1] if len(rest) > 1 else next(iter(courses))
        events = courses[original]
        check(isinstance(events, list) and events, "无有效课程记录")
    elif cmd == "create":
        events.append(dict(op="create", plan=read(rest[0]), time=now))
    elif cmd == "record":
        check(before and int(rest[0]) == before, "版本变化，请重新读取 status")
        batch = read(rest[1])
        for e in batch if isinstance(batch, list) else [batch]:
            check(e["op"] != "create", "请用 create")
            events.append(dict(e, time=now))
    s, log = replay(events)
    if cmd == "inline":
        from inline_map import generate
        return generate(key, s, log, now[:10], *rest)
    if cmd == "export":
        return save(rest[0], dump(dict(version=1, courses={key: events})))
    if cmd == "plan":
        return s["plan"]
    if cmd in ("map", "html"):
        from views import mermaid, page
        if cmd == "html":
            return save(rest[0], page(s, log, now[:10]))
        return mermaid(s, log, *(rest or ["chapter"]), today=now[:10])
    if cmd == "history":
        return [e for e in events if not rest or e["time"].startswith(rest[0])]
    check(cmd in ("status", "use", "record", "create", "import"), "未知命令")
    for rev, event in enumerate(events[before:], before+1):
        db.execute("INSERT INTO journal VALUES(?,?,?)", (key, rev, dump(event)))
    if cmd != "status":
        db.execute("INSERT OR REPLACE INTO active VALUES(1,?)", (key,))
    return dict(course=key, **summary(s, log, rest[0] if cmd == "status" and rest else now[:10]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(HOME / "courses.sqlite3") as conn:
            result = run(conn, *sys.argv[1:])
        if sys.argv[1] in ("create", "record", "use", "import"):
            # Commit first. Synchronization failures must never roll back lessons.
            try:
                from dashboard import publish
                with conn:
                    conn.execute("BEGIN IMMEDIATE")
                    result["dashboard"] = publish(conn, HOME, datetime.now(TZ).date().isoformat(),
                                                  replay, result["course"])
            except Exception as err:
                result["dashboard_error"] = f"已保存进度，同步失败，请运行 dashboard 重建。{err}"
        print(result if isinstance(result, str) else dump(result))
    except Exception as exc:
        sys.exit(f"学习档案操作失败 {type(exc).__name__} {exc}")
