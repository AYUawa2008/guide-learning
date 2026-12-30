"""Render one self-contained conversation snapshot from a committed journal."""
import json
from pathlib import Path
from uuid import uuid4
from views import prepare


def generate(key, s, log, today, directory, mode="chapter", day=None):
    if mode not in ("global", "chapter", "day"):
        raise ValueError("请选择 global、chapter 或 day")
    groups, items, rows = prepare(s, log)
    active = (s["stack"] or [s["current"]])[-1]
    day = day or today
    data = dict(course=s["plan"]["name"], revision=len(log), mode=mode,
                focus=active, point=s["point"], day=day, groups=[], nodes=[], daily=[])
    owner = {k: j for j, ids in enumerate(groups.values()) for k in ids}
    for j, (name, ids) in enumerate(groups.items()):
        deps = sorted({owner[k] for i in ids for k in items[i]["deps"] if owner[k] != j})
        done = sum("taught" in s["marks"].get(i, {}) for i in ids)
        here = s["current"] in ids
        color = "here" if here else "done" if done == len(ids) else "later"
        if not here and not done and all(items[i].get("optional") for i in ids):
            color = "opt"
        data["groups"].append(dict(id=f"g{j}", title=name, group=j, color=color,
            state=("当前章 · " if here else "") + f"已讲 {done}/{len(ids)}",
            deps=[f"g{x}" for x in deps], note="、".join(items[i]["title"] for i in ids)))
    for i, n in items.items():
        parent = n.get("parent") if i in s["questions"] else None
        note = n.get("why", "") if not parent else (
            f"返回 {parent} · {n['resume']} " + n.get("note", ""))
        data["nodes"].append(dict(id=i, title=n["title"], color=n["color"], state=n["state"],
            group=owner[n["main"] if parent else i], parent=parent, note=note,
            deps=[parent] if parent else n["deps"]))
    for r in rows:
        if r["day"] != day:
            continue
        j = len(data["daily"])
        i = r["at"]
        label = r["label"] + (" → " + r["target"] if r["target"] else "")
        data["daily"].append(dict(id=f"e{j}", title=i+" "+items[i]["title"], state=label,
            color=r["color"], deps=[f"e{j-1}"] if j else [], parent=i in s["questions"],
            note=r["note"] or r["point"]))
    token = uuid4().hex[:12]
    path = Path(directory).resolve() / f"learning-{token}.html"
    template = Path(__file__).resolve().parents[1] / "assets" / "inline_map.html"
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for char in "<>&\u2028\u2029":
        raw = raw.replace(char, chr(92) + "u%04x" % ord(char))
    body = template.read_text(encoding="utf-8").replace("gl-root", "gl-"+token).replace("__LESSON__", raw)
    if len(body.encode("utf-8")) >= 1000000:
        raise ValueError("图谱过大，请按章展示 Mermaid")
    with path.open("x", encoding="utf-8", newline="") as output:
        output.write(body)
    return dict(path=path.as_posix(), revision=len(log), course=key, focus=active)
