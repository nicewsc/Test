"""Audit planner3 routes: arrows walkable, no duplicate targets, HP sane."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import plan as P
import planner3

AR = {"→": (1, 0), "←": (-1, 0), "↓": (0, 1), "↑": (0, -1)}


def audit(mid, hp, maxhp, atk, dfn, keys):
    w = planner3.World(mid, hp, maxhp, atk, dfn, keys)
    w.run()
    d = macro.load(mid)
    cur = w.pos if False else None
    problems = []
    # rebuild start position
    start = None
    for t in macro.GATES["transfers"]:
        if t["to"] == mid and t.get("to_at"):
            start = tuple(t["to_at"])
            break
    cur = start
    seen_targets = {}
    prev_hp = hp
    for i, e in enumerate(w.log, 1):
        label, pos, ar, now_hp, now_max, a, f = e
        seen_targets[pos] = seen_targets.get(pos, 0) + 1
        for ch in ar or "":
            dx, dy = AR[ch]
            nxt = (cur[0] + dx, cur[1] + dy)
            if not P.passable(mid, d, *nxt) and nxt not in w.door_color:
                problems.append("第%d步 %s 撞墙 %s" % (i, label, nxt))
                break
            cur = nxt
        if cur != tuple(pos):
            problems.append("第%d步 %s 终点不符 %s≠%s" % (i, label, cur, pos))
        if now_hp > now_max:
            problems.append("第%d步 血量超上限 %d/%d" % (i, now_hp, now_max))
        cur = tuple(pos)
        prev_hp = now_hp
    dup = {k: v for k, v in seen_targets.items() if v > 1}
    return w, problems, dup, cur


def main():
    hp, maxhp, atk, dfn = 200, 200, 2, 1
    keys = {"黄": 5, "蓝": 1, "红": 0, "绿": 0}
    for mid in (7, 9, 10):
        w, problems, dup, end = audit(mid, hp, maxhp, atk, dfn, keys)
        print("图%d：%d 步，结束 HP %d/%d，攻%d 防%d" % (mid, w.steps, w.hp, w.maxhp, w.atk, w.dfn))
        print("  重复目标:", dup if dup else "无")
        print("  问题:", problems[:3] if problems else "无")
        hp, maxhp, atk, dfn, keys = w.hp, w.maxhp, w.atk, w.dfn, w.keys


if __name__ == "__main__":
    main()
