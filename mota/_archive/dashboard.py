"""Build a self-refreshing HTML dashboard of the current plan."""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)


def latest_save_state():
    try:
        import save2
        files = sorted(glob.glob(r"C:\Users\wsc\Desktop\永不复苏2.0正式版\AutoSave\*.rxdata"),
                       key=os.path.getmtime)
        if not files:
            return None
        s = save2.parse(files[-1])
        a = s.get("actor") or {}
        return {"map": s.get("map_id"), "pos": s.get("pos"), "gold": s.get("gold"),
                "level": a.get("level"), "hp": a.get("hp"), "sp": a.get("sp"),
                "file": os.path.basename(files[-1])}
    except Exception:
        return None


def parse_plan():
    rows = []
    for name in ("chapter1_detail.md", "full_plan.md"):
        p = os.path.join(OUT, name)
        if not os.path.exists(p):
            continue
        text = open(p, encoding="utf-8").read()
        for line in text.splitlines():
            m = re.match(r"\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)/(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", line)
            if m:
                rows.append(dict(map=int(m.group(1)), name=m.group(2).strip(),
                                 steps=int(m.group(3)), hp=int(m.group(4)),
                                 maxhp=int(m.group(5)), atk=int(m.group(6)),
                                 dfn=int(m.group(7))))
    return rows


def svg_curve(values, w=760, h=120, color="#5ee08a"):
    if not values:
        return ""
    lo, hi = min(values), max(values)
    span = max(hi - lo, 1)
    pts = []
    for i, v in enumerate(values):
        x = 10 + i * (w - 20) / max(len(values) - 1, 1)
        y = h - 10 - (v - lo) / span * (h - 20)
        pts.append("%.1f,%.1f" % (x, y))
    return ('<svg width="%d" height="%d"><polyline fill="none" stroke="%s" stroke-width="2" points="%s"/></svg>'
            % (w, h, color, " ".join(pts)))


def main():
    rows = parse_plan()
    st = latest_save_state()
    parts = ["<!doctype html><meta charset='utf-8'>",
             "<meta http-equiv='refresh' content='10'>",
             "<title>永不复苏 · 进度</title>",
             "<style>body{background:#12151c;color:#e8ecf4;font:15px/1.6 system-ui;padding:16px}"
             "table{border-collapse:collapse;width:100%;font-size:13px}"
             "th,td{border-bottom:1px solid #262d3d;padding:4px 6px;text-align:left}"
             "h1{font-size:19px;margin:0 0 6px}h2{font-size:15px;color:#8fd3ff;margin:18px 0 6px}"
             ".card{background:#1a1f2b;border:1px solid #262d3d;border-radius:10px;padding:10px 12px;margin:8px 0}"
             "</style>"]
    parts.append("<h1>永不复苏 · 规划进度</h1>")
    if st:
        parts.append("<div class='card'>存档 <b>%s</b>：地图 %s @ %s，等级 %s，HP %s，MP %s，金币 %s</div>"
                     % (st["file"], st["map"], st["pos"], st["level"], st["hp"], st["sp"], st["gold"]))
    else:
        parts.append("<div class='card'>没有读到存档</div>")
    if rows:
        total_steps = sum(r["steps"] for r in rows)
        parts.append("<div class='card'>已规划 <b>%d</b> 张图，共 <b>%d</b> 步；结束 攻 %d / 防 %d / HP %d/%d</div>"
                     % (len(rows), total_steps, rows[-1]["atk"], rows[-1]["dfn"],
                        rows[-1]["hp"], rows[-1]["maxhp"]))
        parts.append("<h2>攻击成长</h2>" + svg_curve([r["atk"] for r in rows]))
        parts.append("<h2>防御成长</h2>" + svg_curve([r["dfn"] for r in rows], color="#8fd3ff"))
        parts.append("<h2>生命上限</h2>" + svg_curve([r["maxhp"] for r in rows], color="#ffcc66"))
        parts.append("<h2>逐图明细</h2><table><tr><th>图</th><th>名称</th><th>步数</th><th>结束HP</th><th>攻</th><th>防</th></tr>")
        for r in rows:
            parts.append("<tr><td>%d</td><td>%s</td><td>%d</td><td>%d/%d</td><td>%d</td><td>%d</td></tr>"
                         % (r["map"], r["name"], r["steps"], r["hp"], r["maxhp"], r["atk"], r["dfn"]))
        parts.append("</table>")
    else:
        parts.append("<div class='card'>还没有规划结果，先运行 plan_chapter.py</div>")
    p = os.path.join(OUT, "dashboard.html")
    open(p, "w", encoding="utf-8").write("\n".join(parts))
    print("wrote", p, "rows", len(rows))


if __name__ == "__main__":
    main()
