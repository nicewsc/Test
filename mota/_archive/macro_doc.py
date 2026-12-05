"""Render a macro-solver route as a detailed markdown document."""
import os
import sys

sys.path.insert(0, r"C:/Users/wsc/Documents/deepseek-harness/default-workspace/mota")
import macro
import macro_verify

OUT = r"C:/Users/wsc/Documents/deepseek-harness/default-workspace/mota/out"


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
    ok, end = macro_verify.replay(mid, best.log, start)

    lines = ["# 图%d 宏动作路线（详细状态）" % mid, ""]
    lines.append("- 起点：%s" % (start,))
    lines.append("- 结束：HP %d/%d，攻 %d，防 %d，步数 %d" % (
        best.hp, best.maxhp, best.atk, best.dfn, best.steps))
    lines.append("- 回放校验：%s，终点 %s" % ("PASS" if ok else "FAIL", end))
    lines.append("")
    lines.append("| # | 动作 | 坐标 | 方向 | 血量 | 攻/防 | 钥匙(黄/蓝/红/绿) | 碎片(攻/防) | 价值 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for i, e in enumerate(best.log, 1):
        label, pos, ar, before, after, mx, snap = e
        atk, dfn, keys, frag, val = snap
        hp = ("%d/%d→%d/%d" % (before, mx, after, mx)) if before != after else ("%d/%d" % (after, mx))
        ktxt = "/".join(str(keys.get(k, 0)) for k in ("黄", "蓝", "红", "绿"))
        ftxt = "%d/%d" % (frag.get("atk", 0), frag.get("dfn", 0))
        lines.append("| %d | %s | %s | `%s` | %s | %d/%d | %s | %s | %s |" % (
            i, label, pos, ar or "", hp, atk, dfn, ktxt, ftxt, val))
    lines.append("")
    lines.append("> 说明：血量/钥匙/攻防均为**该动作完成后**的状态；方向串可直接逐格回放。")
    md = "\n".join(lines)
    path = os.path.join(OUT, "macro_route_%d.md" % mid)
    open(path, "w", encoding="utf-8").write(md)
    print(md[:800])
    print("...")
    print("written", path)


if __name__ == "__main__":
    main()
