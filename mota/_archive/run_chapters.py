"""Run several maps in a row, carrying HP/ATK/DEF/gold between them."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ROUTES = os.path.join(OUT, "routes")


def parse_end(out):
    m = re.search(r"结束 (\{.*\})", out)
    if not m:
        return None
    txt = m.group(1).replace("'", '"')
    return json.loads(txt)


def main():
    argv = sys.argv[1:]
    maps = [a for a in argv if not a.startswith("--")] or ["7", "9", "10"]
    def opt(name, default):
        for a in argv:
            if a.startswith("--%s=" % name):
                return int(a.split("=")[1])
        return default
    hp, maxhp = opt("hp", 200), opt("maxhp", 200)
    atk, dfn = opt("atk", 2), opt("def", 1)
    gold = opt("gold", 0)
    rows = []
    for idx, mid in enumerate(maps):
        cmd = [sys.executable, os.path.join(HERE, "plan_chapter.py"), str(idx), "1",
               "--atk=%d" % atk, "--def=%d" % dfn, "--hp=%d" % hp,
               "--maxhp=%d" % maxhp, "--gold=%d" % gold, "--maxfight=120"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        out = r.stdout or ""
        end = parse_end(out)
        steps = re.search(r"步数\s*(\d+)", out)
        if not end:
            print("map", mid, "failed")
            print(out[-400:])
            break
        rows.append({"map": mid, "steps": int(steps.group(1)) if steps else 0,
                     "hp": end.get("hp"), "maxhp": end.get("maxhp"),
                     "atk": end.get("atk"), "dfn": end.get("dfn"), "gold": end.get("gold")})
        hp, maxhp, atk, dfn, gold = end["hp"], end["maxhp"], end["atk"], end["dfn"], end["gold"]
        print("图%-3s %-4d步  HP %d/%d  攻%d 防%d  金%d" % (
            mid, rows[-1]["steps"], hp, maxhp, atk, dfn, gold))
    lines = ["# 连续跑图汇总", "",
             "| 图 | 步数 | 结束HP | 攻 | 防 | 金币 |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %d | %d/%d | %d | %d | %d |" % (
            r["map"], r["steps"], r["hp"], r["maxhp"], r["atk"], r["dfn"], r["gold"]))
    open(os.path.join(OUT, "chapters_summary.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("summary -> out/chapters_summary.md")


if __name__ == "__main__":
    main()
