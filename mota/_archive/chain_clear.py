"""Sequential clear of maps 7/9/10 using the exit-ratio policy."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro

OUT = os.path.join(HERE, "out")


def rows(best):
    out = []
    for e in best.log:
        label, pos, ar, before, after, mx, snap = e[:7]
        atk, dfn, keys, frag, val = snap
        hp = ("%d/%d→%d/%d" % (before, mx, after, mx)) if before != after else ("%d/%d" % (after, mx))
        out.append((label, str(pos), ar or "", hp, "%d/%d" % (atk, dfn),
                    "/".join(str(keys.get(k, 0)) for k in ("黄", "蓝", "红", "绿")),
                    "%d/%d" % (frag.get("atk", 0), frag.get("dfn", 0))))
    return out


def main():
    st = {"hp": 200, "maxhp": 200, "atk": 2, "dfn": 1}
    keys = {"黄": 5, "蓝": 1, "红": 0, "绿": 0}
    ratio = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    doc = ["# 顺序清图（7 → 9 → 10）", "",
           "> 出口战损 < %.0f%% 上限时转为出图，否则继续收集资源。" % (ratio * 100), ""]
    for mid, ex in ((7, (17, 0)), (9, (17, 0)), (10, None)):
        best = macro.solve(mid, ex, st["hp"], st["maxhp"], st["atk"], st["dfn"], keys,
                           exit_ratio=ratio)
        if best is None:
            doc.append("## 图%d\n\n无路线\n" % mid)
            continue
        doc.append("## 图%d（%d 步）" % (mid, best.steps))
        doc.append("")
        doc.append("- 结束：HP %d/%d，攻 %d，防 %d" % (best.hp, best.maxhp, best.atk, best.dfn))
        doc.append("")
        doc.append("| # | 动作 | 坐标 | 方向 | 血量 | 攻/防 | 钥匙 | 碎片 |")
        doc.append("|---|---|---|---|---|---|---|---|")
        for i, r in enumerate(rows(best), 1):
            doc.append("| %d | %s | %s | `%s` | %s | %s | %s | %s |" % (i, *r))
        doc.append("")
        # record leftovers
        left = []
        for pos, name in best.items.items():
            left.append({"kind": "item", "name": name, "pos": list(pos)})
        for pos, v in best.pots.items():
            left.append({"kind": "pot", "name": "血瓶+%d" % v, "pos": list(pos)})
        import rules as _r
        for pos, eid in best.alive.items():
            left.append({"kind": "mon", "eid": eid, "pos": list(pos),
                         "damage_now": _r.damage(eid, best.atk, best.dfn)})
        os.makedirs(os.path.join(OUT, "leftovers"), exist_ok=True)
        json.dump({"map": mid, "left": left},
                  open(os.path.join(OUT, "leftovers", "map%03d.json" % mid), "w",
                       encoding="utf-8"), ensure_ascii=False, indent=1)
        st = {"hp": best.hp, "maxhp": best.maxhp, "atk": best.atk, "dfn": best.dfn}
        keys = best.keys
    open(os.path.join(OUT, "clear_plan.md"), "w", encoding="utf-8").write("\n".join(doc))
    print("ratio", ratio, "final", st)


if __name__ == "__main__":
    main()
