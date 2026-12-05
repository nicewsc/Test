"""Render the cross-map deferred plan as a detailed document."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import rules

OUT = os.path.join(HERE, "out")


def rows(best):
    out = []
    for e in best.log:
        label, pos, ar, before, after, mx, snap = e
        atk, dfn, keys, frag, val = snap
        hp = ("%d/%d→%d/%d" % (before, mx, after, mx)) if before != after else ("%d/%d" % (after, mx))
        out.append((label, str(pos), ar or "", hp, "%d/%d" % (atk, dfn),
                    "/".join(str(keys.get(k, 0)) for k in ("黄", "蓝", "红", "绿")),
                    "%d/%d" % (frag.get("atk", 0), frag.get("dfn", 0)), val))
    return out


def section(title, best, st_before, st_after):
    lines = ["## " + title, ""]
    lines.append("- 进入状态：HP %d/%d，攻 %d，防 %d，钥匙 %s" % (
        st_before["hp"], st_before["maxhp"], st_before["atk"], st_before["dfn"],
        "/".join(str(st_before["keys"].get(k, 0)) for k in ("黄", "蓝", "红", "绿"))))
    lines.append("- 结束状态：HP %d/%d，攻 %d，防 %d，步数 %d" % (
        best.hp, best.maxhp, best.atk, best.dfn, best.steps))
    lines.append("")
    lines.append("| # | 动作 | 坐标 | 方向 | 血量 | 攻/防 | 钥匙 | 碎片 | 价值 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows(best), 1):
        lines.append("| %d | %s | %s | `%s` | %s | %s | %s | %s | %s |" % (i, *r))
    lines.append("")
    return lines


def main():
    st = {"hp": 200, "maxhp": 200, "atk": 2, "dfn": 1,
          "keys": {"黄": 5, "蓝": 1, "红": 0, "绿": 0}}
    doc = ["# 跨图延迟路线（详细）", "",
           "> 思路：先在图 9/10 拿属性，再回图 7 清高伤怪。", ""]
    steps = [("图7 轻清（≤60 伤才打）", 7, None, 60),
             ("图9 全清", 9, (17, 0), 9999),
             ("图10 全清", 10, None, 9999),
             ("回访 图7 全清", 7, (17, 0), 99999)]
    for title, mid, ex, cap in steps:
        before = json.loads(json.dumps(st))
        best = macro.solve(mid, ex, hp=st["hp"], maxhp=st["maxhp"],
                           atk=st["atk"], dfn=st["dfn"], keys=st["keys"], max_kill=cap)
        if best is None:
            doc.append("## %s\n\n无可行路线\n" % title)
            continue
        doc += section(title, best, before, None)
        st = {"hp": best.hp, "maxhp": best.maxhp, "atk": best.atk, "dfn": best.dfn,
              "keys": best.keys}
    path = os.path.join(OUT, "chain_detail.md")
    open(path, "w", encoding="utf-8").write("\n".join(doc))
    print("written", path)
    print("final", st)


if __name__ == "__main__":
    main()
