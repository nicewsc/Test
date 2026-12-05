"""Replay a macro-solver route and verify every arrow step."""
import sys

sys.path.insert(0, r"C:/Users/wsc/Documents/deepseek-harness/default-workspace/mota")
import plan as P
import macro

AR = {"→": (1, 0), "←": (-1, 0), "↓": (0, 1), "↑": (0, -1)}


def replay(mid, log, start):
    cur = start
    ok = True
    for entry in log:
        label, pos, ar, before, after, mx = entry[:6]
        bad = None
        for ch in ar or "":
            dx, dy = AR[ch]
            nxt = (cur[0] + dx, cur[1] + dy)
            if not P.passable(mid, macro.load(mid), *nxt):
                bad = nxt
                break
            cur = nxt
        target_ok = (cur == tuple(pos)) or (abs(cur[0] - pos[0]) + abs(cur[1] - pos[1]) == 1)
        flag = "OK" if (bad is None and target_ok) else "FAIL"
        if bad is not None:
            ok = False
        if flag != "OK":
            print("%s %-16s 目标%s 到达%s 撞墙%s" % (flag, label, pos, cur, bad))
        cur = tuple(pos) if abs(cur[0] - pos[0]) + abs(cur[1] - pos[1]) <= 1 else cur
    return ok, cur


def main():
    mid = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    ex = (17, 0) if mid == 7 else None
    best = macro.solve(mid, ex)
    d = macro.load(mid)
    start = None
    for t in macro.GATES["transfers"]:
        if t["to"] == mid and t.get("to_at"):
            start = tuple(t["to_at"])
            break
    print("start", start, "steps", best.steps, "hp", best.hp, "/", best.maxhp,
          "atk", best.atk, "dfn", best.dfn)
    for e in best.log:
        print("- %-16s %-8s %-22s HP %s/%s→%s/%s" % (e[0], e[1], e[2], e[3], e[5], e[4], e[5]))
    ok, end = replay(mid, best.log, start)
    print("replay", "PASS" if ok else "FAIL", "end", end)


if __name__ == "__main__":
    main()
