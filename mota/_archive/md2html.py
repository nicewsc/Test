"""Convert a route .md into the coloured .html used by the dashboards."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTES = os.path.join(HERE, "out", "routes")
COLORS = [("红宝石", "#ff6b6b"), ("蓝宝石", "#6bb6ff"), ("生命上限", "#6be08a"),
          ("钥匙", "#ffd166"), ("血瓶", "#ff8fd1"), ("魔法瓶", "#8fd3ff"),
          ("战斗", "#ffa94d"), ("开门", "#ffe066"), ("出口", "#b197fc")]


def col(label):
    for k, c in COLORS:
        if label.startswith(k):
            return c
    return "#e8ecf4"


def convert(tag):
    md = os.path.join(ROUTES, "route_%s.md" % tag)
    h = ["<!doctype html><meta charset='utf-8'>", "<title>路线明细</title>",
         "<style>body{background:#12151c;color:#e8ecf4;font:14px/1.7 system-ui;padding:14px}",
         "h2{color:#8fd3ff;font-size:16px;margin:18px 0 6px}",
         "table{border-collapse:collapse;width:100%}",
         "td{border-bottom:1px solid #232a38;padding:3px 6px;vertical-align:top}",
         ".ar{font-family:monospace;color:#9aa7bd;letter-spacing:1px}",
         ".hp{color:#7fe0a0;white-space:nowrap}</style>"]
    cur = None
    for line in open(md, encoding="utf-8").read().splitlines():
        if line.startswith("## "):
            if cur:
                h.append("</table>")
            cur = line[3:]
            h.append("<h2>%s</h2><table>" % cur)
            continue
        m = re.match(r"- (.{1,20}?)\s{2,}(\([^)]*\))\s*(\S*)\s+(HP.*)$", line)
        if not m:
            continue
        label, pos, ar, hp = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
        h.append("<tr><td style='color:%s'>%s</td><td class='ar'>%s</td><td class='hp'>%s</td><td class='ar'>%s</td></tr>"
                 % (col(label), label, ar, hp, pos))
    if cur:
        h.append("</table>")
    out = os.path.join(ROUTES, "route_%s.html" % tag)
    open(out, "w", encoding="utf-8").write("\n".join(h))
    print("wrote", out)


if __name__ == "__main__":
    convert(sys.argv[1] if len(sys.argv) > 1 else "9-9")
