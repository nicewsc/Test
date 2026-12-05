"""Cross-map scheduling prototype: clean cheap maps first, revisit later with better stats."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import rules

OUT = os.path.join(HERE, "out")


def run_map(mid, exit_pos, st, max_kill, label):
    best = macro.solve(mid, exit_pos, hp=st["hp"], maxhp=st["maxhp"],
                       atk=st["atk"], dfn=st["dfn"], keys=st["keys"],
                       max_kill=max_kill)
    if best is None:
        print(label, "no route")
        return st, []
    killed = [e for e in best.log if e[0].startswith("战斗")]
    print("%-14s steps %-4d HP %d/%d atk %d dfn %d kills %d" % (
        label, best.steps, best.hp, best.maxhp, best.atk, best.dfn, len(killed)))
    return {"hp": best.hp, "maxhp": best.maxhp, "atk": best.atk,
            "dfn": best.dfn, "keys": best.keys, "gold": 0}, best.log


def main():
    st = {"hp": 200, "maxhp": 200, "atk": 2, "dfn": 1,
          "keys": {"黄": 5, "蓝": 1, "红": 0, "绿": 0}}
    print("== 阶段一：只打便宜的，贵的留到后面 ==")
    st, _ = run_map(7, None, st, 30, "图7 轻清")
    st, _ = run_map(9, (17, 0), st, 999, "图9")
    st, _ = run_map(10, None, st, 999, "图10")
    print("\n== 阶段二：属性提升后回访图7 ==")
    st2, log = run_map(7, (17, 0), st, 9999, "图7 回访")
    print("\n最终:", st2)
    json.dump(st2, open(os.path.join(OUT, "chain_carry.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
