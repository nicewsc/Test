"""Generate a hand-ordered route for map 9 following the user's plan."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plan as P
import route2
import rules

OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
D = json.load(open(os.path.join(OUT, "maps", "009.json"), encoding="utf-8"))
MID = 9

doors = {(e["x"], e["y"]) for e in D["events"].values() if "门" in e["name"]}
door_color = {}
for e in D["events"].values():
    for k, c in (("黄门", "黄"), ("蓝门", "蓝"), ("红门", "红"), ("绿门", "绿")):
        if e["name"].startswith(k):
            door_color[(e["x"], e["y"])] = c
mons = {}
for e in D["events"].values():
    if e["name"].startswith("怪物"):
        mons[(e["x"], e["y"])] = int(e["name"][2:5])
pots = {}
for e in D["events"].values():
    if e["name"].startswith("血瓶"):
        try:
            v = int(e["name"].split(":")[1])
        except Exception:
            v = 50
        pots[(e["x"], e["y"])] = v

st = {"hp": 83, "maxhp": 220, "atk": 3, "dfn": 2, "keys": {"黄": 5, "蓝": 1}}
alive = {p: rules.damage(eid, st["atk"], st["dfn"]) for p, eid in mons.items()}
log = []
steps = 0
cur = (7, 14)


def arrows(a, b):
    for _k, (dx, dy, arr) in route2.DIRS.items():
        if (a[0] + dx, a[1] + dy) == b:
            return arr
    return ""


def go(target, label=None, open_door=None, adjacent=False):
    global cur, steps
    r = None
    if open_door:
        r = route2.route(MID, D, cur, target, doors - {open_door}, alive)
    if r is None:
        r = route2.route(MID, D, cur, target, doors, alive)
    if r is None:
        for dd in list(doors):
            r2 = route2.route(MID, D, cur, target, doors - {dd}, alive)
            if r2 is not None:
                r = r2
                open_door = dd
                break
    if r is None:
        log.append(("无法到达 %s" % (label or target), target, "", st["hp"]))
        return False
    ar, seq, crossed = r
    seg = ""
    prev = cur
    for t in seq:
        seg += arrows(prev, t)
        if t in alive:
            dm = alive.pop(t)
            before = st["hp"]
            st["hp"] = max(0, st["hp"] - dm)
            eid = mons.get(t)
            nm = str(DB["Enemies"][eid].get("name", eid)).split(":")[0] if eid else "?"
            log.append(("战斗 %s %s" % (nm, ("-%d" % dm) if dm >= 0 else ("+%d" % -dm)), t, seg, before, st["hp"]))
            seg = ""
        prev = t
    if open_door:
        c = door_color.get(open_door)
        if c:
            st["keys"][c] = st["keys"].get(c, 0) - 1
            doors.discard(open_door)
            log.append(("开门(%s) 为%s" % (c, label or "目标"), open_door, seg, st["hp"]))
            seg = ""
    if label:
        before = st["hp"]
        if label.startswith("生命上限"):
            try:
                v = int(label.split(":")[1])
            except Exception:
                v = 20
            old_max = st["maxhp"]
            st["maxhp"] += v
            st["hp"] = min(st["maxhp"], round(st["hp"] * st["maxhp"] / old_max))
            log.append((label, target, seg, before, st["hp"]))
        elif target in pots:
            v = pots.pop(target)
            st["hp"] = min(st["maxhp"], st["hp"] + v)
            log.append(("血瓶+%d" % v, target, seg, before, st["hp"]))
        else:
            log.append((label, target, seg, st["hp"]))
    else:
        if seg:
            log.append(("移动", target, seg, st["hp"]))
    steps += len(seq)
    cur = target
    return True


go((6, 13), "血瓶+50")
go((14, 4), "开门目标", open_door=(14, 4))
go((14, 3), "血瓶+100")
go((13, 1), "血瓶+50")
go((14, 1), "生命上限:20")
go((15, 9), "血瓶+50")
go((10, 11), "开门目标", open_door=(10, 11))
go((9, 13), "红宝石:1")
go((11, 13), "血瓶+50")
go((13, 13), "红宝石:1")
go((17, 2), "血瓶+50")
go((17, 0), "出口→图10")

lines = ["## 图9 寂静之森外围（%d 步）" % steps]
for e in log:
    label, pos, ar = e[0], e[1], e[2]
    if len(e) >= 5:
        hp_txt = "HP %d→%d" % (e[3], e[4])
    else:
        hp_txt = "HP→%d" % (e[3] if len(e) > 3 else 0)
    lines.append("- %-18s %-8s %-20s %s" % (label, str(pos), ar, hp_txt))
lines.append("")
md = "\n".join(lines)
open(os.path.join(OUT, "routes", "route_9-9.md"), "w", encoding="utf-8").write(md)
print(md)
