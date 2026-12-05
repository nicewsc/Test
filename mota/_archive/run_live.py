"""Live runner: plans maps in order and keeps a self-refreshing progress page."""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PROGRESS = os.path.join(OUT, "progress.html")


def render(rows, maps, idx, state):
    h = ["<!doctype html><meta charset='utf-8'>",
         "<meta http-equiv='refresh' content='5'>",
         "<title>跑图进度</title>",
         "<style>body{background:#12151c;color:#e8ecf4;font:15px/1.7 system-ui;padding:16px}",
         "table{border-collapse:collapse;width:100%}",
         "td,th{border-bottom:1px solid #232a38;padding:4px 8px;text-align:left}",
         ".now{color:#ffd166;font-weight:600}.done{color:#7fe0a0}",
         ".pend{color:#6b7280}h1{font-size:18px}</style>",
         "<h1>永不复苏 · 连续跑图</h1>"]
    if state:
        h.append("<p>当前状态：HP %s/%s　攻 %s　防 %s　金 %s</p>" % (
            state.get("hp"), state.get("maxhp"), state.get("atk"),
            state.get("dfn"), state.get("gold")))
    h.append("<table><tr><th>#</th><th>地图</th><th>步数</th><th>结束HP</th><th>攻/防</th><th>状态</th></tr>")
    for i, mid in enumerate(maps):
        r = rows.get(mid)
        if i < idx:
            cls, st = "done", "完成"
        elif i == idx:
            cls, st = "now", "进行中"
        else:
            cls, st = "pend", "待跑"
        h.append("<tr class='%s'><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (cls, i + 1, mid,
                    r["steps"] if r else "-",
                    ("%s/%s" % (r["hp"], r["maxhp"])) if r else "-",
                    ("%s/%s" % (r["atk"], r["dfn"])) if r else "-", st))
    h.append("</table>")
    open(PROGRESS, "w", encoding="utf-8").write("\n".join(h))


def parse_end(out):
    m = re.search(r"结束 (\{.*\})", out)
    if not m:
        return None
    return json.loads(m.group(1).replace("'", '"'))


def main():
    maps = sys.argv[1:] or ["7", "9", "10", "12", "11", "15", "58"]
    hp, maxhp, atk, dfn, gold = 200, 200, 2, 1, 0
    rows = {}
    detail = ["# 连续跑图明细", ""]
    for idx, mid in enumerate(maps):
        render(rows, maps, idx, {"hp": hp, "maxhp": maxhp, "atk": atk, "dfn": dfn, "gold": gold})
        cmd = [sys.executable, os.path.join(HERE, "plan_chapter.py"), str(idx), "1",
               "--atk=%d" % atk, "--def=%d" % dfn, "--hp=%d" % hp,
               "--maxhp=%d" % maxhp, "--gold=%d" % gold, "--maxfight=120"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        out = r.stdout or ""
        end = parse_end(out)
        steps = re.search(r"步数\s*(\d+)", out)
        if not end:
            rows[mid] = {"steps": 0, "hp": hp, "maxhp": maxhp, "atk": atk, "dfn": dfn,
                         "gold": gold}
            print("map", mid, "failed:", out[-200:])
            break
        rows[mid] = {"steps": int(steps.group(1)) if steps else 0, "hp": end["hp"],
                     "maxhp": end["maxhp"], "atk": end["atk"], "dfn": end["dfn"],
                     "gold": end["gold"]}
        hp, maxhp, atk, dfn, gold = (end["hp"], end["maxhp"], end["atk"], end["dfn"], end["gold"])
        print("图%-3s %-4d步 HP %d/%d 攻%d 防%d 金%d" % (mid, rows[mid]["steps"], hp, maxhp, atk, dfn, gold))
        md_path = os.path.join(OUT, "routes", "route_%s-%s.md" % (mid, mid))
        if os.path.exists(md_path):
            detail.append("\n" + open(md_path, encoding="utf-8").read())
    render(rows, maps, len(maps), {"hp": hp, "maxhp": maxhp, "atk": atk, "dfn": dfn, "gold": gold})
    json.dump(rows, open(os.path.join(OUT, "run_progress.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    open(os.path.join(OUT, "run_detail.md"), "w", encoding="utf-8").write("\n".join(detail))
    print("progress ->", PROGRESS)


if __name__ == "__main__":
    main()
