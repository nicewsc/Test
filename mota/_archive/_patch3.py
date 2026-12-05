import re

p = r"C:/Users/wsc/Documents/deepseek-harness/default-workspace/mota/plan_chapter.py"
s = open(p, encoding="utf-8").read()

old = '''    lines = ["# 路线明细", ""]
    for mid, name, steps, log, hp, mhp, atk, dfn in detail:
        lines.append("## 图%d %s（%d 步）" % (mid, name, steps))
        for entry in log:
            label, pos, ar = entry[0], entry[1], entry[2]
            if len(entry) >= 5:
                hp_txt = "%d → %d" % (round(entry[3]), round(entry[4]))
            else:
                hp_txt = "→ %d" % round(entry[3]) if len(entry) > 3 else ""
            lines.append("- %-18s %-8s %-20s %s" % (label, str(pos), ar, hp_txt))'''

new = '''    lines = ["# 路线明细", ""]
    hp_run = None
    for mid, name, steps, log, hp, mhp, atk, dfn in detail:
        lines.append("## 图%d %s（%d 步）" % (mid, name, steps))
        if hp_run is None:
            hp_run = hp
        for entry in log:
            label = entry[0]
            pos = entry[1]
            ar = entry[2]
            before = hp_run
            m = re.search(r"-([0-9]+)", label)
            m2 = re.search(r"血瓶\\+([0-9]+)", label)
            if label.startswith("血瓶") and m2:
                hp_run = min(mhp, hp_run + int(m2.group(1)))
            elif label.startswith("战斗") and m:
                hp_run = max(0, hp_run - int(m.group(1)))
            if hp_run == before:
                hp_txt = "→ %d" % hp_run
            else:
                hp_txt = "%d → %d" % (before, hp_run)
            lines.append("- %-18s %-8s %-20s %s" % (label, str(pos), ar, hp_txt))'''

assert old in s
s = s.replace(old, new)

# html writer uses the same recomputed values: rebuild from lines instead
old_html_start = s.index("    color = [(")
old_html_end = s.index('    print("detail written")')
new_html = '''    color = [("红宝石", "#ff6b6b"), ("蓝宝石", "#6bb6ff"), ("生命上限", "#6be08a"),
             ("钥匙", "#ffd166"), ("血瓶", "#ff8fd1"), ("魔法瓶", "#8fd3ff"),
             ("战斗", "#ffa94d"), ("开门", "#ffe066"), ("出口", "#b197fc")]

    def col(label):
        for k, c in color:
            if label.startswith(k) or k in label[:3]:
                return c
        return "#e8ecf4"

    h = ["<!doctype html><meta charset='utf-8'>", "<title>路线明细</title>",
         "<style>body{background:#12151c;color:#e8ecf4;font:14px/1.7 system-ui;padding:14px}",
         "h2{color:#8fd3ff;font-size:16px;margin:18px 0 6px}",
         "table{border-collapse:collapse;width:100%}",
         "td{border-bottom:1px solid #232a38;padding:3px 6px;vertical-align:top}",
         ".ar{font-family:monospace;color:#9aa7bd;letter-spacing:1px}",
         ".hp{color:#7fe0a0;white-space:nowrap}</style>"]
    cur_map = None
    for line in lines:
        if line.startswith("## "):
            if cur_map is not None:
                h.append("</table>")
            cur_map = line[3:]
            h.append("<h2>%s</h2><table>" % cur_map)
            continue
        m = re.match(r"- (.{1,18}?)\\s+(\\(\\d+, \\d+\\))\\s*(\\S*)\\s+(.*)$", line)
        if not m:
            continue
        label, pos, ar, hp_txt = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
        h.append("<tr><td style='color:%s'>%s</td><td class='ar'>%s</td><td class='hp'>%s</td></tr>"
                 % (col(label), label, ar, hp_txt))
    if cur_map is not None:
        h.append("</table>")
    open(os.path.join(OUT, "chapter1_detail.html"), "w", encoding="utf-8").write("\\n".join(h))
'''
s = s[:old_html_start] + new_html + s[old_html_end:]
open(p, "w", encoding="utf-8").write(s)
print("rewritten")
