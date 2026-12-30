import json
import re
from pathlib import Path

COLORS = dict(done=("#dcfce7", "#15803d"), here=("#dbeafe", "#1d4ed8"),
              later=("#f1f5f9", "#475569"), extra=("#fef3c7", "#92400e"),
              open=("#fee2e2", "#b91c1c"), opt=("#f3e8ff", "#7e22ce"))
LABEL = dict(create="制定路线", revise="调整路线", ask="插问", resolve="解决并返回",
             defer="暂存并返回", reopen="重新讨论", move="进入", taught="已讲解",
             understood="已理解", practiced="已实践", independent="独立实践", mastered="熟练掌握",
             skip="跳过", checkpoint="讲到", pause="暂停", end="下课", resume="继续")


def prepare(s, log):
    groups, items = {}, {}
    for i, n in s["nodes"].items():
        key = n["stage"] + " › " + n["chapter"]
        groups.setdefault(key, []).append(i)
        marks = s["marks"].get(i, {})
        state = "已讲解" if "taught" in marks else "已跳过" if "skip" in marks else "未学习"
        color = "done" if "taught" in marks else "later"
        if n.get("optional"):
            state = "可选 · " + state
            if color != "done":
                color = "opt"
        if i == s["current"]:
            color, state = "here", "当前 · " + state.replace("未学习", "进行中")
        items[i] = dict(n, group=key, color=color, state=state)
    for i, q in s["questions"].items():
        items[i] = dict(q, color="open" if q["status"] == "待解决" else "extra",
                        state=("当前 · " if s["stack"][-1:] == [i] else "") + q["kind"] + " · " + q["status"], group=items[q["main"]]["group"])
    rows = []
    for r in log:
        k = r["op"]
        color = {"defer": "open", "ask": "extra", "resolve": "extra", "reopen": "extra",
                 "taught": "done"}.get(k, "here" if k in ("checkpoint", "move", "end") else "later")
        target = items[r["at"]].get("parent") if k in ("resolve", "defer") else None
        rows.append(dict(r, label=LABEL[k], color=color, target=target))
    return groups, items, rows


def mermaid(s, log, level, arg=None, *, today):
    groups, items, rows = prepare(s, log)
    out = ["flowchart TD"]
    edges = set()

    def node(i, name, style):
        name = re.sub(r'[^\w\s·›，。？！：、（）+→/-]', " ", name)
        out.append(f'  N{i}["{" ".join(name.split())}"]:::{style}')

    def edge(a, b, mode="-->"):
        edges.add(f"  N{a} {mode} N{b}")

    if level == "global":
        owners = {i: j for j, ids in enumerate(groups.values()) for i in ids}
        for j, (title, ids) in enumerate(groups.items()):
            main = [i for i in ids if not items[i].get("optional")]
            done = sum("已讲解" in items[i]["state"] for i in main)
            color, tag = ("here", "当前") if s["current"] in ids else (
                ("opt", "可选") if not main else ("done", "已讲解") if done == len(main) else ("later", "主线"))
            progress = f" · 已讲 {done}/{len(main)}" if main else ""
            node(j, f"{title} · {tag}{progress}", color)
            for i in ids:
                for d in items[i]["deps"]:
                    if owners[d] != j:
                        edge(owners[d], j)
    elif level == "chapter":
        group = items[arg or s["current"]]["group"]
        ids = groups[group]
        for i in ids:
            for d in items[i]["deps"]:
                edge(d, i)
        for i, q in s["questions"].items():
            if q["main"] in ids:
                edge(q["parent"], i, "-.->")
                if i not in s["stack"]:
                    edge(i, q["parent"], "-. 返回 .->")
        for i, n in items.items():
            if n["group"] == group or any(i in items[k]["deps"] for k in ids):
                node(i, f'{i} {n["title"]} · {n["state"]}', n["color"])
    elif level == "day":
        day = [r for r in rows if r["day"] == (arg or today)]
        if not day:
            node(0, "当天暂无记录", "later")
        for j, r in enumerate(day):
            i, t = r["at"], r["target"]
            name = f'{r["label"]} · {i} {items[i]["title"]}'
            if t:
                name += f' → {t} {items[t]["title"]}'
            node(j, name, r["color"])
            if j:
                edge(j-1, j, "-.->" if t or i in s["questions"] else "-->")
    else:
        raise ValueError("请选择 global、chapter 或 day")
    out.extend(sorted(edges))
    for k, (bg, fg) in COLORS.items():
        out.append(f"  classDef {k} fill:{bg},stroke:{fg},color:{fg}")
    return "\n".join(out)


def payload(s, log, today):
    groups, items, rows = prepare(s, log)
    return dict(groups=groups, items=items, rows=rows, colors=COLORS, today=today,
                title=s["plan"]["name"], goal=s["plan"]["goal"], current=s["current"],
                stack=s["stack"], point=s["point"], marks=s["marks"], labels=LABEL)



def template():
    return (Path(__file__).resolve().parents[1] / "assets" / "learning_dashboard.html").read_text(encoding="utf-8")


def page(s, log, today):
    data = json.dumps(payload(s, log, today)).replace("<", chr(92) + "u003c")
    return template().replace("__DATA__", data)
