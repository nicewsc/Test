"""Run maps sequentially with planner3 and write a combined document."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import planner3

OUT = os.path.join(HERE, "out")


def main():
    hp, maxhp, atk, dfn = 200, 200, 2, 1
    keys = {"黄": 5, "蓝": 1, "红": 0, "绿": 0}
    doc = ["# 统一规划（planner3）", "",
           "> 候选统一为「物品 / 血瓶 / 门 / 出口」，每步按 价值÷(损血+1) 选最高。", ""]
    for mid in (7, 9, 10):
        w = planner3.World(mid, hp, maxhp, atk, dfn, keys)
        w.run()
        doc.append("## 图%d（%d 步）" % (mid, w.steps))
        doc.append("")
        doc.append("- 结束：HP %d/%d，攻 %d，防 %d，钥匙 %s" % (
            w.hp, w.maxhp, w.atk, w.dfn,
            "/".join(str(w.keys.get(k, 0)) for k in ("黄", "蓝", "红", "绿"))))
        doc.append("")
        doc.append("| # | 动作 | 坐标 | 方向 | 血量 | 攻/防 |")
        doc.append("|---|---|---|---|---|---|")
        for i, e in enumerate(w.log, 1):
            doc.append("| %d | %s | %s | `%s` | %d/%d | %d/%d |" % (
                i, e[0], e[1], e[2], e[3], e[4], e[5], e[6]))
        doc.append("")
        lo = w.leftovers()
        doc.append("- 遗留：物品 %d、血瓶 %d、怪 %d、门 %d" % (
            len(lo["items"]), len(lo["pots"]), len(lo["monsters"]), len(lo["doors"])))
        doc.append("")
        os.makedirs(os.path.join(OUT, "leftovers"), exist_ok=True)
        json.dump({"map": mid, "left": lo},
                  open(os.path.join(OUT, "leftovers", "map%03d.json" % mid), "w",
                       encoding="utf-8"), ensure_ascii=False, indent=1)
        hp, maxhp, atk, dfn, keys = w.hp, w.maxhp, w.atk, w.dfn, w.keys
    open(os.path.join(OUT, "planner3_plan.md"), "w", encoding="utf-8").write("\n".join(doc))
    print("final", hp, maxhp, atk, dfn)


if __name__ == "__main__":
    main()
